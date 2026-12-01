"""Independent end-state recomputation from the saved model weights and audits."""
import json,copy
import torch as T
from run_factorial import P,D
T.set_num_threads(1)
raw=json.loads((P/'factorial_results.json').read_text());index={(r['seed'],r['regime'],r['arm']):r for r in raw['rows']};maximum=0.;models=0
for path in sorted((P/'checkpoints').glob('*.pt')):
    c=T.load(path,map_location='cpu',weights_only=False) # Checkpoints created by this experiment.
    net=T.nn.Sequential(*sum(([T.nn.Linear(a,b),T.nn.Tanh()] if i<3 else [T.nn.Linear(a,b)] for i,(a,b) in enumerate(zip(D,D[1:]))),[]))
    for arm,a in c['arms'].items():
        net.load_state_dict(a['weights']);net.eval();r=index[c['seed'],c['regime'],arm]
        with T.no_grad():
            losses=[float(T.nn.functional.mse_loss(net(x),y)) for x,y in c['data']['audit']]
        maximum=max(maximum,max(abs(x-y) for x,y in zip(losses,r['final'])));models+=1
assert models==112 and maximum<1e-8
out={'models_reloaded':models,'task_losses_recomputed':models*9,'maximum_mse_discrepancy':maximum,'status':'SAVED_WEIGHT_RECOMPUTATION_PASSED','independent_replication':False}
(P/'saved_weight_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
