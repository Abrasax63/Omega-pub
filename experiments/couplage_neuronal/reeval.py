"""Post-hoc correction, new held-out pairs, no fitting or checkpoint selection."""
import json, random, time
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from run import MODEL,REV,ARMS,prompt,oracle
ROOT=Path("experiments/couplage_neuronal")
OUT=ROOT/"output02"
OUT.mkdir(exist_ok=True)
torch.set_num_threads(2)
torch.manual_seed(120226)
old=json.loads((ROOT/"output/cohorts.json").read_text())
used={(r["a"],r["b"]) for r in old["cal"]+sum(old["pools"].values(),[])+sum(old["tests"].values(),[])}
pairs=[(a,b) for a in range(10,100) for b in range(10,a) if (a,b) not in used]
random.Random(120226).shuffle(pairs)
data={}
for op in ("A","B","R1","R2"):
    data[op]=[]
    for i in range(32):
        a,b=pairs.pop()
        data[op].append(dict(a=a,b=b,style=i%2,prompt=prompt(op,a,b,i%2),answer=oracle(op,a,b)))
assert len({(r["a"],r["b"]) for v in data.values() for r in v})==128
assert not used.intersection((r["a"],r["b"]) for v in data.values() for r in v)
(OUT/"cohorts.json").write_text(json.dumps(data,indent=2))
tok=AutoTokenizer.from_pretrained(MODEL,revision=REV)
tok.padding_side="left"
model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float32).eval()
for p in model.parameters():p.requires_grad_(False)
ck0=torch.load(ROOT/"output/geo_target_B.pt",map_location="cpu",weights_only=True)
matrices=[model.model.layers[i].mlp.down_proj.weight for i in ck0["layers"]]
rr,cc=ck0["rows"],ck0["cols"]
orig=[w[r[:,None],c[None,:]].clone() for w,r,c in zip(matrices,rr,cc)]
assert all(torch.equal(x,y) for x,y in zip(orig,ck0["original"]))
t0=time.monotonic()
@torch.no_grad()
def evaluate(rows,mode):
    result=[]
    for j in range(0,len(rows),8):
        batch=rows[j:j+8]
        prompts=[r["prompt"] if mode=="raw" else tok.apply_chat_template([{"role":"user","content":r["prompt"].removesuffix(" Answer:")}],tokenize=False,add_generation_prompt=True) for r in batch]
        enc=tok(prompts,return_tensors="pt",padding=True,add_special_tokens=False)
        ids=model.generate(**enc,do_sample=False,max_new_tokens=8,pad_token_id=tok.pad_token_id)
        generated=ids[:,enc.input_ids.shape[1]:]
        for r,g in zip(batch,generated):
            s=tok.decode(g,skip_special_tokens=True)
            result.append(dict(**r,decoded=s,token_ids=g.tolist(),exact=s.strip()==r["answer"]))
    return {"n":len(result),"accuracy":sum(x["exact"] for x in result)/len(result),"rows":result}
# Raw vs chat for every arm on same unseen tasks. A-phase checkpoints for retention.
scores={}
for arm,phase in [("base",None)]+[(a,p) for a,_,_ in ARMS for p in ("A","B")]:
    with torch.no_grad():
        weights=orig
        if phase:
            ck=torch.load(ROOT/f"output/{arm}_{phase}.pt",map_location="cpu",weights_only=True)
            assert ck["revision"]==REV and all(torch.equal(a,b) for a,b in zip(ck["rows"],rr)) and all(torch.equal(a,b) for a,b in zip(ck["cols"],cc))
            assert all(torch.equal(a,b) for a,b in zip(ck["original"],orig))
            weights=ck["weights"]
        for w,r,c,v in zip(matrices,rr,cc,weights):w[r[:,None],c[None,:]]=v
    name=arm+("_"+phase if phase else "")
    modes=("raw","chat") if phase!="A" else ("chat",)
    result={mode:{op:evaluate(rows,mode) for op,rows in data.items()} for mode in modes}
    (OUT/f"{name}.json").write_text(json.dumps(result,indent=2))
    scores[name]={mode:{op:v["accuracy"] for op,v in ops.items()} for mode,ops in result.items()}
    (OUT/"summary.json").write_text(json.dumps({"scores":scores,"elapsed_seconds":time.monotonic()-t0,"status":"diagnostic_only","max_new_tokens":8,"seed":120226},indent=2))
    print(name,scores[name],flush=True)
