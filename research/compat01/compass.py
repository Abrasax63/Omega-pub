"""Readout audit on archived activations; no new model inference."""
import json,time,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).parent;WORK=ROOT.parents[1]

def fit(x,y):
    mean=x.mean(0);z=x-mean;k=z@z.T;lam=.01*np.trace(k)/len(x)
    return mean,z.T@np.linalg.solve(k+max(lam,1e-12)*np.eye(len(x)),y)
def main():
    start=time.perf_counter();src=WORK/'extracted/github-actions-artifact-15515925918';raw=np.load(src/'hidden_traces.npz');rep=json.loads((src/'report.json').read_text());proto=json.loads((src/'protocol.json').read_text())
    layers=[12,15,18,21,24];arms=list(rep['all']);y=np.array([r['answer'] for rows in proto['blocks'] for r in rows]);group=np.array([r['group'] for rows in proto['blocks'] for r in rows]);style=np.array([r['style'] for rows in proto['blocks'] for r in rows]);records=[];symerr=0.;rng=np.random.default_rng(42)
    for heldout in range(4):
        train=group!=heldout;test=~train;x12=np.concatenate([raw[f'b{b}_clean_l12'] for b in range(16)]).astype(float);fixed=fit(x12[train],2*y[train]-1)
        for layer in layers:
            clean=np.concatenate([raw[f'b{b}_clean_l{layer}'] for b in range(16)]).astype(float);local=fit(clean[train],2*y[train]-1);shuffle=(2*y[train]-1).copy();rng.shuffle(shuffle);sham=fit(clean[train],shuffle)
            for arm in arms:
                x=np.concatenate([raw[f'b{b}_{arm}_l{layer}'] for b in range(16)]).astype(float);logits=np.concatenate([np.array(r['arms'][arm]['digit_logits']) for r in rep['records']]);forced=logits.argmax(1)
                for method,(mean,w) in [('local',local),('frozen12',fixed),('shuffled',sham)]:
                    scores=(x[test]-mean)@w;pred=(scores>0).astype(int);truth=y[test];behavior=forced[test]
                    perm=rng.permutation(len(w));sign=rng.choice([-1,1],len(w));equivariant=((x[test]-mean)[:,perm]*sign)@(w[perm]*sign);symerr=max(symerr,float(np.max(np.abs(equivariant-scores))))
                    for j,i in enumerate(np.flatnonzero(test)):
                        records.append({'group':heldout,'index':int(i),'style':int(style[i]),'layer':layer,'arm':arm,'method':method,'truth':int(truth[j]),'prediction':int(pred[j]),'forced':int(behavior[j]),'score':float(scores[j])})
    assert symerr<1e-10
    summary={};checks=[]
    for layer in layers:
        summary[str(layer)]={}
        for method in ['local','frozen12','shuffled']:
            summary[str(layer)][method]={}
            for arm in arms:
                rs=[r for r in records if r['layer']==layer and r['method']==method and r['arm']==arm];correct=sum(r['prediction']==r['truth'] for r in rs);agree=sum(r['prediction']==r['forced'] for r in rs);risk=sum(r['forced']!=r['truth'] for r in rs);flag=sum(r['prediction']!=r['truth'] for r in rs);tp=sum(r['forced']!=r['truth'] and r['prediction']!=r['truth'] for r in rs)
                st={str(s):sum(r['prediction']==r['truth'] for r in rs if r['style']==s)/32 for s in [0,1]}
                summary[str(layer)][method][arm]={'correct':correct,'n':len(rs),'behavior_agreement':agree,'risk_recall':tp/risk if risk else None,'risk_precision':tp/flag if flag else None,'style_accuracy':st}
        loc=summary[str(layer)]['local']['clean'];fixed=summary[str(layer)]['frozen12']['clean'];checks.append(all(a>=.9 for a in loc['style_accuracy'].values()) and fixed['correct']>=loc['correct']-.05*64)
    out={'scope':'Retrospective leave-one-object-group-out probe; no Qwen weights changed; no new forwards','protocol_sha256':hashlib.sha256((ROOT/'COMPASS_PROTOCOL.md').read_bytes()).hexdigest(),'fit_count':44,'train_rows_per_fit':48,'dimension':896,'probe_weight_mean_bytes_float64':2*896*8,'largest_dual_gram_bytes_float64':48*48*8,'summary':summary,'gate_passed':all(checks),'layer_checks':checks,'symmetry_max_abs_error':symerr,'wall_s':time.perf_counter()-start,'records':records}
    (ROOT/'COMPASS_RESULTS.json').write_text(json.dumps(out,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in out.items() if k!='records'},indent=2))
if __name__=='__main__':main()
