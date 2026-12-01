"""Independent reduction of raw phase errors and saved final weights."""
import json, hashlib, csv
from pathlib import Path
import numpy as np
import torch
P=Path(__file__).parent
raw=json.loads((P/'factorial_results.json').read_text());rows=raw['rows'];assert len(rows)==112
assert len({(r['seed'],r['regime'],r['arm']) for r in rows})==112
assert {r['parameters'] for r in rows}=={1284}
assert all(r['neutralized_equal'] for r in rows)
result={'regimes':{},'checkpoint_equal_compute_control':True,'elapsed_seconds':raw['elapsed'],'peak_rss_kib':raw['peak_rss_kib']}
rng=np.random.default_rng(2026120103);boot=rng.integers(8,size=(10000,8))
ledger=[]
for rg in (0,1):
    groups={a:sorted([r for r in rows if r['regime']==rg and r['arm']==a],key=lambda x:x['seed']) for a in {r['arm'] for r in rows}}
    values={a:np.array([np.mean(r['history'][-1]['post']) for r in rr]) for a,rr in groups.items()}
    acquisitions={a:np.array([np.mean([h['before'][h['phase']]-h['post'][h['phase']] for h in r['history']]) for r in rr]) for a,rr in groups.items()}
    means={a:{'final_mean_mse':float(v.mean()),'acquisition':float(acquisitions[a].mean()),'forgetting':float(np.mean([r['forgetting'] for r in groups[a]])),'loop_seconds':float(np.mean([r['seconds'] for r in groups[a]])),'geometry_bytes':groups[a][0]['geometry_bytes'],'trace_bytes':groups[a][0]['trace_bytes']} for a,v in values.items()}
    contrasts={}
    for arm in ['sgd','geometry','repair','rotated_combined','shuffled_combined']:
        delta=values['combined']-values[arm]
        contrasts[arm]={'reduction_percent':float(100*(1-values['combined'].mean()/values[arm].mean())),'wins':int((delta<0).sum()),'paired_delta_ci95_descriptive':np.quantile(delta[boot].mean(1),[.025,.975]).tolist()}
    interaction=values['geometry']+values['repair']-values['combined']-values['sgd']
    acquisition_ratio=float(acquisitions['combined'].mean()/acquisitions['sgd'].mean())
    gate=all(contrasts[a]['reduction_percent']>=5 and contrasts[a]['wins']>=7 for a in ['geometry','repair']) and acquisition_ratio>=.9
    effect={}
    for arm in ['repair','combined','shuffled_combined']:
        rr=groups[arm];old=[];new=[];events=[]
        for r in rr:
            for h in r['history']:
                j=h['phase'];old.append(np.mean(np.array(h['post'][:j])-h['pre_repair'][:j]));new.append(h['post'][j]-h['pre_repair'][j]);events.append(h['post'][j]>h['pre_repair'][j])
        effect[arm]={'mean_old_mse_change_from_repair':float(np.mean(old)),'mean_current_mse_change_from_repair':float(np.mean(new)),'current_worsens_events':int(sum(events)),'events':len(events)}
    result['regimes'][str(rg)]={'means':means,'combined_vs':contrasts,'acquisition_ratio':acquisition_ratio,'interaction_mean':float(interaction.mean()),'interaction_ci95_descriptive':np.quantile(interaction[boot].mean(1),[.025,.975]).tolist(),'primary_gate':bool(gate),'causal_repair_effect':effect}
    for rr in groups.values():
        for r in rr:
            for h in r['history']:
                ledger.append({'seed':r['seed'],'regime':rg,'arm':r['arm'],'phase':h['phase'],'past_mean_mse':float(np.mean(h['post'][:h['phase']])),'current_mse':h['post'][h['phase']],'initial_task_mse':h['post'][0],'interface_A_mse':h['interface_A'],'trainable_parameters':1284,'geometry_bytes':r['geometry_bytes'],'trace_bytes':r['trace_bytes'],'updates_cumulative':32*h['phase'],'example_gradients_cumulative':2048*h['phase']})
for p in sorted((P/'checkpoints').glob('*.pt')):
    ck=torch.load(p,map_location='cpu',weights_only=False) # Trusted checkpoint authored by this experiment.
    g=ck['arms']['geometry']['weights'];c=ck['arms']['compute_geometry']['weights']
    assert all(torch.equal(g[k],c[k]) for k in g)
result['status']='EMPIRIQUE_LOCAL_GATE_PASSED' if all(x['primary_gate'] for x in result['regimes'].values()) else 'REFUTE_ON_REGISTERED_PROTOCOL_NO_PROMOTION'
result['costs']={'initializations':16,'paired_trajectories':112,'transitions':896,'adaptation_updates':sum(r['updates'] for r in rows),'example_gradients':sum(r['example_gradients'] for r in rows),'shared_pretraining_updates':4800,'shared_pretraining_example_gradients':307200,'repair_solves':sum(r['repair_solves'] for r in rows),'anchor_candidate_input_presentations':sum(r['anchor_candidate_inputs'] for r in rows),'persistent_inference_parameter_bytes':1284*4,'flops':None,'energy':None,'carbon':None,'assistant_tokens':None,'inference_tokens':0,'timing_limit':'Loop timings include audits; no isolated performance benchmark.'}
(P/'factorial_summary.json').write_text(json.dumps(result,indent=2,allow_nan=False))
with (P/'competence_longitudinal.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(ledger[0]),lineterminator="\n");w.writeheader();w.writerows(ledger)
print(json.dumps(result,indent=2))
