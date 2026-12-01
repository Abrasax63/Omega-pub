import numpy as np, json, time, pathlib, hashlib
P=pathlib.Path(__file__).parent
ARMS={'R':(False,False),'G':(True,False),'P':(False,True),'GP':(True,True)}
def pack(w,b,v,c): return np.r_[w.ravel(),b,v,c]
def unpack(p): return p[:144].reshape(9,16),p[144:160],p[160:176],p[176]
def fwd(p,x):
 w,b,v,c=unpack(p); h=np.tanh(x@w+b); return h@v+c,h
def grad(p,x,y):
 pred,h=fwd(p,x); w,b,v,c=unpack(p); d=2*(pred-y)/len(y); dh=d[:,None]*v*(1-h*h); return pack(x.T@dh,dh.sum(0),h.T@d,d.sum()),h
def nmse(p,x,y): return float(np.mean((fwd(p,x)[0]-y)**2)/np.mean(y*y))
def step(p,new,old,geo,proj):
 x,y=new; gn,h=grad(p,x,y)
 oldg=[grad(p,a,b)[0] for a,b in old]; go=np.mean(oldg,axis=0) if oldg else np.zeros_like(gn)
 # Equal raw gradients and examples for all arms; precondition uses current activations only.
 d0=gn+go
 if geo:
  scale=pack(np.repeat((.15+np.mean(x*x,axis=0))[:,None]**-.5,16,axis=1),np.ones(16),(.15+np.mean(h*h,axis=0))**-.5,1.)
  dn=gn*scale; do=go*scale
 else: dn=gn.copy(); do=go.copy()
 if proj and oldg:
  dot=dn@go
  if dot<0: dn-=dot/(go@go+1e-14)*go
 d=dn+do
 # Equal per-step norm to the unmodified replay direction.
 d*=np.linalg.norm(d0)/(np.linalg.norm(d)+1e-14)
 return p-.035*d

def run(seed):
 rng=np.random.default_rng(seed); basis=rng.normal(size=(5,3)); coeff=rng.normal(size=(4,3));
 def sample(t,n):
  z=rng.normal(size=(n,5)); context=np.eye(4)[np.full(n,t)]; y=np.tanh(z@basis/np.sqrt(5))@coeff[t]; return np.c_[z,context],y
 train=[sample(t,256) for t in range(4)]; test=[sample(t,256) for t in range(4)]; p0=pack(rng.normal(0,.18,(9,16)),np.zeros(16),rng.normal(0,.15,16),0.)
 def batch(t):
  a,b=train[t]; i=rng.choice(len(b),16,replace=False); return a[i],b[i]
 initial=[batch(0) for _ in range(120)]; sched=[[(batch(t),[batch(j) for j in range(t)]) for _ in range(32)] for t in range(1,4)]
 for b in initial: p0=step(p0,b,[],False,False)
 result={}
 for arm,(geo,proj) in ARMS.items():
  tic=time.process_time(); p=p0.copy(); scores=[[nmse(p,*test[0])]]; regress=0
  for t,st in enumerate(sched,1):
   for new,old in st: p=step(p,new,old,geo,proj)
   s=[nmse(p,*test[j]) for j in range(t+1)]; regress+=sum(a-b>.02 for a,b in zip(s,scores[-1])); scores.append(s)
  result[arm]={'stages':scores,'final_mean':float(np.mean(scores[-1])),'final_old_max':max(scores[-1][:-1]),'regressions':regress,'cpu_s':time.process_time()-tic}
 return result
if __name__=='__main__':
 seeds=list(range(1701,1713)); runs=[run(s) for s in seeds]; agg={a:{'final_mean':float(np.mean([r[a]['final_mean'] for r in runs])),'final_old_max':float(np.mean([r[a]['final_old_max'] for r in runs])),'regressions':sum(r[a]['regressions'] for r in runs),'cpu_s':sum(r[a]['cpu_s'] for r in runs)} for a in ARMS}; best=min(('R','G','P'),key=lambda a:agg[a]['final_mean']); gain=1-agg['GP']['final_mean']/agg[best]['final_mean']; wins=sum(r['GP']['final_mean']<r[best]['final_mean'] for r in runs); old_delta=agg['GP']['final_old_max']-agg['R']['final_old_max']; report={'seeds':seeds,'params':177,'updates_per_arm_seed':216,'common_initial_updates_per_seed':120,'examples_per_arm_seed':6528,'gradient_calls_per_arm_seed':408,'aggregation':agg,'best_other':best,'relative_gain':gain,'wins':wins,'old_delta':old_delta,'gate':bool(gain>=.05 and wins>=9 and old_delta<=.02),'runs':runs,'protocol_sha256':hashlib.sha256((P/'PROTOCOLE.md').read_bytes()).hexdigest()}; (P/'report.json').write_text(json.dumps(report,indent=2)); print(json.dumps({k:v for k,v in report.items() if k!='runs'},indent=2))
