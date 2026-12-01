"""One-shot full-Qwen screening. No private inputs, no inference helper."""
import json, random, time, resource, sys, hashlib
from pathlib import Path
import torch

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REV = "2b01de6d1108f9b2b5e46a726aa678a359b6c03b"
OUT = Path("experiments/couplage_neuronal/output")
SEED = 120126
ARMS = [("sgd_random","sgd",False),("sgd_target","sgd",True),
        ("geo_random","geo",False),("geo_target","geo",True),
        ("adam_random","adam",False),("norm_target","norm",True)]
LAYERS=(11,23)
LR=.1
ADAM_LR=.002
BATCH=4
STEPS=8

def oracle(op,a,b):
    if op=="A": x=(a+b)//10%10; y=int(str(a+b).zfill(2)[-2])
    elif op=="B": x=(a-b)%10; y=int(str(a-b)[-1])
    elif op=="R1": x=(a+b)%10; y=int(str(a+b)[-1])
    else: x=(a-b)//10%10; y=int(str(a-b).zfill(2)[-2])
    assert x==y
    return str(x)

def prompt(op,a,b,style):
    spec={"A":("sum","tens"),"B":("difference","ones"),
          "R1":("sum","ones"),"R2":("difference","tens")}
    name,digit=spec[op]
    expr=f"{a} {'+' if name=='sum' else '-'} {b}"
    if style: return f"Compute {expr}. Give only its {digit} digit. Answer:"
    return f"What is the {digit} digit of the {name} of {a} and {b}? Reply with one digit only. Answer:"

def dataset():
    rng=random.Random(SEED)
    pairs=[(a,b) for a in range(10,100) for b in range(10,a)]
    rng.shuffle(pairs)
    used=set()
    def get(op,n,style):
        result=[]
        for _ in range(n):
            a,b=pairs.pop(); assert (a,b) not in used
            used.add((a,b)); result.append({"op":op,"a":a,"b":b,"style":style,
                "prompt":prompt(op,a,b,style),"answer":oracle(op,a,b)})
        return result
    return {"cal":get("R1",16,0),"pools":{o:get(o,48,0) for o in ("A","B")},
            "tests":{o:get(o,24,0)+get(o,24,1) for o in ("A","B","R1","R2")}}

def filt(c):
    return torch.linalg.solve(torch.eye(c.shape[0],dtype=c.dtype)+c/(c.diag().mean()+1e-8),torch.eye(c.shape[0],dtype=c.dtype))

def gram(x): return x.T@x

def selftest():
    d=dataset(); flat=d["cal"]+sum(d["pools"].values(),[])+sum(d["tests"].values(),[])
    assert len({(r["a"],r["b"]) for r in flat})==len(flat)
    for a in range(10,100):
        for b in range(10,a):
            for op in ("A","B","R1","R2"): assert oracle(op,a,b).isdigit()
    c=torch.diag(torch.tensor([1.,4.])); f=filt(c)
    assert 0<f[1,1]<f[0,0]<1
    w=torch.zeros(4,4); rr=torch.tensor([0,2]); cc=torch.tensor([1,3])
    w[rr[:,None],cc[None,:]]+=torch.ones(2,2)
    assert w.sum()==4 and w[1].sum()==0
    print("SELFTEST PASS",len(flat))

