"""Recompute each endpoint and a paired two-sided sign permutation test on the error difference."""
from pathlib import Path
from itertools import product
from statistics import mean,stdev
import json
g=json.loads(Path(__file__).with_name('metrics.json').read_text())
out={}
for task,d in g.items():
    assert all(set(x)=={'42','137','2026'} for x in d.values())
    tab={k:{'mean':mean(v.values()),'sd':stdev(v.values())} for k,v in d.items()}
    if 'semigroup_cell' in d:
        for k,z in d.items():
            if k=='semigroup_cell':continue
            dif=[d['semigroup_cell'][s]-z[s] for s in sorted(z)]
            perm=[abs(sum(x*y for x,y in zip(dif,m))) for m in product((-1,1),repeat=3)]
            tab[k]['paired_abs_signflip_p']=sum(x>=abs(sum(dif))-1e-15 for x in perm)/len(perm)
    out[task]=tab
print(json.dumps(out,indent=2))
