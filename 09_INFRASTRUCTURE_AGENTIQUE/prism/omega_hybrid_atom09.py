"""ATOM-09 preregistration, 2026-12-01. Diagnostic only; no weight updates.
24 stateless calls maximum, 8 cases x A/B/C, no retries. A sees directed
graph + designated triple, B sees only sensor bits, C sees sensor bits and
independently verified verdict. Same JSON contract. No examples with values.
All eight bit patterns once, fresh graphs modulo S4 vs reconstructed archives.
Gate: 8/8 complete exact per arm, strict bool JSON and correct 110. Compare
per-case bits, logic conditional on emitted bits, truth and format separately.
384 input / 64 output tokens per call; 5% matching per case and across arms.
Tokenize rendered chat template before ANY generation; stop on mismatch or
missing cost. Full reports preserved even on failure. No paid inference API.
Historical scope: reproducible ATOM08/TRANSFER05/TUTOR07/clinic default
equivalence practice manifests, not inaccessible historical raw archives.
B/C deliberately repeat Boolean patterns already seen in ATOM08; novelty
is graph-level only, not novelty of the truth table. Descriptive only.
"""
import argparse
import hashlib
import itertools
import json
import random
import time
import resource
from pathlib import Path
from urllib.request import Request, urlopen

from omega_hybrid_exact_sensor import inspect_atom
import omega_hybrid_atom08 as old
import omega_hybrid_transfer05 as transfer
import omega_hybrid_tutor07 as tutor
import omega_hybrid_example_clinic as clinic
from real_abstraction_trial import RealClient

SEED="omega-atom09-2026-12-01-preregister-v1"
ARMS=("A","B","C")
BITS=("xy","yz","xz")
FIELDS=(*BITS,"violates")
SYSTEM="Read only the supplied data. Return exactly one JSON object with the four Boolean fields xy,yz,xz,violates. No extra keys or explanation."
RULE="A violation of transitivity for this ordered triple occurs exactly when xy AND yz AND NOT xz. The fields xy,yz,xz record the three directed membership bits. Do not infer missing edges."
TABLE=(False,False,False,False,False,False,True,False)
MAX_IN=384
MAX_OUT=64
MODEL_SHA=old.MODEL_SHA

def canon(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False)

def digest(obj):
    return hashlib.sha256(canon(obj).encode()).hexdigest()

def write(root,name,data):
    root.mkdir(parents=True,exist_ok=True)
    p=root/name
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    t.replace(p)

def key(graph):
    ns=graph["nodes"]
    assert len(ns)==4 and len(set(ns))==4
    return min(tuple(sorted((m[a],m[b]) for a,b in graph["edges"]))
               for perm in itertools.permutations(range(4))
               for m in (dict(zip(ns,perm)),))

def verdict(bits):
    return TABLE[4*int(bits["xy"])+2*int(bits["yz"])+int(bits["xz"])]

def independent(graph):
    ns=graph["nodes"]
    idx={n:i for i,n in enumerate(ns)}
    mat=[[0]*len(ns) for _ in ns]
    for a,b in graph["edges"]:
        assert not mat[idx[a]][idx[b]], "DUPLICATE_EDGE"
        mat[idx[a]][idx[b]]=1
    x,y,z=map(idx.__getitem__,graph["triple"])
    b=dict(zip(BITS,map(bool,(mat[x][y],mat[y][z],mat[x][z]))))
    return {**b,"violates":verdict(b)}

def manifest():
    previous={}
    previous["ATOM08"]=old.make_manifest()[0]["graphs"]
    previous["TRANSFER05"]=transfer.make_manifest()[0]["cases"]
    previous["TUTOR07_TRAIN"]=tutor.make_training()
    practice=clinic.practice_pack("equivalence relation")
    assert practice["status"]=="PRACTICE_ONLY_NOT_HOLDOUT",practice
    previous["CLINIC"]=practice["model_inputs"]["examples"]
    excluded={key(g) for graphs in previous.values() for g in graphs}
    known=set(excluded)
    qs=[];answers=[];sensor_results=[]
    rng=random.Random(SEED)
    for mask in range(8):
        for attempt in range(1000):
            ns=["v"+str(i) for i in range(4)]
            order=rng.sample(ns,4)
            x,y,z,_=order
            target=[(x,y),(y,z),(x,z)]
            b=dict(zip(BITS,(bool(mask&4),bool(mask&2),bool(mask&1))))
            edges={e for k,e in zip(BITS,target) if b[k]}
            extra=[(a,c) for a in ns for c in ns if (a,c) not in target]
            edges.update(rng.sample(extra,5))
            # Exclude entire reflexive-symmetric family used in earlier tests.
            if all((a,a) in edges for a in ns) and all((c,a) in edges for a,c in edges):
                continue
            g={"nodes":ns,"edges":[list(e) for e in sorted(edges)],"triple":[x,y,z]}
            k=key(g)
            if k in known: continue
            known.add(k);break
        else: raise RuntimeError("NEW_COHORT_EXHAUSTED")
        truth=independent(g)
        sensor=inspect_atom(g)
        assert truth=={**sensor["bits"],"violates":sensor["violates_transitivity_for_this_triple"]}
        assert truth=={**b,"violates":TABLE[mask]}
        ident=digest({"seed":SEED,"graph":g})[:16]
        qs.append({"id":ident,**g})
        answers.append({"id":ident,**truth})
        sensor_results.append({"id":ident,"sensor":sensor})
    rng.shuffle(qs)
    assert len({key(g) for g in qs})==8
    assert not ({key(g) for g in qs}&excluded)
    assert len({tuple(a[k] for k in BITS) for a in answers})==8
    return qs,answers,sensor_results,{"archive_counts":{k:len(v) for k,v in previous.items()},
      "archive_sha256":{k:digest(v) for k,v in previous.items()},"excluded_graph_orbits":len(excluded),
      "scope":"RECONSTRUCTIBLE_PR250_CORPORA_ONLY; truth table already exposed; other historical graphs unverified"}

