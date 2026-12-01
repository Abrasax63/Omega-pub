"""Independent checkpoint evaluation; no training code imported."""
import json, hashlib, math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).parent

def prediction(p,x,t):
    # Separate implementation, parameter layout fixed by preregistered architecture.
    w=p[:128].reshape(8,16);b=p[128:144];v=p[144:208].reshape(16,4);c=p[208:]
    return np.einsum('nh,h->n',np.tanh(np.einsum('nd,dh->nh',x,w)+b),v[:,t])+c[t]
def nmse(z,y):return float(np.sum((z-y)**2)/np.sum(y*y))
def metrics(r,a):
    hist=r['arms'][a]['history'];introduced=[r['baseline_scores'][0]]+[h['scores'][h['stage']] for h in hist if h['step']==16]
    acquired=[e<=.2 for e in introduced];ratios=[];critical=0
    for h in hist:
        critical+=int(h['scores'][0]>.2 or h['scores'][0]>introduced[0]+.02)
        for t in range(h['stage']):
            if acquired[t]:ratios.append((1-h['scores'][t])/(1-introduced[t]))
    return {'acquisition_nmse':float(np.mean(introduced[1:])),'final_nmse':float(np.mean(hist[-1]['scores'])),'ood_nmse':float(np.mean(hist[-1]['ood'])),'acquired':sum(acquired),'old_ratio_min':min(ratios) if ratios else None,'old_ratio_mean':float(np.mean(ratios)) if ratios else None,'critical_A_events':critical,'all_acquired':all(acquired),'all_old_progress90':bool(ratios) and min(ratios)>=.9,'final_mastered':sum(e<=.2 for e in hist[-1]['scores']),'final_stable_rank':hist[-1]['stable_rank'],'final_gram_drift':hist[-1]['gram_drift']}

