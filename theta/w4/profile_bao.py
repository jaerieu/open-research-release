from bao import test,cert,json
from scipy.optimize import minimize_scalar
rows=[]
for i,m in enumerate(cert["models"]):
 p=m["params"]
 for c in (1,2):
  fun=lambda om:test(p,c,om)['chi2']
  a=minimize_scalar(fun,bounds=(.21,.42),method='bounded',options=dict(xatol=2e-7))
  assert a.success and .211<a.x<.419 and a.fun<min(fun(.21),fun(.42))
  rows.append(dict(i=i,c=c,om=a.x,**test(p,c,a.x)))
open("profile.json","w").write(json.dumps(rows,indent=2))
