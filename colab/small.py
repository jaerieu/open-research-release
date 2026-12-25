"""CPU-only 64-sample d=2, N=6 independent propagation using dense eigensystems."""
from itertools import combinations
import math
import numpy as np


def experiment():
    n, b, d, h = 6, 32, 2, 0.05
    rng = np.random.default_rng(137 + 1000*d + n)
    # The archived sampler uses two batches. Its disorder stream depends on batch size.
    dim = d**n
    idx = np.arange(dim)
    def term(i, j=None):
        mask = 1 << (n-i-1)
        if j is not None:
            mask |= 1 << (n-j-1)
        x = np.eye(dim)[idx ^ mask]
        z = np.diag([(-1)**(int(k & mask).bit_count()) for k in idx])
        return x, z

    phi = np.array([1,1j])/np.sqrt(2)
    psi0 = phi
    for _ in range(n-1):
        psi0 = np.kron(psi0,phi)
    metrics = {'eigh':[], 'rk4_40':[], 'rk4_80':[]}
    for _ in range(2):
        jx, jz = [rng.normal(0.,1.,(b,n,n)).astype(np.float32) for _ in range(2)]
        hx, hz = [rng.normal(0.,.5,(b,n)).astype(np.float32) for _ in range(2)]
        H = np.zeros((b,dim,dim))
        for i,j in combinations(range(n),2):
            x,z = term(i,j)
            H += (jx[:,i,j,None,None]*x + jz[:,i,j,None,None]*z)/math.sqrt(n)
        for i in range(n):
            x,z = term(i)
            H += hx[:,i,None,None]*x + hz[:,i,None,None]*z
        e,u = np.linalg.eigh(H)
        amplitudes = u.swapaxes(1,2) @ psi0
        for label in metrics:
            if label=='eigh':
                phase = np.exp(-2j*e)
            else:
                m = int(label.split('_')[1])
                w = -1j*e*h*40/m
                phase = (1+w*(1+w*(1/2+w*(1/6+w/24))))**m
            psi = (u @ (amplitudes*phase)[...,None])[...,0]
            norms = np.linalg.norm(psi,axis=-1)
            psi = (psi/norms[:,None]).reshape((b,)+(d,)*n)
            s_env = np.zeros(b)
            for i in range(1,n):
                mat = np.moveaxis(psi,i+1,1).reshape((b,d,-1))
                p = np.linalg.eigvalsh(mat @ mat.conj().swapaxes(1,2))
                s_env -= np.sum(p*np.log(p),axis=-1)
            metrics[label].append(np.stack([norms,1/s_env]))
    result = {}
    for label,blocks in metrics.items():
        norm,theta = np.concatenate(blocks,axis=1)
        result[label] = dict(theta_mean=float(theta.mean()),theta_sem=float(theta.std(ddof=1)/8),
                             norm_drift=float(np.max(np.abs(norm-1))))
    return result

if __name__ == '__main__':
    print(experiment())
