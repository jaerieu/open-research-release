"""Numerical check of listed zeta a-points. Does not count roots in an entire window."""
from collections import Counter
from pathlib import Path
import csv,json
import mpmath as m
root=Path(__file__).parent
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
m.mp.dps=45
rows=read(next(root.glob('ZQ*.csv')))
err=[]; dark=[]; errors=[]
for r in rows:
    d,k=map(int,(r['d'],r['k']))
    assert 0<k<d
    w=m.zeta(m.mpc(r['sigma_real'],r['t_imag']))
    err.append(float(abs(w-m.expjpi(m.mpf(2*k)/d))))
    p=sum(w**j for j in range(d))
    dark.append(float(abs(p)**2/(d*sum(abs(w)**(2*j) for j in range(d)))))
assert len(rows)==len({(r['d'],r['k'],r['sigma_real'],r['t_imag']) for r in rows})==515
assert max(err)<1e-10 and max(dark)<1e-18
walk=read(root/'ratchet.csv')
for r in walk:
    for k,j in [('control_A_pbit_disp','control_A_J_per_step'),('control_B_eq_guard_disp','control_B_J_per_step'),('exp_C_h19_disp','exp_C_J_obs')]:
        if abs(int(r[k])/int(r['steps'])-float(r[j]))>5.01e-5:errors.append([r['run_id'],j])
for k in ['steps','control_A_pbit_disp','control_B_eq_guard_disp','exp_C_h19_disp']:
    if sum(int(r[k]) for r in walk[:3])!=int(walk[3][k]):errors.append(['sum',k])
coords={(r['sigma_real'],r['t_imag']) for r in rows}
assert len(coords)==513
offsets=[k for k in range(-50,50) if k%19==0]
assert len(offsets)==5
# Continue one branch of zeta(s)=exp(-2 pi i/d), with a local complex solve.
branch={}
for d in (32,37,41,48,49,53):
    target=m.expjpi(-m.mpf(2)/d)
    z=m.findroot(lambda z:m.zeta(z)-target,m.mpc(1,23.7))
    assert abs(m.zeta(z)-target)<m.mpf('1e-30')
    branch[d]=[float(z.real),float(z.imag)]
print(json.dumps(dict(distinct_coordinates=len(coords),decimal_offsets=offsets,local_branch=branch,rows=len(rows),groups=Counter(r['group'] for r in rows),
    max_abs_residual=max(err),max_dark_probability=max(dark),
    upper_strip_d=[int(r['d']) for r in rows if float(r['t_imag'])>23.7],
    ratchet_rounding_or_sum_mismatches=errors),indent=2))
