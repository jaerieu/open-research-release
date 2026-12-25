import numpy as np
from scipy.linalg import expm
p = (__file__.rsplit("/", 1)[0] + "/" if "/" in __file__ else "") + "pulse_ccz3_clean.csv"
u = np.loadtxt(p, delimiter=",", dtype=np.float64)
I4 = np.eye(4, dtype=np.complex128)
a = np.diag(np.sqrt([1.0, 2.0, 3.0]), 1).astype(np.complex128)
n = a.conj().T @ a
anh = 0.5 * (n @ (n - I4))
K = lambda A, B, C: np.kron(np.kron(A, B), C)
H0 = (
    -2.00 * (K(anh, I4, I4) + K(I4, I4, anh)) - 1.85 * K(I4, anh, I4) + 0.35 * K(I4, n, I4)
    + 0.28 * (K(a.conj().T, a, I4) + K(a, a.conj().T, I4) + K(I4, a.conj().T, a) + K(I4, a, a.conj().T))
)
ops = (a + a.conj().T, 1j * (a.conj().T - a), n)
Hc = np.stack([K(op if q == 0 else I4, op if q == 1 else I4, op if q == 2 else I4) for q in range(3) for op in ops])
U = np.eye(64, dtype=np.complex128)
for row in u:
    U = expm(-0.5j * (H0 + np.tensordot(row, Hc, axes=(0, 0)))) @ U
idx = [16 * i + 4 * j + k for i in range(3) for j in range(3) for k in range(3)]
U_tgt = np.diag([np.exp(2j * np.pi * (i * j * k) / 3.0) for i in range(3) for j in range(3) for k in range(3)])
U_sub = U[np.ix_(idx, idx)]
F = float(abs(np.vdot(U_tgt, U_sub)) ** 2 / (27.0 ** 2))
leak = float(1.0 - np.sum(np.abs(U_sub) ** 2) / 27.0)
print(f"F={F:.8f} guard_leakage={leak:.8f}")
assert F >= 0.9999 and leak < 0.0001
