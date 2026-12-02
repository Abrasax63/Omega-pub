"""Causal ablation of archived weight deltas; no learning."""
import json, random, time, resource, hashlib
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from run import MODEL,REV
ROOT=Path("experiments/couplage_neuronal"); OUT=ROOT/"output03"; OUT.mkdir(exist_ok=True)
SEED=120326; torch.set_num_threads(2); torch.manual_seed(SEED)
rng=random.Random(SEED)
old1=json.loads((ROOT/"output/cohorts.json").read_text())
old2=json.loads((ROOT/"output02/cohorts.json").read_text())
used={(r["a"],r["b"]) for r in old1["cal"]+sum(old1["pools"].values(),[])+sum(old1["tests"].values(),[])+sum(old2.values(),[])}
data={}
digits=list(range(10)); rng.shuffle(digits)
data["copy"]=[dict(prompt=(f"Copy this single digit: {d}. Reply with only that digit." if s==0 else f"Write the digit {d} and nothing else."),answer=str(d),style=s,a=d,b=None) for d in digits[:8] for s in (0,1)]
small=[(a,b) for a in range(10) for b in range(a) if a+b<=9]; rng.shuffle(small)
pairs=small[:16]; assert len(pairs)==16
def make(family,pairs):
    rows=[]
    for i,(a,b) in enumerate(pairs):
        s=i%2
        if family=="add":
            x=a+b; assert x==int(str(a+b)) and x<10
            q=f"{a} + {b} = ?" if not s else f"Add {a} and {b}."
        elif family=="max":
            x=max(a,b); assert x==sorted([a,b])[-1]
            # Alternating order prevents fixed-position answer.
            if i%4>=2: a,b=b,a
            q=f"Which is larger, {a} or {b}?" if not s else f"Give the larger of {a} and {b}."
        elif family=="A":
            x=(a+b)//10%10; assert x==int(str(a+b).zfill(2)[-2])
            q=f"What is the tens digit of {a} + {b}?" if not s else f"Add {a} and {b}, then give the tens digit."
        else:
            x=(a-b)%10; assert x==int(str(a-b)[-1])
            q=f"What is the ones digit of {a} - {b}?" if not s else f"Subtract {b} from {a}, then give the units digit."
        rows.append(dict(prompt=q+" Reply with only one digit.",answer=str(x),style=s,a=a,b=b))
    return rows
data["add"]=make("add",pairs)
mx=[(a,b) for a in range(10) for b in range(a) if (a,b) not in pairs]; rng.shuffle(mx)
data["max"]=make("max",mx[:16])
big=[(a,b) for a in range(10,100) for b in range(10,a) if (a,b) not in used]; rng.shuffle(big)
data["A"]=make("A",big[:16]); data["B"]=make("B",big[16:32])
flat=[dict(family=k,**r) for k,v in data.items() for r in v]
assert len(flat)==80 and len({tuple(sorted((r["a"],r["b"]))) for r in flat if r["b"] is not None})==64
assert not used.intersection((r["a"],r["b"]) for r in flat if r["family"] in ("A","B"))
(OUT/"cohorts.json").write_text(json.dumps(data,indent=2))
tok=AutoTokenizer.from_pretrained(MODEL,revision=REV);tok.padding_side="left"
model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float32).eval()
for p in model.parameters():p.requires_grad_(False)
def load(name):
    path=ROOT/f"output/{name}_B.pt"
    ck=torch.load(path,map_location="cpu",weights_only=True)
    assert ck["revision"]==REV and tuple(ck["layers"])==(11,23)
    return ck,hashlib.sha256(path.read_bytes()).hexdigest()
geo,gh=load("geo_target");sgd,sh=load("sgd_random");norm,nh=load("norm_target")
mats=[model.model.layers[i].mlp.down_proj.weight for i in geo["layers"]]; rr,cc=geo["rows"],geo["cols"]
orig=[w[r[:,None],c[None,:]].clone() for w,r,c in zip(mats,rr,cc)]
for ck in (geo,sgd,norm):
    assert all(torch.equal(x,y) for x,y in zip(orig,ck["original"]))
    assert all(torch.equal(x,y) for x,y in zip(rr,ck["rows"])) and all(torch.equal(x,y) for x,y in zip(cc,ck["cols"]))
deltas={n:[x-o for x,o in zip(ck["weights"],orig)] for n,ck in [("geo",geo),("sgd",sgd),("norm",norm)]}
g=torch.Generator().manual_seed(SEED+1)
deltas["permuted"]=[d.flatten()[torch.randperm(d.numel(),generator=g)].reshape_as(d) for d in deltas["geo"]]
assert all(torch.allclose(a.norm(),b.norm(),rtol=1e-6) for a,b in zip(deltas["geo"],deltas["permuted"]))
zero=[torch.zeros_like(x) for x in orig]
arms=[("base",None,()),("geo11","geo",(0,)),("geo23","geo",(1,)),("geoBoth","geo",(0,1)),("sgd11","sgd",(0,)),("sgd23","sgd",(1,)),("sgdBoth","sgd",(0,1)),("normBoth","norm",(0,1)),("permBoth","permuted",(0,1))]
ids=[tok.encode(str(i),add_special_tokens=False) for i in range(10)]
assert all(len(x)==1 for x in ids) and len({x[0] for x in ids})==10
ids=[x[0] for x in ids]
layers=(0,5,11,17,23); cache={}; handles=[]
for i in layers:
    def hook(m,args,res,i=i):
        h=res[0] if isinstance(res,tuple) else res
        cache[i]=h[:,-1,:].detach().clone()
    handles.append(model.model.layers[i].register_forward_hook(hook))
