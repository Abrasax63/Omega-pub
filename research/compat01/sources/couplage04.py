import numpy as np, json, time, hashlib
from pathlib import Path
from base_couplage01 import pack,grad,fwd
ROOT=Path(__file__).parent
ARMS=[a+'-'+o for a in ('O','F') for o in ('M','N','G','A')]
SEEDS=range(2001,2025)
def init(a,rng):
 if a=='O': return pack(rng.normal(0,.18,(9,16)),np.zeros(16),rng.normal(0,.15,16),0.)
 return np.r_[rng.normal(0,.18,(5,17)).ravel(),np.zeros(17),rng.normal(0,.15,(17,4)).ravel(),np.zeros(4)]
def fp(p,x,t):
 w=p[:85].reshape(5,17); b=p[85:102]; v=p[102:170].reshape(17,4); c=p[170:]
 h=np.tanh(x[:,:5]@w+b); return h@v[:,t]+c[t],h,v

def pred(a,p,x,t): return fwd(p,x)[0] if a=='O' else fp(p,x,t)[0]
def gradient(a,p,x,y,t):
 if a=='O':return grad(p,x,y)[0]
 z,h,v=fp(p,x,t); d=2*(z-y)/len(y); dh=d[:,None]*v[:,t]*(1-h*h); dv=np.zeros((17,4)); dc=np.zeros(4); dv[:,t]=h.T@d; dc[t]=d.sum()
 return np.r_[(x[:,:5].T@dh).ravel(),dh.sum(0),dv.ravel(),dc]
def scores(a,p,test): return [float(np.mean((pred(a,p,x,t)-y)**2)/np.mean(y*y)) for t,(x,y) in enumerate(test)]
def verify_grad():
 rng=np.random.default_rng(42); x=np.c_[rng.normal(size=(8,5)),np.eye(4)[np.full(8,2)]]; y=rng.normal(size=8); checks={}
 for a in ('O','F'):
  p=init(a,rng); g=gradient(a,p,x,y,2); numeric=[]
  for i in range(len(p)):
   d=np.zeros_like(p); d[i]=1e-6
   numeric.append((np.mean((pred(a,p+d,x,2)-y)**2)-np.mean((pred(a,p-d,x,2)-y)**2))/2e-6)
  checks[a]=float(np.max(np.abs(g-numeric))); assert checks[a]<1e-7
 return checks

def train_arm(a,o,p0,train,test,sched,marks):
 p=p0.copy(); m=np.zeros_like(p); v=np.zeros_like(p); den=np.array([max(np.mean(y*y),1e-12) for x,y in train]); vals={}; start=time.process_time(); examples=0; calls=0
 for k,batches in enumerate(sched,1):
  gs=[]
  for t,i in batches:
   x,y=train[t]; g=gradient(a,p,x[i],y[i],t); gs.append(g if o=='M' else g/den[t]); examples+=len(i); calls+=1
  gs=np.array(gs)
  if o=='G':
   norms=np.linalg.norm(gs,axis=1); gs=gs*(np.mean(norms)/np.maximum(norms,1e-12))[:,None]
  g=gs.mean(0)
  if o=='A':
   m=.9*m+.1*g; v=.999*v+.001*g*g; p-=.01*(m/(1-.9**k))/(np.sqrt(v/(1-.999**k))+1e-8)
  else:p-=.035*g
  if k in marks: vals[str(k)]=scores(a,p,test)
  assert np.all(np.isfinite(p))
 return {'scores':vals,'cpu_s':time.process_time()-start,'gradient_examples':examples,'gradient_calls':calls,'parameter_count':len(p),'optimizer_state_bytes':2*p.nbytes if o=='A' else 0}

def run(seed):
 rng=np.random.default_rng(seed); basis=rng.normal(size=(5,3)); coeff=rng.normal(size=(4,3))
 def sample(t,n):
  z=rng.normal(size=(n,5)); y=np.tanh(z@basis/np.sqrt(5))@coeff[t]; return np.c_[z,np.eye(4)[np.full(n,t)]],y
 train=[sample(t,256) for t in range(4)]; test=[sample(t,256) for t in range(4)]
 w=np.zeros((5,17)); w[:,:3]=basis/np.sqrt(5); v=np.zeros((17,4)); v[:3]=coeff.T; oracle=np.r_[w.ravel(),np.zeros(17),v.ravel(),np.zeros(4)]; witness=max(scores('F',oracle,test)); assert witness<1e-12
 ri=np.random.default_rng(seed+30000); initial={a:init(a,ri) for a in ('O','F')}
 rs=np.random.default_rng(seed+40000)
 joint=[[(t,rs.choice(256,16,replace=False)) for t in range(4)] for _ in range(512)]
 seq=[[(t,rs.choice(256,16,replace=False)) for t in range(s+1)] for s,n in enumerate([120,32,32,32]) for _ in range(n)]
 out={}
 for arm in ARMS:
  a,o=arm.split('-'); out[arm]={'joint':train_arm(a,o,initial[a],train,test,joint,(102,216,512)), 'seq':train_arm(a,o,initial[a],train,test,seq,(120,152,184,216))}
 return {'seed':seed,'oracle_nmse_max':witness,'arms':out}

