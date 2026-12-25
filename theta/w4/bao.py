import numpy as np,json
from scipy.integrate import solve_ivp,quad
from scipy.optimize import brentq
from scipy.linalg import solve_triangular
cert=json.load(open('CERT_W4_AXIS_A_PATCHED_COSMOLOGY.json'))
data=np.loadtxt('mean.txt',dtype=str)
assert data.shape==(13,3) and set(data[:,2])=={'DM_over_rs','DH_over_rs','DV_over_rs'}
z,y=data[:,:2].astype(float).T
C=np.loadtxt('cov.txt')
assert C.shape==(13,13) and np.allclose(C,C.T)
L=np.linalg.cholesky(C)
def white(x):return solve_triangular(L,x,lower=True)
def test(p,c,om=.315):
 r=9e-5; f=p['f_MPl'];u=p['dV_over_V0']
 def run(v):
  def rhs(x,X):
   a=np.exp(x);phi,q,D=X;K=1+c*p['beta3']/(1+p['n_star_over_n0']*a**3)
   h=np.hypot(phi,f)
   E=np.sqrt(om/a**3+r/a**4+(v*(1+u*phi/h)+q*q/(2*K))/3)
   return [q/K/E,-3*q-v*u*f*f/h**3/E,1/a/E]
  sol=solve_ivp(rhs,(-np.log(1101),0),[p['phi_init_MPl'],0,0],method='DOP853',dense_output=True,rtol=2e-10,atol=1e-13)
  assert sol.success
  def E(x):return np.exp(-x)/rhs(x,sol.sol(x))[2]
  return E,sol.sol
 v=brentq(lambda v:run(v)[0](0)-1,.01,6)
 E,F=run(v);x=-np.log1p(z)
 dm=F(0)[2]-F(x)[2];dh=1/E(x)
 if not u:
  assert max(abs(dm[i]-quad(lambda t:1/np.sqrt(om*(1+t)**3+r*(1+t)**4+1-om-r),0,t)[0]) for i,t in enumerate(z))<1e-7
 X=white(np.select([data[:,2]=='DM_over_rs',data[:,2]=='DH_over_rs'],[dm,dh],(z*dm**2*dh)**(1/3)))
 Y=white(y);A=X@Y/(X@X)
 return dict(V0=v,c_over_H0rd=A,chi2=float(np.linalg.norm(Y-A*X)**2))
if __name__=="__main__":
 out={m['name'] if 'name' in m else str(i):[test(m['params'],c) for c in (1,2)] for i,m in enumerate(cert['models'])}
 print(json.dumps(out,indent=2))