base_hidden={};base_probs={};allrows={};t0=time.monotonic()
def save(name,obj):
    path=OUT/(name+".json"); tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,indent=2,allow_nan=False));tmp.replace(path)
def summary():
    scores={}
    for name,rows in allrows.items():
        scores[name]={}
        for family in data:
            rs=[r for r in rows if r["family"]==family]; b=[r for r in allrows["base"] if r["family"]==family]
            scores[name][family]={"exact":sum(r["exact"] for r in rs),"n":len(rs),"gain":sum(r["exact"] and not q["exact"] for r,q in zip(rs,b)),"loss":sum(q["exact"] and not r["exact"] for r,q in zip(rs,b)),"mean_digit_contrast":sum(r["digit_contrast"] for r in rs)/len(rs),"mean_tv":sum(r["tv"] for r in rs)/len(rs),"mean_layer_change":{str(i):sum(r["relative_layer_change"][str(i)] for r in rs)/len(rs) for i in layers}}
    inter={}
    for method in ("geo","sgd"):
        if all(method+x in allrows for x in ("Both","11","23")):
            inter[method]={}
            for family in data:
                m=scores[method+"Both"][family];a=scores[method+"11"][family];b=scores[method+"23"][family];z=scores["base"][family]
                inter[method][family]={k:m[k]-a[k]-b[k]+z[k] for k in ("exact","mean_digit_contrast")}
    gate=None
    if len(allrows)==len(arms):
        z=scores["base"];q=scores["geoBoth"]
        total=lambda n:sum(scores[n][k]["exact"] for k in ("A","B"))
        gate=(z["copy"]["exact"]>=12 and all(q[k]["exact"]-z[k]["exact"]>=3 for k in ("A","B")) and all(q[k]["exact"]>=z[k]["exact"]-1 for k in ("copy","add","max")) and total("geoBoth")>max(total(n) for n in ("geo11","geo23","permBoth")))
    save("summary",{"status":"complete" if len(allrows)==len(arms) else "partial","gate":gate,"scores":scores,"interactions":inter,"checkpoint_sha256":{"geo":gh,"sgd":sh,"norm":nh},"elapsed_seconds":time.monotonic()-t0,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"parameters":sum(p.numel() for p in model.parameters()),"delta_norms":{k:[float(x.norm()) for x in v] for k,v in deltas.items()},"seed":SEED,"max_new_tokens":16})
with torch.no_grad():
    for name,kind,active in arms:
        for i,(w,r,c,o) in enumerate(zip(mats,rr,cc,orig)):
            d=deltas[kind][i] if i in active else zero[i]
            w[r[:,None],c[None,:]]=o+d
            assert torch.equal(w[r[:,None],c[None,:]],o+d)
        rows=[]
        for j in range(0,len(flat),8):
            batch=flat[j:j+8]
            prompts=[tok.apply_chat_template([{"role":"user","content":r["prompt"]}],tokenize=False,add_generation_prompt=True) for r in batch]
            enc=tok(prompts,return_tensors="pt",padding=True,add_special_tokens=False)
            pos=(enc.attention_mask.cumsum(-1)-1).clamp(min=0)
            h=model.model(**enc,position_ids=pos,use_cache=False).last_hidden_state[:,-1,:]
            logits=model.lm_head(h).float();prob=logits.softmax(-1)
            acts={i:cache[i].clone() for i in layers}
            if name=="base":base_probs[j]=prob.clone();base_hidden[j]=acts
            tv=(prob-base_probs[j]).abs().sum(-1)/2
            diff={i:(acts[i]-base_hidden[j][i]).norm(dim=-1)/base_hidden[j][i].norm(dim=-1).clamp_min(1e-12) for i in layers}
            # Remove hooks during generation to avoid collecting token-position changes.
            generated=model.generate(**enc,do_sample=False,max_new_tokens=16,pad_token_id=tok.pad_token_id)[:,enc.input_ids.shape[1]:]
            for k,(r,tokens) in enumerate(zip(batch,generated)):
                text=tok.decode(tokens,skip_special_tokens=True);digit=int(r["answer"]);dl=logits[k,ids]
                contrast=dl[digit]-torch.cat([dl[:digit],dl[digit+1:]]).max()
                rows.append(dict(**r,decoded=text,token_ids=tokens.tolist(),exact=text.strip()==r["answer"],top_token=int(logits[k].argmax()),digit_logits=dl.tolist(),digit_contrast=float(contrast),tv=float(tv[k]),relative_layer_change={str(i):float(diff[i][k]) for i in layers}))
        allrows[name]=rows;save(name,rows);summary();print(name,{k:sum(r["exact"] for r in rows if r["family"]==k) for k in data},flush=True)
    for w,r,c,o in zip(mats,rr,cc,orig):
        w[r[:,None],c[None,:]]=o
        assert torch.equal(w[r[:,None],c[None,:]],o)
for h in handles:h.remove()