def seq_stats(s):
 vals=[s[str(k)][:i+1] for i,k in enumerate((120,152,184,216))]; final=vals[-1]; old=[vals[i][i]<=.2 for i in range(3)]; return {'mean':float(np.mean(final)), 'old_max':max(final[:3]), 'new_mean':float(np.mean([vals[i][i] for i in range(1,4)])), 'mastered':sum(v<=.2 for v in final),'all_four':int(max(final)<=.2),'acq':sum(vals[i][i]<=.2 for i in range(4)), 'old_acq':sum(old),'old_kept':sum(v and final[i]<=.2 for i,v in enumerate(old)), 'regressions':sum(a-b>.02 for i in range(1,4) for a,b in zip(vals[i],vals[i-1]))}

def aggregate(runs):
 agg={}
 for arm in ARMS:
  j={}
  for k in ('102','216','512'):
   vs=[r['arms'][arm]['joint']['scores'][k] for r in runs]; j[k]={'mean':float(np.mean(vs)),'mastered':sum(v<=.2 for a in vs for v in a),'all_four':sum(max(a)<=.2 for a in vs)}
  ss=[seq_stats(r['arms'][arm]['seq']['scores']) for r in runs]; seq={k:float(np.mean([a[k] for a in ss])) if k in ('mean','old_max','new_mean') else sum(a[k] for a in ss) for k in ss[0]}; seq['retention']=seq['old_kept']/seq['old_acq'] if seq['old_acq'] else None
  agg[arm]={'joint':j,'seq':seq, 'cpu_s':{m:sum(r['arms'][arm][m]['cpu_s'] for r in runs) for m in ('joint','seq')},'optimizer_state_bytes':runs[0]['arms'][arm]['seq']['optimizer_state_bytes']}
 f,o=agg['F-A'],agg['O-A']; fj,oj=f['joint']['102'],o['joint']['102']; fs,os=f['seq'],o['seq']; jw=sum(np.mean(r['arms']['F-A']['joint']['scores']['102'])<np.mean(r['arms']['O-A']['joint']['scores']['102']) for r in runs); sw=sum(np.mean(r['arms']['F-A']['seq']['scores']['216'])<np.mean(r['arms']['O-A']['seq']['scores']['216']) for r in runs)
 jgate={'gain':1-fj['mean']/oj['mean']>=.2,'wins':jw>=18,'all_four':fj['all_four']>=12,'all_four_delta':fj['all_four']-oj['all_four']>=6}; sgate={'gain':1-fs['mean']/os['mean']>=.15,'wins':sw>=18,'mastered_delta':fs['mastered']-os['mastered']>=12,'regressions':fs['regressions']<=os['regressions'],'retention':fs['retention'] is not None and fs['retention']>=.8,'old_acq':fs['old_acq']>=24}
 return {'aggregation':agg,'joint_gate':jgate,'joint_pass':all(jgate.values()),'seq_gate':sgate,'seq_pass':all(sgate.values()),'joint_gain':1-fj['mean']/oj['mean'],'seq_gain':1-fs['mean']/os['mean'],'joint_wins':jw,'seq_wins':sw}
if __name__=='__main__':
 checks=verify_grad(); runs=[run(s) for s in SEEDS]; result={'protocol_sha256':hashlib.sha256((ROOT/'PROTOCOLE.md').read_bytes()).hexdigest(),'seeds':list(SEEDS),'gradient_checks':checks,'oracle_max':max(r['oracle_nmse_max'] for r in runs),'params':{'O':177,'F':174},'joint_examples_at_marks':{'102':6528,'216':13824,'512':32768},'seq_examples':6528,**aggregate(runs),'runs':runs}; (ROOT/'report.json').write_text(json.dumps(result,indent=2,default=lambda x:x.item())); print(json.dumps({k:v for k,v in result.items() if k!='runs'},indent=2,default=lambda x:x.item()))
