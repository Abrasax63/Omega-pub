import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import copy,json,time,hashlib
from pathlib import Path
import numpy as np
import torch as T
from run_factorial import P,D,layers,hidden,aug,weight,correction,apply,loss
T.set_num_threads(1)
start=time.perf_counter();rows=[]
assert not (P/'jacobian_results.json').exists(),'do not overwrite consumed diagnostic'
hashes={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['JACOBIAN_PREREG.md','diagnose_jacobian.py']}
for path in sorted((P/'checkpoints').glob('*.pt')):
    ck=T.load(path,map_location='cpu',weights_only=False) # Own trusted experimental checkpoint.
    net=T.nn.Sequential(*sum(([T.nn.Linear(a,b),T.nn.Tanh()] if i<3 else [T.nn.Linear(a,b)] for i,(a,b) in enumerate(zip(D,D[1:]))),[]))
    net.load_state_dict(ck['arms']['geometry']['weights']);net.eval();bank=ck['arms']['compute_geometry']['bank'];cur=ck['data']['pools'][8];aud=ck['data']['audit']
    with T.no_grad():base=np.array([loss(net,p) for p in aud]);delta=correction(net,bank,cur).double();h=aug(hidden(net,cur[:16])[1]).double()
    ls=layers(net);w=weight(ls[1]).detach().double();w3=ls[2].weight.detach().double();b3=ls[2].bias.detach().double();w4=ls[3].weight.detach().double();b4=ls[3].bias.detach().double()
    def function(v):return (T.tanh(T.tanh(h@v.reshape(w.shape))@w3.T+b3)@w4.T+b4).reshape(-1)
    j=T.autograd.functional.jacobian(function,w.flatten(),vectorize=True);u,s,vh=T.linalg.svd(j,full_matrices=False);keep=s>1e-6*s[0];basis=vh[keep]
    projected=delta.flatten()-basis.T@(basis@delta.flatten());projected=projected.reshape(w.shape)
    scalar=delta*projected.norm()/delta.norm().clamp_min(1e-12);gen=T.Generator().manual_seed(ck['seed']+ck['regime']*10000);rnd=T.randn(w.shape,generator=gen,dtype=T.float64);rnd*=projected.norm()/rnd.norm()
    arms={}
    for arm,d in [('full',delta),('projected',projected),('scalar',scalar),('random',rnd)]:
        candidate=copy.deepcopy(net)
        with T.no_grad():
            apply(candidate,d.float());post=np.array([loss(candidate,p) for p in aud]);anchor=float((candidate(cur[:16])-net(cur[:16])).square().mean());held=float((candidate(aud[8][0])-net(aud[8][0])).square().mean())
        arms[arm]={'post':post.tolist(),'old_change':float(np.mean(post[:8]-base[:8])),'current_change':float(post[8]-base[8]),'delta_norm':float(d.norm()),'linear_anchor_rms':float((j@d.flatten()).square().mean().sqrt()),'anchor_function_mse':anchor,'heldout_function_mse':held}
    rows.append({'seed':ck['seed'],'regime':ck['regime'],'baseline':base.tolist(),'rank':int(keep.sum()),'arms':arms})
result={'status':'EXECUTED_POSTHOC_CAUSAL_DIAGNOSTIC','hashes':hashes,'rows':rows,'seconds':time.perf_counter()-start,'weight_training_updates':0,'model_parameters':1284,'jacobians':16,'jacobian_shape':[64,600],'independent_validation':False,'regimes':{}}
for rg in [0,1]:
    a=[r for r in rows if r['regime']==rg];means={arm:{k:float(np.mean([r['arms'][arm][k] for r in a])) for k in ['old_change','current_change','delta_norm','linear_anchor_rms','anchor_function_mse','heldout_function_mse']} for arm in ['full','projected','scalar','random']};f=means['full'];p=means['projected'];s=means['scalar']
    valid=f['old_change']<0 and f['current_change']>0
    retain=p['old_change']/f['old_change'] if f['old_change'] else None;harm=p['current_change']/f['current_change'] if f['current_change'] else None
    wins=sum(r['arms']['projected']['old_change']<r['arms']['scalar']['old_change'] for r in a)
    gate=bool(valid and retain>=.9 and harm<=.5 and wins>=7 and p['current_change']<=s['current_change'])
    result['regimes'][str(rg)]={'means':means,'baseline_eligible':valid,'retained_old_benefit':retain,'current_harm_ratio':harm,'old_wins_vs_scalar':wins,'gate':gate,'mean_rank':float(np.mean([r['rank'] for r in a]))}
(P/'jacobian_results.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
