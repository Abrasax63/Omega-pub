"""COMPAT-01: numerical neural training, no online services or external model."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
import json, hashlib, time, resource, sys
from pathlib import Path
from collections import Counter
import oracle
ROOT=Path(__file__).parent
ARMS=['S','P','PR','R','C','X']
D,H,T=8,16,4
N=D*H+H+H*T+T
COUNTS=Counter()

def parts(p):return p[:128].reshape(8,16),p[128:144],p[144:208].reshape(16,4),p[208:]
def forward(p,x,t):
    w,b,v,c=parts(p); h=np.tanh(x@w+b)
    COUNTS['forward_examples']+=len(x);COUNTS['layer_MACs']+=len(x)*(D*H+H)
    return h@v[:,t]+c[t],h
def gradient(p,x,y,t,den):
    z,h=forward(p,x,t);w,b,v,c=parts(p);d=2*(z-y)/len(y)/den
    dh=d[:,None]*v[:,t]*(1-h*h); gv=np.zeros((H,T));gc=np.zeros(T)
    gv[:,t]=h.T@d;gc[t]=d.sum()
    COUNTS['gradient_calls']+=1;COUNTS['gradient_examples']+=len(x);COUNTS['layer_MACs']+=len(x)*(D*H+H)
    return np.r_[(x.T@dh).ravel(),dh.sum(0),gv.ravel(),gc]
def loss(p,data,t,den):
    x,y=data;z,_=forward(p,x,t);COUNTS['anchor_examples']+=len(y)
    return float(np.mean((z-y)**2)/den)
def adam(p,m,v,k,g):
    k+=1;m=.9*m+.1*g;v=.999*v+.001*g*g
    delta=-.01*(m/(1-.9**k))/(np.sqrt(v/(1-.999**k))+1e-8)
    COUNTS['optimizer_updates']+=1
    return p+delta,m,v,k
def project(delta,gs):
    out=delta.copy()
    for _ in range(3):
        for g in gs:
            dot=float(out@g);COUNTS['projection_dots']+=2
            if dot>0:out-=dot/(float(g@g)+1e-30)*g;COUNTS['projected_constraints']+=1
    return out
def eval_model(p,data,bases,coeff):
    scores=[];preds=[]
    for t,(x,_) in enumerate(data):
        truth=oracle.targets(x,bases[t],coeff[t]);z,_=forward(p,x,t)
        scores.append(oracle.nmse(z,truth));preds.append(z)
    return scores,np.array(preds)
def stable(h):
    h=h-h.mean(0);s=np.linalg.svd(h,compute_uv=False)
    return float(np.sum(s*s)/max(s[0]**2,1e-30))
def checksum(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def make(seed,rho):
    r=np.random.default_rng(np.random.SeedSequence([seed,71]));base=r.normal(size=(D,3))/np.sqrt(D)
    bases=[np.sqrt(rho)*base+np.sqrt(1-rho)*r.normal(size=(D,3))/np.sqrt(D) for _ in range(T)]
    coeff=[r.normal(size=3) for _ in range(T)];data={}
    for split,n,scale,tag in [('train',512,1.,1),('anchor',64,1.,2),('test',256,1.,3),('ood',256,1.5,4)]:
        rr=np.random.default_rng(np.random.SeedSequence([seed,tag,82]));data[split]=[]
        for t in range(T):
            x=rr.normal(size=(n,D))*scale;y=np.tanh(x@bases[t])@coeff[t]
            assert np.max(np.abs(y[:8]-oracle.targets(x[:8],bases[t],coeff[t])))<1e-12
            data[split].append((x,y))
    r=np.random.default_rng(np.random.SeedSequence([seed,90]));p=np.r_[r.normal(0,.3,(D,H)).ravel(),np.zeros(H),r.normal(0,.12,(H,T)).ravel(),np.zeros(T)]
    return bases,coeff,data,p

def reassign(p,m,v,stage,data,den,gn,go):
    # No teacher information: weak-old-use neurons and current residual correlation.
    cosine=float(gn@go)/(np.linalg.norm(gn)*np.linalg.norm(go)+1e-30)
    log={'cosine':cosine,'attempted':False,'accepted':False}
    if cosine>=0:return p,m,v,log
    log['attempted']=True;COUNTS['reassign_attempts']+=1
    w,b,read,c=parts(p);utility=np.zeros(H)
    before=[loss(p,data['anchor'][t],t,den[t]) for t in range(stage)]
    for t in range(stage):
        _,h=forward(p,data['anchor'][t][0],t);utility+=np.mean((h*read[:,t])**2,0)
    ids=np.argsort(utility)[:2];q=p.copy();qw,qb,qv,qc=parts(q)
    x,y=data['train'][stage];z,_=forward(p,x,stage);direction=x.T@(y-z)
    direction/=max(np.linalg.norm(direction),1e-30)
    for j,u in enumerate(ids):
        qw[:,u]=direction*(.7 if j==0 else -.7);qb[u]=0;qv[u,:stage]=0;qv[u,stage]=.03*(1 if j==0 else -1)
    after=[loss(q,data['anchor'][t],t,den[t]) for t in range(stage)]
    log.update(neurons=ids.tolist(),before=before,after=after)
    if all(a<=b+.005 for a,b in zip(after,before)):
        changed=q!=p;m=m.copy();v=v.copy();m[changed]=0;v[changed]=0
        log['accepted']=True;COUNTS['reassign_accepted']+=1
        return q,m,v,log
    return p,m,v,log

def execute(seed,rho,outdir):
    global COUNTS
    bases,coeff,data,p0=make(seed,rho);den=[max(np.mean(y*y),1e-12) for x,y in data['train']]
    COUNTS=Counter();r=np.random.default_rng(np.random.SeedSequence([seed,91]));p=p0.copy();m=np.zeros(N);v=np.zeros(N);k=0
    t0=time.perf_counter();c0=time.process_time()
    for _ in range(160):
        ix=r.choice(512,32,replace=False);x,y=data['train'][0];p,m,v,k=adam(p,m,v,k,gradient(p,x[ix],y[ix],0,den[0]))
    initial=(p.copy(),m.copy(),v.copy(),k);base_scores,base_pred=eval_model(p,data['test'],bases,coeff)
    init_cost=dict(COUNTS);init_time={'wall_s':time.perf_counter()-t0,'cpu_s':time.process_time()-c0}
    archive={};record={'seed':seed,'rho':rho,'baseline_scores':base_scores,'initial_counts':init_cost,'initial_time':init_time,'data_hash':{s:[checksum(x) for x,y in d] for s,d in data.items()},'arms':{}}
    np.savez_compressed(outdir/f'data_{seed}_{rho}.npz',**{f'{s}_{t}_{k}':a for s,d in data.items() for t,xy in enumerate(d) for k,a in zip(['x','y'],xy)},bases=np.array(bases),coeff=np.array(coeff),initial_p=initial[0],initial_m=initial[1],initial_v=initial[2],initial_k=initial[3])
    rng=np.random.default_rng(np.random.SeedSequence([seed,92]));orders={t:rng.permutation(512) for t in range(1,T)}
    replay={t:[[rng.choice(512,32,replace=False) for old in range(t)] for step in range(16)] for t in range(1,T)}
    for arm in ARMS:
        COUNTS=Counter();p,m,v,k=(a.copy() if isinstance(a,np.ndarray) else a for a in initial)
        t0=time.perf_counter();c0=time.process_time();history=[];events=[];movement=set();reference_h=forward(p,data['anchor'][0][0],0)[1];gram0=reference_h@reference_h.T
        for stage in range(1,T):
            x,y=data['train'][stage];anchor_before=[loss(p,data['anchor'][t],t,den[t]) for t in range(stage)]
            ix=orders[stage].copy();oldg=[]
            for t in range(stage):
                ax,ay=data['anchor'][t];oldg.append(gradient(p,ax,ay,t,den[t]))
            go=np.mean(oldg,0);gn=gradient(p,x[ix[:32]],y[ix[:32]],stage,den[stage])
            if arm=='R':p,m,v,ev=reassign(p,m,v,stage,data,den,gn,go);events.append(ev)
            if arm=='C':
                alignment=np.array([gradient(p,x[j:j+1],y[j:j+1],stage,den[stage])@go for j in ix])
                ix=ix[np.argsort(-alignment,kind='stable')]
            for step in range(16):
                for repeat in range(2 if arm=='X' else 1):
                    ii=ix[step*32:(step+1)*32];gs=[gradient(p,x[ii],y[ii],stage,den[stage])]
                    for t in range(stage):
                        rx,ry=data['train'][t];jj=replay[stage][step][t];gs.append(gradient(p,rx[jj],ry[jj],t,den[t]))
                    g=np.mean(gs,0);risk=[];q,mm,vv,kk=adam(p,m,v,k,g)
                    # Check actual Adam displacement, not just raw gradient.
                    if arm in ['P','PR','R']:
                        delta=project(q-p,gs[1:]);q=p+delta
                    pre=[loss(p,data['anchor'][t],t,den[t]) for t in range(stage)]
                    post=[loss(q,data['anchor'][t],t,den[t]) for t in range(stage)]
                    COUNTS['anchor_increases_gt_002']+=sum(a>b+.002 for a,b in zip(post,pre))
                    if arm in ['PR','R'] and any(a>b+.002 for a,b in zip(post,anchor_before)):
                        rg=[]
                        for t in range(stage):
                            ax,ay=data['anchor'][t];rg.append(gradient(q,ax,ay,t,den[t]))
                        q,mm,vv,kk=adam(q,mm,vv,kk,np.mean(rg,0));COUNTS['repair_updates']+=1
                    movement.update(np.flatnonzero(q!=p).tolist());p,m,v,k=q,mm,vv,kk
                    assert len(p)==N and np.all(np.isfinite(p))
                if step+1 in [8,16]:
                    scores,pred=eval_model(p,data['test'],bases,coeff);ood,op=eval_model(p,data['ood'],bases,coeff)
                    _,hh=forward(p,data['anchor'][0][0],0);gram=hh@hh.T
                    history.append({'stage':stage,'step':step+1,'scores':scores,'ood':ood,'stable_rank':stable(hh),'gram_drift':float(np.linalg.norm(gram-gram0)/max(np.linalg.norm(gram0),1e-30))})
                    key=f'{arm}_{stage}_{step+1}'
                    archive[key+'_p']=p.copy();archive[key+'_m']=m.copy();archive[key+'_v']=v.copy();archive[key+'_k']=np.array(k);archive[key+'_pred']=pred;archive[key+'_ood_pred']=op
            # Last step compass, independent of teacher geometry.
            gg=[]
            for t in range(stage+1):
                ax,ay=data['anchor'][t];gg.append(gradient(p,ax,ay,t,den[t]))
            history[-1]['cosines_new_old']=[float(gg[-1]@a)/(np.linalg.norm(gg[-1])*np.linalg.norm(a)+1e-30) for a in gg[:-1]]
        # Fresh-state inference after removing every helper is the same forward.
        record['arms'][arm]={'history':history,'events':events,'counts':dict(COUNTS),'modified_parameter_count':len(movement),'cpu_s':time.process_time()-c0,'wall_s':time.perf_counter()-t0,'final_optimizer_k':k}
    archive['rng_state_json']=np.array(json.dumps(rng.bit_generator.state));np.savez_compressed(outdir/f'checkpoints_{seed}_{rho}.npz',**archive)
    return record

def controls():
    r=np.random.default_rng(42);p=r.normal(0,.2,N);x=r.normal(size=(7,D));y=r.normal(size=7)
    g=gradient(p,x,y,2,1.);numeric=[]
    for j in range(N):
        e=np.zeros(N);e[j]=1e-6
        numeric.append((np.mean((forward(p+e,x,2)[0]-y)**2)-np.mean((forward(p-e,x,2)[0]-y)**2))/2e-6)
    error=float(np.max(np.abs(g-numeric)));assert error<1e-7
    w,b,v,c=parts(p);perm=r.permutation(H);sign=r.choice([-1,1],H);q=np.r_[(w[:,perm]*sign).ravel(),b[perm]*sign,(v[perm]*sign[:,None]).ravel(),c]
    diff=float(np.max(np.abs(forward(p,x,2)[0]-forward(q,x,2)[0])));assert diff<1e-12
    rot=np.linalg.qr(r.normal(size=(H,H)))[0];q=np.r_[(w@rot).ravel(),b@rot,(rot.T@v).ravel(),c]
    rotation_error=float(np.mean((forward(p,x,2)[0]-forward(q,x,2)[0])**2))
    assert rotation_error>1e-10
    return {'gradient_max_abs':error,'signed_permutation_max_abs':diff,'general_rotation_mse':rotation_error}

if __name__=='__main__':
    out=ROOT/'results';out.mkdir(exist_ok=True);start=time.perf_counter();cpu=time.process_time()
    check=controls();records=[]
    for seed in range(31001,31013):
        for rho in [0.,.5,1.]:
            rec=execute(seed,rho,out);records.append(rec);(out/f'{seed}_{rho}.json').write_text(json.dumps(rec,indent=2,allow_nan=False));print(seed,rho,'done',flush=True)
    report={'protocol_sha256':hashlib.sha256((ROOT/'PROTOCOL.md').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numpy':np.__version__,'parameters':N,'parameter_bytes':N*8,'adam_bytes':N*16,'train_bytes_per_game':4*512*9*8,'anchor_bytes_per_game':4*64*9*8,'controls':check,'wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,'max_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'records':records}
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print('COMPLETE',report['wall_s'],flush=True)
