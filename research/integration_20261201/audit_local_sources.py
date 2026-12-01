"""Recompute LOCAL04–06 comparisons from recovered raw rows, not their summaries."""
import json,sys
from pathlib import Path
import numpy as np
sources=Path(sys.argv[1]);out={}
for n in ['04','05','06']:
    p=sources/f'Omega_COUPLAGE_LOCAL_{n}'/'results.json';r=json.loads(p.read_text());rows=[]
    for x in r['rows']:
        if n=='04':
            if x['T']==8:rows.append(x)
        else:
            for snap in x['snapshots']:
                if snap['T']==8:rows.append(dict(x,**snap))
    field='T' if n=='04' else 'strength';res={}
    for val in sorted({x[field] for x in rows}):
        groups={a:sorted([x for x in rows if x[field]==val and x['arm']==a],key=lambda x:x['seed']) for a in {x['arm'] for x in rows}}
        means={a:float(np.mean([np.mean(x['final']) for x in rr])) for a,rr in groups.items()}
        res[str(val)]={'means':means}
        if n!='04':
            e,c=groups['E'],groups['C'];assert [x['seed'] for x in e]==[x['seed'] for x in c]
            res[str(val)].update(E_vs_C_reduction_percent=100*(1-means['E']/means['C']),wins=int(sum(np.mean(x['final'])<np.mean(y['final']) for x,y in zip(e,c))),n=len(e))
    out[n]=res
(Path(__file__).parent/'local_reaudit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
