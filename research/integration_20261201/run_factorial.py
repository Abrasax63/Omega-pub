"""Prospective bounded factorial neural experiment; see PREREG.md."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import copy, hashlib, json, time, resource
from pathlib import Path
import numpy as np
import torch as T
T.set_num_threads(1)
P=Path(__file__).parent
D=[8,24,24,16,4]
ARMS=['sgd','geometry','repair','combined','rotated_combined','shuffled_combined','compute_geometry']

def layers(m): return [x for x in m if isinstance(x,T.nn.Linear)]
def hidden(m,x):
    h=[x]
    for l in layers(m)[:3]: h.append(T.tanh(l(h[-1])))
    return h
def aug(x): return T.cat([x,T.ones(len(x),1)],1)
def weight(l): return T.cat([l.weight.T,l.bias[None]],0)
def loss(m,pair): return float((m(pair[0])-pair[1]).square().mean())
def metric(m,x):
    h=hidden(m,x); out=[]
    for i in range(3):
        a=aug(h[i]).double(); g=(1-h[i+1].double().square()).square().mean(1)
        s=(a.T*g)@a/len(a)
        out.append(T.linalg.inv(T.eye(len(s),dtype=T.float64)+5*len(s)*s/s.trace().clamp_min(1e-12)).float())
    return out
def select(m,x,n=16):
    a=aug(hidden(m,x)[1]).double(); iv=T.eye(a.shape[1],dtype=T.float64)*10; ids=[]
    for _ in range(min(n,len(x))):
        scores=((a@iv)*a).sum(1); scores[ids]=-float('inf'); j=int(scores.argmax()); u=iv@a[j]
        iv-=T.outer(u,u)/(1+a[j]@u); ids.append(j)
    return T.tensor(ids)
@T.no_grad()
def add_bank(m,bank,x):
    z=layers(m)[1](hidden(m,x)[1])
    if bank is not None: x=T.cat([bank[0],x]); z=T.cat([bank[1],z])
    ids=select(m,x); return x[ids].clone(),z[ids].clone()
@T.no_grad()
def correction(m,bank,cur,shuffle=False):
    x,z=bank; a=aug(hidden(m,x)[1]); b=aug(hidden(m,cur)[1]); w=weight(layers(m)[1]); s=(128/len(x))**.5
    residual=(z-a@w)*s; design=T.cat([a*s,b]).double(); target=T.cat([residual,T.zeros(len(b),24)]).double()
    gram=design.T@design; lam=.01*gram.trace()/len(gram)+1e-8
    delta=T.linalg.solve(gram+lam*T.eye(len(gram),dtype=T.float64),design.T@target).float()
    if shuffle:
        target=T.cat([T.roll(residual,1,0),T.zeros(len(b),24)]).double()
        sham=T.linalg.solve(gram+lam*T.eye(len(gram),dtype=T.float64),design.T@target).float()
        delta=sham*delta.norm()/sham.norm().clamp_min(1e-12)
    return delta
@T.no_grad()
def apply(m,d):
    l=layers(m)[1]; l.weight.add_(d[:-1].T); l.bias.add_(d[-1])
def run(seed,rg):
    r=np.random.default_rng(seed+10000*rg); T.manual_seed(seed+10000*rg)
    m=T.nn.Sequential(*sum(([T.nn.Linear(a,b),T.nn.Tanh()] if i<3 else [T.nn.Linear(a,b)] for i,(a,b) in enumerate(zip(D,D[1:]))),[]))
    A=r.normal(size=(8,12))/np.sqrt(8); B=r.normal(size=(12,4))/np.sqrt(12); C=r.normal(size=(9,8,4))/np.sqrt(8)
    centres=np.zeros((9,8))
    for j in range(9): centres[j,j//2]=(-1 if j%2==0 else 1)*(.45 if rg else 1.6)
    def samples(n,j):
        x=r.normal(size=(n,8))*.65+centres[j]; y=np.tanh(x@A)@B
        if j: y+=.6*np.tanh(x@C[j])
        return T.tensor(x,dtype=T.float32),T.tensor(y,dtype=T.float32)
    tr=[samples(768 if j==0 else 512,j) for j in range(9)]; audits=[samples(256,j) for j in range(9)]; pools=[samples(128,j)[0] for j in range(9)]
    for j in range(9):
        assert not {bytes(v.numpy()) for v in tr[j][0]} & {bytes(v.numpy()) for v in audits[j][0]}
    adam=T.optim.Adam(m.parameters(),lr=.008)
    for _ in range(300):
        ii=r.integers(768,size=64); adam.zero_grad(); (m(tr[0][0][ii])-tr[0][1][ii]).square().mean().backward(); adam.step()
    with T.no_grad(): pre=metric(m,pools[0][:64]); initial=[loss(m,p) for p in audits]; ref=layers(m)[1](hidden(m,audits[0][0])[1]).clone()
    qr=np.random.default_rng(seed+rg*10000+700000); rotated=[]
    for mat in pre:
        q=T.tensor(np.linalg.qr(qr.normal(size=mat.shape))[0],dtype=T.float32); rotated.append(q@mat@q.T)
    batches=[r.integers(512,size=(32,64)) for _ in range(8)]; schedules=[[] for _ in range(8)]; rows=[];saved={}
    for mode in ARMS:
        tick=time.perf_counter();net=copy.deepcopy(m);has_geo=mode not in ['sgd','repair'];has_repair=mode in ['repair','combined','rotated_combined','shuffled_combined']
        use_bank=has_repair or mode=='compute_geometry';bank=add_bank(net,None,pools[0]) if use_bank else None
        acquired=[initial[0]]; history=[]; normerr=0.; repair_seconds=0.; correction_solves=0
        for j in range(1,9):
            with T.no_grad(): before=[loss(net,p) for p in audits]
            x,y=tr[j]
            for k,ii in enumerate(batches[j-1]):
                net.zero_grad();(net(x[ii])-y[ii]).square().mean().backward()
                with T.no_grad():
                    grads=[-T.cat([l.weight.grad.T,l.bias.grad[None]],0) for l in layers(net)]
                    norms=[float(z.norm())*.04 for z in grads] if mode=='sgd' else schedules[j-1][k]
                    if mode=='sgd': schedules[j-1].append(norms)
                    for i,(l,z,norm) in enumerate(zip(layers(net),grads,norms)):
                        d=(rotated if mode=='rotated_combined' else pre)[i]@z if has_geo and i<3 else z
                        if norm and float(d.norm())<1e-12: raise RuntimeError('zero direction')
                        d=d*(norm/max(float(d.norm()),1e-12)); normerr=max(normerr,abs(float(d.norm())-norm))
                        l.weight.add_(d[:-1].T);l.bias.add_(d[-1])
            with T.no_grad():
                before_repair=[loss(net,p) for p in audits];delta=None
                if use_bank:
                    ts=time.perf_counter();delta=correction(net,bank,pools[j],mode=='shuffled_combined'); correction_solves+=2 if mode=='shuffled_combined' else 1
                    if has_repair: apply(net,delta)
                    repair_seconds+=time.perf_counter()-ts
                post=[loss(net,p) for p in audits];acquired.append(post[j]); interface=float((layers(net)[1](hidden(net,audits[0][0])[1])-ref).square().mean())
                history.append(dict(phase=j,before=before,pre_repair=before_repair,post=post,interface_A=interface,repair_norm=float(delta.norm()) if has_repair else 0))
                if bank is not None:bank=add_bank(net,bank,pools[j])
                assert all(np.isfinite(post)) and normerr<1e-6
        with T.no_grad():
            final=history[-1]['post'];neutral=copy.deepcopy(net);neutralized_equal=all(T.equal(neutral(p[0]),net(p[0])) for p in audits)
        tensor_bytes=lambda xs:sum(x.numel()*x.element_size() for x in xs)
        rows.append(dict(seed=seed,regime=rg,arm=mode,initial=initial,history=history,acquired=acquired,final=final,final_mean=float(np.mean(final)),forgetting=float(np.mean(np.array(final[:8])-acquired[:8])),acquisition=float(np.mean([h['before'][h['phase']]-h['post'][h['phase']] for h in history])),worst=float(max(final)),parameters=sum(p.numel() for p in net.parameters()),geometry_bytes=tensor_bytes(pre) if has_geo else 0,trace_bytes=tensor_bytes(bank) if bank else 0,seconds=time.perf_counter()-tick,repair_seconds=repair_seconds,updates=256,example_gradients=16384,repair_solves=correction_solves,anchor_candidate_inputs=(64 if has_geo else 0)+(3584 if use_bank else 0),neutralized_equal=neutralized_equal,max_norm_error=normerr))
        saved[mode]=dict(weights=net.state_dict(),bank=bank,preconditioner=(rotated if mode=='rotated_combined' else pre) if has_geo else None,phase=8,torch_rng=T.get_rng_state(),numpy_rng=r.bit_generator.state,schedules=schedules)
    T.save(dict(seed=seed,regime=rg,initial_weights=m.state_dict(),initial_adam=adam.state_dict(),data=dict(train=tr,audit=audits,pools=pools,batches=batches),arms=saved),P/'checkpoints'/f'{seed}_{rg}.pt')
    return rows
if __name__=='__main__':
    (P/'checkpoints').mkdir(exist_ok=True);start=time.perf_counter();rows=[]
    assert not (P/'factorial_results.json').exists(),'do not overwrite a consumed pilot'
    hashes={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['PREREG.md','run_factorial.py']}
    (P/'precommit.json').write_text(json.dumps(hashes,indent=2))
    for seed in range(51001,51009):
        for rg in [0,1]:rows+=run(seed,rg)
        (P/'factorial_partial.json').write_text(json.dumps(rows,allow_nan=False));print('seed',seed,flush=True)
    result=dict(status='EXECUTED_EXPLORATORY_NOT_LANGUAGE_MODEL',hashes=hashes,versions=dict(torch=T.__version__,numpy=np.__version__),rows=rows,elapsed=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,energy_joules=None,carbon_gCO2e=None,flops=None,assistant_tokens=None)
    (P/'factorial_results.json').write_text(json.dumps(result,indent=2,allow_nan=False));print('DONE',result['elapsed'],flush=True)
