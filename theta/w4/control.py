from bao import test,cert,json
from scipy.optimize import minimize_scalar
rows=[]
for i,m in enumerate(cert['models'][1:],1):
 p=dict(m['params'],beta3=0.)
 fun=lambda om:test(p,1,om)['chi2']
 a=minimize_scalar(fun,bounds=(.21,.42),method='bounded',options=dict(xatol=2e-7))
 assert a.success and abs(fun(a.x)-test(p,2,a.x)['chi2'])<1e-9
 rows.append(dict(i=i,om=a.x,**test(p,1,a.x)))
open('control.json','w').write(json.dumps(rows,indent=2))