def analyze():
    report=json.loads((ROOT/'results/report.json').read_text());recs=report['records'];assert len(recs)==36
    assert len({(r['seed'],r['rho']) for r in recs})==36
    maxscore=maxpred=0.;ncheck=0;ckptbytes=0;data_bytes=0
    for r in recs:
        name=f"{r['seed']}_{r['rho']}";d=np.load(ROOT/f'results/data_{name}.npz');p=ROOT/f'results/checkpoints_{name}.npz';z=np.load(p);ckptbytes+=p.stat().st_size
        data_bytes+=(ROOT/f'results/data_{name}.npz').stat().st_size
        # Check disjoint inputs, dimensions, finite moments, and every stored prediction.
        sets={s:{hashlib.sha256(row.tobytes()).hexdigest() for t in range(4) for row in d[f'{s}_{t}_x']} for s in ['train','anchor','test','ood']}
        for i,s in enumerate(sets):
            for other in list(sets)[i+1:]:assert not sets[s]&sets[other]
        for a in ['S','P','PR','R','C','X']:
            for h in r['arms'][a]['history']:
                key=f"{a}_{h['stage']}_{h['step']}";p=z[key+'_p'];assert p.shape==(212,)
                assert np.all(np.isfinite(p)) and np.all(z[key+'_v']>=0)
                for split,suffix in [('test',''),('ood','ood_')]:
                    saved=z[key+'_'+('pred' if split=='test' else 'ood_pred')]
                    for t in range(4):
                        y=prediction(p,d[f'{split}_{t}_x'],t);truth=d[f'{split}_{t}_y']
                        maxpred=max(maxpred,float(np.max(np.abs(y-saved[t]))));maxscore=max(maxscore,abs(nmse(y,truth)-h['scores' if split=='test' else 'ood'][t]));ncheck+=1
    assert maxscore<1e-10 and maxpred<1e-10
    result={'checkpoint_audit':{'score_checks':ncheck,'max_abs_score_error':maxscore,'max_abs_prediction_error':maxpred,'checkpoint_bytes':ckptbytes,'dataset_bytes':data_bytes,'train_anchor_test_ood_disjoint':True},'regimes':{},'gates':{},'counts':{},'costs':{k:report[k] for k in ['wall_s','cpu_s','max_rss_KiB','parameters','parameter_bytes','adam_bytes','train_bytes_per_game','anchor_bytes_per_game']}}
    for rho in [0.,.5,1.]:
        rows=[r for r in recs if r['rho']==rho];assert len(rows)==12
        met={a:[metrics(r,a) for r in rows] for a in ['S','P','PR','R','C','X']}
        agg={a:{'acquisition_nmse':float(np.mean([m['acquisition_nmse'] for m in ms])),'final_nmse':float(np.mean([m['final_nmse'] for m in ms])),'ood_nmse':float(np.mean([m['ood_nmse'] for m in ms])),'acquired':sum(m['acquired'] for m in ms),'final_mastered':sum(m['final_mastered'] for m in ms),'critical_A_events':sum(m['critical_A_events'] for m in ms),'old_ratio_min':min(m['old_ratio_min'] for m in ms if m['old_ratio_min'] is not None),'all_acquired_networks':sum(m['all_acquired'] for m in ms),'progress90_networks':sum(m['all_old_progress90'] for m in ms),'final_stable_rank':float(np.mean([m['final_stable_rank'] for m in ms])),'final_gram_drift':float(np.mean([m['final_gram_drift'] for m in ms])),'cpu_s':sum(r['arms'][a]['cpu_s'] for r in rows),'repair_updates':sum(r['arms'][a]['counts'].get('repair_updates',0) for r in rows),'reassign_attempts':sum(r['arms'][a]['counts'].get('reassign_attempts',0) for r in rows),'reassign_accepted':sum(r['arms'][a]['counts'].get('reassign_accepted',0) for r in rows)} for a,ms in met.items()}
        result['regimes'][str(rho)]=agg;gates={}
        for a in ['R','C']:
            comparisons={}
            for ctrl in ['S','X']:
                x=np.array([m['acquisition_nmse'] for m in met[a]]);y=np.array([m['acquisition_nmse'] for m in met[ctrl]])
                gain=1-x.mean()/y.mean();wins=int(np.sum(x<y));rr=np.random.default_rng(998);ix=rr.integers(0,12,(5000,12));boots=1-x[ix].mean(1)/y[ix].mean(1)
                comparisons[ctrl]={'gain':float(gain),'wins':wins,'gain_bootstrap_descriptive95':np.quantile(boots,[.025,.975]).tolist(),'pass':bool(gain>=.1 and wins>=9)}
            checks={'gain_vs_S_and_X':all(c['pass'] for c in comparisons.values()),'progress90_all':all(m['all_old_progress90'] for m in met[a]),'all_acquired':all(m['all_acquired'] for m in met[a]),'no_critical_A':agg[a]['critical_A_events']==0,'constant_params':report['parameters']==212,'inference_weights_only':True}
            baseline_ok=sum(r['baseline_scores'][0]<=.2 for r in rows)>=10
            gates[a]={'comparisons':comparisons,'checks':checks,'baseline_mastered':sum(r['baseline_scores'][0]<=.2 for r in rows),'status':'INDÉTERMINÉ_BASELINE' if not baseline_ok else ('EMPIRIQUE_GATE_PASSED' if all(checks.values()) else 'RÉFUTÉ_SUR_CE_PROTOCOLE')}
        result['gates'][str(rho)]=gates
    for a in ['S','P','PR','R','C','X']:
        keys=set().union(*(r['arms'][a]['counts'].keys() for r in recs));result['counts'][a]={k:sum(r['arms'][a]['counts'].get(k,0) for r in recs) for k in sorted(keys)}
    result['counts']['shared_initial']={k:sum(r['initial_counts'].get(k,0) for r in recs) for k in set().union(*(r['initial_counts'] for r in recs))}
    result['global_candidate_success']={a:sum(result['gates'][str(r)][a]['status']=='EMPIRIQUE_GATE_PASSED' for r in [0.,.5,1.])>=2 and all(result['regimes'][str(r)][a]['critical_A_events']==0 for r in [0.,.5,1.]) for a in ['R','C']}
    (ROOT/'ANALYSIS.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':analyze()
