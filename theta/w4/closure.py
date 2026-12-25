"""Independent homogeneous RK4 in N=ln a, q=K phi_dot; H0=MPl=1."""
import json, math
from pathlib import Path
root=Path('.')
cert=json.loads((root/'CERT_W4_AXIS_A_PATCHED_COSMOLOGY.json').read_text())
stage=json.loads((root/'CERT_W4_COLAB_STAGE3_EMCEE_CONVERGED_20261221.json').read_text())
fid=cert['fiducial_planck18']
om,oc,orr=[fid[k] for k in ('Omega_m0','Omega_c0','Omega_r0')]

def solve(p,c,steps):
    f,v=p['f_MPl'],p['V0_star']
    dv=v*p['dV_over_V0']
    def rhs(x,y):
        phi,q=y
        a=math.exp(x)
        r=p['n_star_over_n0']*a**3
        b=p['beta3']/(1+r)
        K=1+c*b
        s=math.hypot(phi,f)
        rho=q*q/(2*K)+v+dv*phi/s
        H2=om/a**3+orr/a**4+rho/3
        H=math.sqrt(H2)
        return q/K/H,-3*q-dv*f*f/s**3/H
    y=(p['phi_init_MPl'],0.)
    h=math.log(1101)/steps
    for i in range(steps):
        x=(i-steps)*h
        def shift(k,d):
            return tuple(u+d*h*t for u,t in zip(y,k))
        k=rhs(x,y)
        l=rhs(x+h/2,shift(k,.5))
        m=rhs(x+h/2,shift(l,.5))
        n=rhs(x+h,shift(m,1))
        y=shift([sum((a,2*b,2*d,e))/6 for a,b,d,e in zip(k,l,m,n)],1)
    phi,q=y
    r=p['n_star_over_n0']
    b=p['beta3']/(1+r)
    K=1+c*b
    speed2=(q/K)**2
    rho=.5*K*speed2+v+dv*phi/math.hypot(phi,f)
    # rho'=-3(K+K'/6) phi_dot^2 by differentiating the energy.
    return dict(H2=om+orr+rho/3,w=-1+(K-.5*c*b*r/(1+r))*speed2/rho,
                Gamma_proxy=c*b*speed2/(3*oc),K=K)

rows=[]
for model in cert['models']:
    p=model['params']
    z=model['z_checkpoints']['0.0']
    ref=dict(H2=model['gates']['H2_at_z0'],w=z['w_eff'],Gamma_proxy=z['Gamma_mom'],K=1/z['cs2'])
    def err(a,b): return max(abs(a[k]-b[k]) for k in a)
    runs={}
    for c in [1,2]:
        fine=solve(p,c,4096)
        delta=err(fine,solve(p,c,2048))
        assert delta<1e-9
        runs[str(c)]=dict(values=fine,step_delta=delta,max_diff_certificate=err(fine,ref))
    assert runs['2']['max_diff_certificate']<1e-8
    if p['beta3']>0: assert abs(runs['1']['values']['H2']-1)>1e-6
    rows.append(dict(model=model['label'],runs=runs))
free=stage['w4_free_map']
gamma,dev=free['params'][-2:]
assert dev==0 and gamma>0
# Gamma/(1+w)=2b rho_phi / [(K+b'/3) rho_c] <= 2 rho_phi/rho_c
bound=2*(1-om-orr)/oc
base=cert["models"][0]["z_checkpoints"]
for row,m in zip(rows,cert["models"]):
    ratios={z:t["fsigma8"]/base[z]["fsigma8"] for z,t in m["z_checkpoints"].items()}
    row["sigma8_multiplier_match_today"]=1/ratios["0.0"]
    row["max_remaining_shape_pct"]=100*max(abs(r/ratios["0.0"]-1) for r in ratios.values())
    row["tested_z"]=list(ratios)
print(json.dumps(dict(K_convention='1+c beta_eff',fixed_V0=rows,
    stage3_free_reported=dict(gamma_today=gamma/1.1,w0_dev=dev,
        velocity_bias_pct=free['metrics']['vel_bias_max_pct']),
    certificate_Gamma_at_w_minus_one=0,
    min_dev_if_identical_proxy_fiducial=gamma/1.1/bound),indent=2))