def main():
    from transformers import AutoModelForCausalLM,AutoTokenizer
    import transformers
    torch.set_num_threads(2); torch.manual_seed(SEED)
    selftest(); OUT.mkdir(parents=True,exist_ok=True)
    data=dataset()
    (OUT/"cohorts.json").write_text(json.dumps(data,indent=2))
    t0=time.monotonic()
    tok=AutoTokenizer.from_pretrained(MODEL,revision=REV)
    tok.padding_side="left"
    model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float32)
    model.eval()
    for p in model.parameters(): p.requires_grad_(False)
    matrices=[model.model.layers[i].mlp.down_proj.weight for i in LAYERS]
    rng=torch.Generator().manual_seed(SEED)
    rr=[torch.randperm(w.shape[0],generator=rng)[:16] for w in matrices]
    cc=[torch.randperm(w.shape[1],generator=rng)[:64] for w in matrices]
    original=[w[r[:,None],c[None,:]].detach().clone() for w,r,c in zip(matrices,rr,cc)]
    digit_ids=[tok.encode(str(i),add_special_tokens=False) for i in range(10)]
    assert all(len(x)==1 for x in digit_ids) and len({x[0] for x in digit_ids})==10
    digit_ids=[x[0] for x in digit_ids]
    cache={}
    hs={}
    handles=[]
    for i,c in zip(LAYERS,cc):
        def hook(module,args,i=i,c=c):
            cache[i]=args[0][:,-1,c].detach()
        handles.append(model.model.layers[i].mlp.down_proj.register_forward_pre_hook(hook))
    for i in (5,11,17,23):
        def hook(module,args,res,i=i):
            x=res[0] if isinstance(res,tuple) else res
            hs[i]=x[:,-1,:].detach()
        handles.append(model.model.layers[i].register_forward_hook(hook))
    counters={}
    def reset_counts(): counters.update(forwards=0,positions=0,backwards=0,supervised=0)
    def forward(rows):
        enc=tok([x["prompt"] for x in rows],return_tensors="pt",padding=True)
        pos=(enc.attention_mask.cumsum(-1)-1).clamp(min=0)
        counters["forwards"]+=1; counters["positions"]+=enc.input_ids.numel()
        h=model.model(**enc,position_ids=pos,use_cache=False).last_hidden_state[:,-1,:]
        return model.lm_head(h)
    @torch.no_grad()
    def scan(rows):
        parts=[[] for _ in LAYERS]
        for j in range(0,len(rows),BATCH):
            forward(rows[j:j+BATCH])
            for k,i in enumerate(LAYERS): parts[k].append(cache[i].clone())
        return [torch.cat(p) for p in parts]
    @torch.no_grad()
    def evaluate():
        result={}
        for op,rows in data["tests"].items():
            rec=[]
            for j in range(0,len(rows),BATCH):
                batch=rows[j:j+BATCH]; log=forward(batch)
                pred=log.argmax(-1).tolist()
                for k,(p,row) in enumerate(zip(pred,batch)):
                    decoded=tok.decode([p])
                    rec.append({"a":row["a"],"b":row["b"],"style":row["style"],
                         "expected":row["answer"],"id":p,"decoded":decoded,
                         "exact":decoded.strip()==row["answer"],
                         "hidden_norm":{str(i):float(hs[i][k].norm()) for i in hs},
                         "target_margin":float(log[k,digit_ids[int(row["answer"])]]-log[k].max())})
            result[op]={"accuracy":sum(r["exact"] for r in rec)/len(rec),
                        "rows":rec}
        return result
    def save(name,obj):
        p=OUT/(name+".json"); tmp=p.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj,indent=2,allow_nan=False)); tmp.replace(p)
    reset_counts()
    base=evaluate(); save("baseline",{"model":MODEL,"revision":REV,"torch":torch.__version__,"transformers":transformers.__version__,"parameters":sum(p.numel() for p in model.parameters()),"model_load_plus_baseline_seconds":time.monotonic()-t0,"counters":dict(counters),"scores":base})
    for arm,kind,target in ARMS:
        start=time.monotonic(); reset_counts()
        with torch.no_grad():
            for w,r,c,o in zip(matrices,rr,cc,original): w[r[:,None],c[None,:]]=o
        # Calibration uses no labels. The same number of pool forwards is charged to all arms.
        prior=[gram(x) for x in scan(data["cal"])]
        moments=[torch.zeros_like(x) for x in original]; variance=[torch.zeros_like(x) for x in original]
        steps=0; report={"arm":arm,"phases":[],"geometry":"cumulative covariance of selected down-projection inputs; label-blind novelty analogue"}
        for op in ("A","B"):
            pool=data["pools"][op]
            selection_start=time.monotonic(); feats=scan(pool); filters=[filt(c) for c in prior]
            scores=sum((x@f*x).sum(-1)/(x.square().sum(-1)+1e-8) for x,f in zip(feats,filters))
            if target: inds=torch.argsort(scores,descending=True,stable=True)[:16].tolist()
            else: inds=random.Random(SEED+(0 if op=="A" else 1)).sample(range(len(pool)),16)
            chosen=[pool[i] for i in inds]; selection_seconds=time.monotonic()-selection_start
            for w in matrices: w.requires_grad_(True)
            train_start=time.monotonic()
            for step in range(STEPS):
                order=list(range(16)); random.Random(SEED+step//4).shuffle(order)
                batch=[chosen[i] for i in order[(step%4)*BATCH:(step%4+1)*BATCH]]
                model.zero_grad(set_to_none=True)
                log=forward(batch); labels=torch.tensor([digit_ids[int(x["answer"])] for x in batch])
                loss=torch.nn.functional.cross_entropy(log,labels)
                loss.backward(); counters["backwards"]+=1; counters["supervised"]+=len(batch); steps+=1
                with torch.no_grad():
                    for k,(w,r,c,f) in enumerate(zip(matrices,rr,cc,filters)):
                        g=w.grad[r[:,None],c[None,:]].clone(); gf=g@f
                        if kind=="geo": delta=LR*gf
                        elif kind=="norm": delta=LR*g*(gf.norm()/(g.norm()+1e-20))
                        elif kind=="adam":
                            moments[k].mul_(.9).add_(g,alpha=.1); variance[k].mul_(.999).addcmul_(g,g,value=.001)
                            delta=ADAM_LR*(moments[k]/(1-.9**steps))/((variance[k]/(1-.999**steps)).sqrt()+1e-8)
                        else: delta=LR*g
                        assert torch.isfinite(delta).all()
                        w[r[:,None],c[None,:]]-=delta
            for w in matrices: w.grad=None; w.requires_grad_(False)
            train_seconds=time.monotonic()-train_start
            # Re-observe selected current prompts at the actual post-update state.
            for k,x in enumerate(scan(chosen)): prior[k]+=gram(x)
            evaluation=evaluate()
            report["phases"].append({"op":op,"indices":inds,"pool_scores":scores.tolist(),"selection_seconds":selection_seconds,"train_seconds":train_seconds,"scores":evaluation,"counters":dict(counters)})
            ck={"revision":REV,"layers":LAYERS,"rows":rr,"cols":cc,"original":original,
                "weights":[w[r[:,None],c[None,:]].detach().clone() for w,r,c in zip(matrices,rr,cc)],
                "prior":prior,"moments":moments,"variance":variance,"steps":steps,"seed":SEED,"rng":torch.get_rng_state()}
            torch.save(ck,OUT/f"{arm}_{op}.pt")
            report.update(wall_seconds=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            save(arm,report)
        print(arm, {k:v["accuracy"] for k,v in evaluation.items()},flush=True)
    # Strict descriptive gate; larger replication is mandatory even if passed.
    def scores(arm,phase):
        return {k:v["accuracy"] for k,v in json.loads((OUT/(arm+".json")).read_text())["phases"][phase]["scores"].items()}
    q=scores("geo_target",1); a=scores("geo_target",0); r=scores("sgd_random",1); m=scores("adam_random",1)
    orig={k:v["accuracy"] for k,v in base.items()}
    avg=lambda x:(x["A"]+x["B"])/2
    gate=(min(q["A"],q["B"])>=.75 and avg(q)-avg(r)>=.1 and avg(q)-avg(m)>=.1 and
          all(q[k]>=orig[k]-.02 for k in ("R1","R2")) and q["A"]>=a["A"]-.02)
    save("verdict",{"status":"SCREEN_ONLY","gate":gate,"base":orig,"geo_target":q,"sgd_random":r,"adam_random":m,"elapsed_seconds":time.monotonic()-t0,"limitations":["one seed","not historical exclusion","one-token generation only","optimizer rates uncalibrated","no independent curator","no layer-placement ablation yet","peak RSS cumulative process maximum","no exact FLOPs"]})
    for h in handles:h.remove()
if __name__=="__main__":
    if "--selftest" in sys.argv:selftest()
    else: main()