def strict(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError("DUPLICATE_KEY")
            d[k]=v
        return d
    try:
        p=json.loads(raw,object_pairs_hook=pairs)
        if type(p) is not dict or set(p)!=set(FIELDS) or any(type(v) is not bool for v in p.values()):
            return None
        return p
    except (ValueError,TypeError):
        return None

def score(raw,truth):
    p=strict(raw)
    return {"format":p is not None,"bits":p is not None and all(p[k]==truth[k] for k in BITS),
            "individual_bits":sum(p[k]==truth[k] for k in BITS) if p is not None else 0,
            "logic_given_emitted_bits":p is not None and p["violates"]==verdict(p),
            "verdict":p is not None and p["violates"]==truth["violates"],
            "exact":p==truth}

def prompt(g,sensor,arm):
    if arm=="A":
        data={"nodes":g["nodes"],"triple":g["triple"],"edges":g["edges"]}
        task="Read the exhaustive directed edge list; then compute the violation for the designated triple."
    elif arm=="B":
        data=sensor["bits"]
        task="The three membership bits are supplied exactly; compute the violation."
    else:
        data={**sensor["bits"],"violates":sensor["violates_transitivity_for_this_triple"]}
        task="All four values are supplied exactly; reproduce them."
    return task+"\nData: "+canon(data)+"\n"+RULE

def messages(p):
    return [{"role":"system","content":SYSTEM},{"role":"user","content":p}]

def post(endpoint,path,data):
    req=Request(endpoint.rstrip("/")+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=30) as resp:
        return json.load(resp)

def token_count(endpoint,p):
    # Fail closed if server does not expose the actual rendered chat template.
    rendered=post(endpoint,"/apply-template",{"messages":messages(p),"add_generation_prompt":True})
    text=rendered["prompt"]
    tok=post(endpoint,"/tokenize",{"content":text,"add_special":False,"parse_special":True})
    return len(tok["tokens"])

def prepare(endpoint,qs,sensors):
    plans=[]
    sm={r["id"]:r["sensor"] for r in sensors}
    orders=list(itertools.permutations(ARMS))
    for i,g in enumerate(qs):
        prompts={a:prompt(g,sm[g["id"]],a) for a in ARMS}
        counts={a:token_count(endpoint,p) for a,p in prompts.items()}
        target=max(counts.values())
        for a in ARMS:
            for _ in range(100):
                if counts[a]>=target*.97: break
                prompts[a]+="\nNeutral note."
                counts[a]=token_count(endpoint,prompts[a])
            else: raise RuntimeError("PADDING_EXHAUSTED")
        if max(counts.values())>MAX_IN or min(counts.values())<.95*max(counts.values()):
            raise RuntimeError("PRECALL_BUDGET_MISMATCH")
        plans.append({"id":g["id"],"order":list(orders[i%6]),"prompts":prompts,"counts":counts})
    totals={a:sum(p["counts"][a] for p in plans) for a in ARMS}
    assert min(totals.values())>=.95*max(totals.values()),"TOTAL_PRECALL_BUDGET_MISMATCH"
    return plans

def summarize(rows,answers):
    truth={a["id"]:{k:a[k] for k in FIELDS} for a in answers}
    metrics={}
    for arm in ARMS:
        outputs=[r for r in rows if r["arm"]==arm]
        s=[score(r["raw"],truth[r["id"]]) for r in outputs]
        metrics[arm]={k:sum(v[k] for v in s) for k in ("format","bits","individual_bits","logic_given_emitted_bits","verdict","exact")}
        metrics[arm].update(n=len(s),positive_exact=sum(v["exact"] for r,v in zip(outputs,s) if truth[r["id"]]["violates"]),
            input_tokens=sum(r["usage"]["prompt_tokens"] for r in outputs),
            output_tokens=sum(r["usage"]["completion_tokens"] for r in outputs),
            seconds=sum(r["time_s"] for r in outputs))
    return metrics

def preflight(root):
    start=time.monotonic()
    q,a,s,ex=manifest()
    write(root,"model_inputs.json",q);write(root,"oracle_only.json",a);write(root,"sensor_only.json",s)
    write(root,"preflight.json",{"status":"OFFLINE_PREFLIGHT_PASSED","inputs_sha256":digest(q),"oracle_sha256":digest(a),
        "sensor_sha256":digest(s),"exclusions":ex,"seconds":time.monotonic()-start})
    # Negative controls for strict parser and truth table, not a model simulation.
    assert strict('{"xy":true,"xy":true,"yz":true,"xz":false,"violates":true}') is None
    assert strict('{"xy":1,"yz":true,"xz":false,"violates":true}') is None
    assert sum(TABLE)==1 and TABLE[6]
    for truth in a:
        t={k:truth[k] for k in FIELDS}
        assert score(canon(t),t)["exact"]
        assert not score(canon({**t,"violates":not t["violates"]}),t)["exact"]
    return q,a,s

def run(root,endpoint):
    start=time.monotonic()
    report={"status":"STARTED","attempted_calls":0,"rows":[],"model_sha256":MODEL_SHA,
            "weights_updated":False,"new_competences_certified":0,"paid_model_calls":0}
    write(root,"report.json",report)
    try:
        q,a,s=preflight(root)
        report["input_manifest_sha256"]=digest(q);report["oracle_manifest_sha256"]=digest(a)
        plans=prepare(endpoint,q,s)
        write(root,"frozen_prompts.json",plans)
        report["prompt_manifest_sha256"]=digest(plans)
        report["preparation_seconds"]=time.monotonic()-start
        write(root,"report.json",report)
        client=RealClient(endpoint)
        truth={r["id"]:{k:r[k] for k in FIELDS} for r in a}
        for plan in plans:
            for arm in plan["order"]:
                p=plan["prompts"][arm]
                report["attempted_calls"]+=1
                write(root,"report.json",report)
                result=client(messages(p),MAX_OUT)
                raw=result["text"]; usage=result["usage"]
                row={"id":plan["id"],"arm":arm,"raw":raw,"raw_sha256":hashlib.sha256(raw.encode()).hexdigest(),
                     "prompt_sha256":digest(messages(p)),"usage":usage,"time_s":result["time_s"],
                     "finish_reason":result.get("finish_reason")}
                report["rows"].append(row)
                write(root,"report.json",report)
                if not (type(usage.get("prompt_tokens")) is int and type(usage.get("completion_tokens")) is int):
                    raise RuntimeError("MISSING_COST")
                if not (0<usage["prompt_tokens"]<=MAX_IN and 0<=usage["completion_tokens"]<=MAX_OUT):
                    raise RuntimeError("ACTUAL_CAP_EXCEEDED")
                if abs(usage["prompt_tokens"]-plan["counts"][arm])>2:
                    raise RuntimeError("ACTUAL_TEMPLATE_TOKEN_MISMATCH")
                row["score"]=score(raw,truth[plan["id"]])
                write(root,"report.json",report)
            rr=report["rows"][-3:]
            counts=[r["usage"]["prompt_tokens"] for r in rr]
            if min(counts)<.95*max(counts):
                raise RuntimeError("ACTUAL_PAIRED_BUDGET_MISMATCH")
        m=summarize(report["rows"],a);report["metrics"]=m
        actual=[m[k]["input_tokens"] for k in ARMS]
        assert min(actual)>=.95*max(actual),"ACTUAL_TOTAL_BUDGET_MISMATCH"
        assert len(report["rows"])==24 and report["attempted_calls"]==24
        assert all(m[k]["n"]==8 for k in ARMS)
        report["gates"]={k:m[k]["exact"]==8 and m[k]["positive_exact"]==1 for k in ARMS}
        report["status"]="ALL_ATOMIC_GATES_PASSED_DESCRIPTIVE_ONLY" if all(report["gates"].values()) else "ATOMIC_GATE_NOT_PASSED"
    except Exception as exc:
        report["status"]="INDETERMINATE"
        report["error"]=type(exc).__name__+": "+str(exc)
        raise
    finally:
        report["total_python_wall_seconds"]=time.monotonic()-start
        report["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        write(root,"report.json",report)
        print(canon({"status":report["status"],"attempted_calls":report["attempted_calls"],"metrics":report.get("metrics"),"error":report.get("error")}),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--server",default="http://127.0.0.1:8080")
    p.add_argument("--offline",action="store_true")
    args=p.parse_args()
    if args.offline: preflight(args.output)
    else: run(args.output,args.server)
