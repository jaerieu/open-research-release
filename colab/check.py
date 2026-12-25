"""Offline CPU audit of two qudit studies. No JAX, device CLI or notebook execution."""
import json, math, statistics
from pathlib import Path
from itertools import combinations
import numpy as np
from small import experiment


def algebra(n, archive):
    # Build diagonal generators via orthogonal contrasts of successive rows.
    eye = np.eye(n)
    generators = []
    for i, j in combinations(range(n), 2):
        E = np.outer(eye[i],eye[j])
        generators.extend((E+E.T,1j*(E.T-E)))
    for k in range(1,n):
        diag = np.mean(eye[:k],axis=0)-eye[k]
        generators.append(np.diag(diag*np.sqrt(2)/np.linalg.norm(diag)))
    basis = np.array(generators)
    flat = basis.reshape((n*n-1,-1))
    np.testing.assert_allclose(flat@flat.conj().T,2*np.eye(n*n-1),rtol=0,atol=1e-12)
    ab = basis[:,None] @ basis[None,:]
    ba = ab.swapaxes(0,1)
    f = (ab-ba).reshape(-1,n*n) @ flat.conj().T / (4j)
    g = (ab+ba).reshape(-1,n*n) @ flat.conj().T / 4
    f2 = float(np.linalg.norm(f)**2)
    g2 = float(np.linalg.norm(g)**2)
    assert abs(f2-n*(n*n-1))<1e-11 and abs(g2-(n*n-4)*(n*n-1)/n)<1e-11
    assert abs(archive['f_sq_sum']-f2)<1e-4 and abs(archive['d_sq_sum']-g2)<1e-4
    return dict(f2=f2,d2=g2)


def info(rank, n_env, f, frag):
    # The reduced fragment spectrum equals the nonzero spectrum of its r x r Gram matrix.
    overlap = math.sqrt(f*(1-f)) + .75*(1-f)
    def entropy(m):
        c = overlap**m
        ev = [(1+(rank-1)*c)/rank]+[(1-c)/rank]*(rank-1)
        return -sum(q*math.log(q) for q in ev if q>0)
    return entropy(n_env)+entropy(frag)-entropy(n_env-frag)


def ladder(data):
    error, symmetry, spots, omitted = [], [], [], 0
    for x in data.values():
        for v in x.get('statevector_ladder',{}).values():
            N = v['n_ququints']
            n, f = N-1,v['branch_fidelity']
            for level in v['ladder']:
                r = level['rank_r']
                assert level['d_cp']+level['codim_c']==4 and r+level['codim_c']==5
                spots.append(abs(r/5-level['selective_prob']))
                pairs = {p['frag_size']:p['I_S_F'] for p in level['darwinism_curve']}
                omitted += n-len(pairs)
                for m, obs in pairs.items():
                    error.append(abs(obs-info(r,n,f,m)))
                cutoff = {m for m in pairs if .2 <= m/n <= .8}
                assert cutoff and cutoff=={n-m for m in cutoff}
                symmetry.append(abs(statistics.mean(info(r,n,f,m) for m in cutoff)-info(r,n,f,n)/2))
    assert max(symmetry)<1e-12 and max(spots)<1e-6
    return dict(points=len(error),missing=omitted,max_mi_abs_error=max(error),
                max_projection_error=max(spots),max_centered_mean_identity_error=max(symmetry))


def gradient(data):
    saved, = [v for k,v in data.items() if k.endswith('summary_exponents')]
    out = {}
    for key,values in saved.items():
        pts = sorted((v['n_ququints'],v['grad_000_var'],v['n_samples']) for v in data.values()
                     if 'grad_000_var' in v and f"{v['readout_mode']}_r{v['rank_r']}"==key)
        assert min(t[1] for t in pts)>1e-28
        def fit(t):
            return -statistics.linear_regression([n for n,_,_ in t],[math.log(v,5) for _,v,_ in t]).slope
        a = fit(pts)
        assert abs(a-values['alpha_base5'])<1e-11
        out[key]=dict(alpha=a,alpha_drop_largest=fit(pts[:-1]),N=[pts[0][0],pts[-1][0]],
                      min_samples=min(t[2] for t in pts))
    return out


