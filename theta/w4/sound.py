from bao import cert,json,np,solve_ivp
rows=json.load(open("profile.json"))
output=[]
for row in rows[::2]:
 p=cert['models'][row['i']]['params']
 om=row['om'];f=p['f_MPl'];u=p['dV_over_V0'];v=row['V0'];b=p['beta3'];r=p['n_star_over_n0']
 def deriv(x,y):
  phi,q=y;a=np.exp(x);K=1+b/(1+r*a**3);h=np.hypot(phi,f)
  E=np.sqrt(om/a**3+9e-5/a**4+(v*(1+u*phi/h)+q*q/(2*K))/3)
  return q/K/E,-3*q-v*u*f*f/h**3/E
 X=np.linspace(-np.log(1101),0,1102)
 sol=solve_ivp(deriv,(X[0],0),[p['phi_init_MPl'],0],t_eval=X,method='DOP853',rtol=2e-10,atol=1e-13)
 assert sol.success
 a=np.exp(X);B=b/(1+r*a**3);t=r*a**3/(1+r*a**3);K=1+B;d=(sol.y[1]/K)**2
 rho=3*(om-.0493)/a**3
 I=rho+B*(1-.5*t)*d;A=B*t*(1-t)*d;mix=B**2*(1-t)**2*d
 W=I+K*A+mix
 # Symmetric generalized longitudinal characteristic polynomial
 D=(I-K*A)**2+mix*(2*(I+K*A)+mix)
 fast=(W+np.sqrt(D))/(2*I*K);slow=2*A/(W+np.sqrt(D))
 assert min(I)>0 and min(slow)>=0 and max(fast)<=1+1e-12
 np.testing.assert_allclose((1-fast)*(1-slow),(B*rho+B**2*t*d/2)/(I*K),atol=2e-15)
 output.append(dict(model=row['i'],slow_c_today=float(np.sqrt(slow[-1])),fast_c_today=float(np.sqrt(fast[-1])),ratio_ck_over_H_at_k01=float(299.792458*np.sqrt(slow[-1]))))
open('sound.json','w').write(json.dumps(output,indent=2))
