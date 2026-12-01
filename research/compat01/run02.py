"""Bounded causal ablation, fresh seeds; run.py is unchanged."""
import run as base
import json,time,hashlib,resource
import numpy as np
from pathlib import Path
ROOT=Path(__file__).parent
original=base.reassign

def sham(p,m,v,stage,data,den,gn,go):
    cosine=float(gn@go)/(np.linalg.norm(gn)*np.linalg.norm(go)+1e-30)
    log={'cosine':cosine,'attempted':False,'accepted':False}
    if cosine>=0:return p,m,v,log
    log['attempted']=True;base.COUNTS['reassign_attempts']+=1
    w,b,read,c=base.parts(p);utility=np.zeros(base.H)
    before=[base.loss(p,data['anchor'][t],t,den[t]) for t in range(stage)]
    for t in range(stage):
        _,h=base.forward(p,data['anchor'][t][0],t);utility+=np.mean((h*read[:,t])**2,0)
    ids=np.argsort(utility)[:2];q=p.copy();qw,qb,qv,qc=base.parts(q)
    seed=int.from_bytes(hashlib.sha256(p.tobytes()+bytes([stage])).digest()[:8],'little')
    rr=np.random.default_rng(seed);direction=rr.normal(size=8);direction/=np.linalg.norm(direction)
    # Count the same current-data forward as R, even though its residual is unused.
    base.forward(p,data['train'][stage][0],stage)
    for j,u in enumerate(ids):
        qw[:,u]=direction*(.7 if j==0 else -.7);qb[u]=0;qv[u,:stage]=0;qv[u,stage]=.03*(1 if j==0 else -1)
    after=[base.loss(q,data['anchor'][t],t,den[t]) for t in range(stage)]
    log.update(neurons=ids.tolist(),before=before,after=after)
    if all(a<=b+.005 for a,b in zip(after,before)):
        changed=q!=p;m=m.copy();v=v.copy();m[changed]=0;v[changed]=0
        log['accepted']=True;base.COUNTS['reassign_accepted']+=1
        return q,m,v,log
    return p,m,v,log

if __name__=='__main__':
    start=time.perf_counter();cpu=time.process_time();out=ROOT/'results02';out.mkdir(exist_ok=True)
    controls=base.controls();records=[]
    for seed in range(32001,32013):
        for rho in [0.,.5,1.]:
            a=out/'main';b=out/'sham';a.mkdir(exist_ok=True);b.mkdir(exist_ok=True)
            base.ARMS=['PR','R'];base.reassign=original;r=base.execute(seed,rho,a)
            base.ARMS=['R'];base.reassign=sham;s=base.execute(seed,rho,b)
            assert r['data_hash']==s['data_hash'] and r['baseline_scores']==s['baseline_scores']
            r['arms']['SHAM']=s['arms']['R'];r['duplicate_initial_counts']=s['initial_counts'];r['duplicate_initial_time']=s['initial_time']
            records.append(r);(out/f'{seed}_{rho}.json').write_text(json.dumps(r,indent=2,allow_nan=False));print(seed,rho,'done',flush=True)
    report={'protocol_sha256':hashlib.sha256((ROOT/'PROTOCOL_02.md').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'base_script_sha256':hashlib.sha256((ROOT/'run.py').read_bytes()).hexdigest(),'numpy':np.__version__,'parameters':base.N,'controls':controls,'wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,'max_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'records':records}
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print('COMPLETE',report['wall_s'],flush=True)
