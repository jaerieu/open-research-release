"""Audit aggregate medians. No hardware calls. Never substitute an error for a timing."""
import csv,json,math,statistics
from collections import Counter
from pathlib import Path
p=Path(__file__).resolve().parent
def rows(name):
    with (p/name).open() as f:return list(csv.DictReader(f))
cases=json.loads((p/'timings.json').read_text())
assert len(cases)==len(set(r['case_id'] for r in cases))==112
out={'verdict':Counter(x['verdict'] for x in cases)}
noncomp=[]; matched=[]; precision=[]; issues=[]
for x in cases:
    d,n=x['d'],x['sites']
    assert n*math.ceil(math.log2(d))==x['physical_binary_register_qubits']
    assert abs(n*math.log2(d)-x['effective_hilbert_qubits'])<.001
    k=x['zq6t_backend']
    a=x['backends'][k]
    competitors=[b for j,b in x['backends'].items() if k!=j and b['status']=='OK' and b['exec_ms']!=None]
    if a['status']!='OK':
        issues.append([x['case_id'],a['status']]);continue
    if not competitors:
        noncomp.append(x['verdict']); continue
    ex=min(b['exec_ms'] for b in competitors)
    total=min(b['total_ms'] for b in competitors if b['total_ms']!=None)
    matched.append(dict(id=x['case_id'],verdict=x['verdict'],exec_ratio=ex/a['exec_ms'],total_ratio=total/a['total_ms']))
    if x['speedup_vs_best_external'] is None:precision.append(x['case_id'])
out.update(matched=len(matched),faster_exec=sum(x['exec_ratio']>1 for x in matched),
           faster_total=sum(x['total_ratio']>1 for x in matched),
           faster_total_from_speed_wins=sum(x['total_ratio']>1 and x['verdict']=='WIN' and x['id'] not in precision for x in matched),
           reported_wins_with_speed=sum(x['verdict']=='WIN' and bool(x['speedup_vs_best_external']) for x in cases),
           no_comparator=Counter(noncomp),precision_cases=precision,failed=issues,
           clifford_50000=next(x for x in matched if '50000q' in x['id']))
q=rows('qpu.csv')
assert len(q)==len({x['id'] for x in q})==15
obs=[[float(x['arm_'+a+'_obs_fid']) for x in q] for a in 'abc']
pred=[[float(x['twin_'+a+'_fid']) for x in q] for a in 'abc']
a,b,c=obs
out['qpu']={'means':list(map(statistics.mean,obs)),'B>A':sum(y>x for x,y in zip(a,b)),
    'C>A':sum(y>x for x,y in zip(a,c)),'C>B':sum(y>x for x,y in zip(b,c)),
    'r':statistics.correlation(sum(obs,[]),sum(pred,[])),
    'rmse':math.sqrt(statistics.mean((x-y)**2 for x,y in zip(sum(obs,[]),sum(pred,[]))))}
tb=rows('testbed.csv')
out['testbed']={'rows':len(tb),'backends':len(set(t['backend_id'] for t in tb)),'status':Counter(t['status'] for t in tb)}
assert out['reported_wins_with_speed']==31 and len(issues)==3
print(json.dumps(out,indent=2))