def parity(d):
    # Only the two-body XX+ZZ product model (Part 2B), not the graph phase interaction.
    j = np.arange(d)
    R = np.eye(d)[(-j)%d]
    P = (np.eye(d)-R)/2
    x = np.roll(np.eye(d),1,axis=0)
    hx,hz = (x+x.T)/2,np.diag(np.cos(2*np.pi*j/d))
    phi = np.exp(1j*np.pi*np.array([0,2/3,0] if d==3 else [0,.5,1,1.5,.25]))/np.sqrt(d)
    err = max(float(np.max(abs(t@P-P@t))) for t in [hx,hz])
    assert err<1e-12 and np.linalg.matrix_rank(P)==d//2
    q = float(np.vdot(phi,P@phi).real)
    assert abs(q-(.5 if d==3 else (4-math.sqrt(2))/10))<1e-12
    u = d//2
    smax = q*math.log(u/q)+(1-q)*math.log((d-u)/(1-q))
    return dict(odd_sector=q,mixed_target=u/d,commutator_max=err,cap=smax,
                cap_over_log_d=smax/math.log(d),theta_excess_floor_pct=100*(math.log(d)/smax-1))


def horizon(record):
    steps = record['data']
    nd = [r for k,r in steps.items() if k.startswith('part2a_nqs')]
    stats = {}
    for group, rows in record['ratios'].items():
        pct, floors = {}, {}
        drift = []
        for key,v in rows.items():
            d = v['d']
            w = []
            for field,dim in [('theta_d',d),('theta_2',2)]:
                if group.startswith('part2a'):
                    prefix = key.split('_chi')[0]
                    k = (f'part2a_ext_mps_{prefix}_d{dim}_chi2048' if 'ext_' in group
                         else f'part2a_mps_{prefix}_d{dim}_chi1024')
                    r = steps[k]
                    y = 1/r['S_E_loc']
                    assert abs(y-r['theta_dyn'])<1e-12
                    drift.append(r['norm_drift'])
                elif 'bulk_norm' in key:
                    k = key.removeprefix('bulk_norm_').split('_vs_')[int(dim==2)]
                    r = steps[k]
                    y = r['theta_dyn_mean']*r['N_E']
                    drift.append(r['max_norm_drift'])
                else:
                    N = key.split('_')[1]
                    r = steps[f'part2b_syk_d{dim}_{N}']
                    y = r['theta_dyn_mean']
                    drift.append(r['max_norm_drift'])
                assert r['d']==dim and abs(y-v[field])<1e-12
                w.append(y)
            x = abs((w[0]/w[1]) / math.log(2,d)-1)
            assert abs(x-v['relative_deviation'])<1e-12
            assert (x<.01)==bool(v['universality_confirmed']) and v['tolerance']==.01
            pct[key]=100*x
            if group.startswith('part2b'):
                # Conditional lower bound. Use archived denominator, not an ideal d=2 baseline.
                m = 1 if 'bulk_norm' in key else int(key.split('_')[1][1:])-1
                floors[key]=100*(1/(m*parity(d)['cap']*w[1]*math.log(2,d))-1)
        stats[group]=dict(count=len(pct),below_one_pct=sum(x<1 for x in pct.values()),
                          max_norm_drift=max(drift,default=None),error_pct=pct)
        if floors:
            stats[group]['conditional_lower_bound_signed_pct']=floors
            stats[group]['lower_bound_above_one_pct']=sum(x>=1 for x in floors.values())
    return dict(groups=stats,nqs_fallback=sum(x['solver']=='jax_rbm_vmc_fallback' for x in nd),
                nqs_undefined=sum(x['theta_nqs'] is None for x in nd))


def run():
    src=json.loads(Path(__file__).with_name('evidence.json').read_text())
    assert all(i['hardware']['backend']=='gpu' for i in src.values())
    assert src['horizon_ext']['nested_baseline_equal']
    records=src['ladder_base']['data']['part1a_su5_algebra']['algebras']
    small=experiment()
    old=src['horizon_base']['data']['part2b_syk_d2_N6']
    assert abs(small['rk4_40']['theta_mean']-old['theta_dyn_mean'])<1e-6
    assert abs(small['eigh']['theta_mean']-old['theta_dyn_mean'])<1e-6
    assert abs(small['rk4_40']['norm_drift']-old['max_norm_drift'])<1e-6
    return dict(algebra={d:algebra(d,records['su'+str(d)]) for d in (2,3,5)},
                ladder={k:ladder(v['data']) for k,v in src.items() if k.startswith('ladder')},
                gradients={k:gradient(v['data']) for k,v in src.items() if k.startswith('ladder')},
                horizon={k:horizon(v) for k,v in src.items() if k.startswith('horizon')},
                local_reflection={d:parity(d) for d in (3,5)},d2_N6=small)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Do not disable assertions.')
    print(json.dumps(run(),indent=2,allow_nan=False))
