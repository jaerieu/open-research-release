"""Independent propagation of only the 27 computational columns via Hermitian eigensystems."""
from pathlib import Path
from itertools import product
import json
import numpy as np

def propagate(pulses):
    levels = list(product(range(4), repeat=3))
    sub = [i for i,x in enumerate(levels) if max(x)<3]
    # Build lowering operators directly in occupation-number basis.
    a = np.zeros((3,64,64),complex)
    for j,x in enumerate(levels):
        for q in range(3):
            if x[q]:
                a[q,j-4**(2-q),j]=np.sqrt(x[q])
    drift = np.diag([sum(c*n*(n-1)/2 for n,c in zip(x,(-2.,-1.85,-2.)))+.35*x[1] for x in levels]).astype(complex)
    for i in range(2):
        link = .28*a[i].T@a[i+1]
        drift += link+link.T
    drive=np.stack([t for b in a for t in (b+b.T,1j*(b.T-b),b.T@b)])
    v=np.eye(64,dtype=complex)[:,sub]
    for p in pulses:
        e,u=np.linalg.eigh(drift+np.einsum("i,ijk->jk",p,drive))
        v=u@(np.exp(-.5j*e)[:,None]*(u.conj().T@v))
    block=v[sub]
    target=np.exp(2j*np.pi*np.prod(np.array(levels)[sub],axis=1)/3)
    return dict(overlap=float(abs(np.vdot(target,np.diag(block))/27)**2),
        leakage=float(1-np.linalg.norm(block)**2/27),
        isometry_error=float(np.max(np.abs(v.conj().T@v-np.eye(27)))))
if __name__=='__main__':
    data=np.loadtxt(Path(__file__).with_name('pulse_ccz3_clean.csv'),delimiter=',')
    assert data.shape==(500,9) and np.isfinite(data).all()
    rows={str(k):propagate(k*data) for k in (1,.99,1.01)}
    assert abs(rows["1"]["overlap"]-.99998315)<6e-9
    assert abs(rows["1"]["leakage"]-.00001236)<6e-9
    assert max(r['isometry_error'] for r in rows.values())<1e-10
    print(json.dumps(rows,indent=2))
