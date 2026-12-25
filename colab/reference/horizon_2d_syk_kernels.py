"""Wave 4 TPU-2 Kernels: 2D Horizon Lattice (S^2 / Torus) & SYK Fast-Scrambling Theta_Re Universality.

Implements:
  - Enforced IEEE-754 fp32 MXU precision on TPU v6e:
        jax.config.update("jax_default_matmul_precision", "highest")
  - Static-shape jax.jit + jax.vmap kernels with zero unexpected XLA recompilations.
  - Atomic JSON checkpoint save + skip-completed-step resume.
  - Exact N=1, 2 analytical & ED cross-checks for ln(2)/ln(3) and ln(2)/ln(5).
  - Part 2A: 2D horizon lattice topologies (periodic Torus L_x x L_y & triangulated/icosahedral S^2
    horizon graphs, N=12..24 on TPU, scalable down to L=2x3 / N=6..10 for Gate-A) with dual:
      (1) High-chi snake-MPS/DMRG + swap-split Trotter quench via `quimb` (chi=256..1024 on TPU),
      (2) `NetKet` Neural Quantum State (RBM variational ansatz on JAX/TPU) cross-check.
  - Part 2B: All-to-all SYK-type su(d) fast-scrambling disorder-averaged jax.vmap ensemble
    (N=8..14 for d=2,3; N=6..10 for d=5 on TPU), testing:
        Theta_Re(d=3) / Theta_Re(d=2) -> ln(2)/ln(3) = 0.63092975
        Theta_Re(d=5) / Theta_Re(d=2) -> ln(2)/ln(5) = 0.43067656
    under the pre-registered < 1% universality criterion vs honest shift reporting (zero post-hoc parameters).
"""

from __future__ import annotations

import gc
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jax

# MANDATORY TPU v6e PRECISION GUARD: force full IEEE-754 fp32 MXU matmul precision
jax.config.update("jax_default_matmul_precision", "highest")

import jax.numpy as jnp
import numpy as np
from scipy.linalg import expm
from scipy.spatial import ConvexHull

# Pre-registered exact analytical targets (ZERO post-hoc parameters)
LN2_OVER_LN3: float = math.log(2.0) / math.log(3.0)  # 0.6309297535714575
LN2_OVER_LN5: float = math.log(2.0) / math.log(5.0)  # 0.43067655807339306
PRE_REGISTERED_UNIVERSALITY_TOL: float = 0.01  # < 1% threshold
TPU_V6E_CU_PER_HOUR: float = 4.1

# Static-shape JIT kernel cache & compile-count tracker (for Gate-A zero-recompilation verification)
_SYK_KERNEL_CACHE: dict[tuple[int, int, int], Any] = {}
_SYK_COMPILE_COUNT: dict[tuple[int, int, int], int] = {}


# ---------------------------------------------------------------------------
# 1. Precision Guard & Atomic JSON Checkpointing
# ---------------------------------------------------------------------------


def configure_tpu_precision() -> dict[str, Any]:
    """Enforce jax_default_matmul_precision='highest' and report active JAX hardware."""
    jax.config.update("jax_default_matmul_precision", "highest")
    precision = str(jax.config.jax_default_matmul_precision)
    if precision != "highest":
        raise RuntimeError(
            f"Expected jax_default_matmul_precision='highest', got {precision!r}"
        )
    devices = jax.devices()
    backend = jax.default_backend()
    device_strs = [str(dev) for dev in devices]
    device_kinds = [getattr(dev, "device_kind", str(dev)) for dev in devices]
    is_tpu = backend == "tpu"
    is_tpu_v6e = any("v6e" in k.lower() or "trillium" in k.lower() for k in device_kinds)
    return {
        "jax_version": jax.__version__,
        "backend": backend,
        "matmul_precision": precision,
        "num_devices": len(devices),
        "devices": device_strs,
        "device_kinds": device_kinds,
        "is_tpu": is_tpu,
        "is_tpu_v6e": is_tpu_v6e,
    }


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_checkpoint(ckpt_path: str | Path) -> dict[str, Any]:
    """Load existing checkpoint JSON or initialize a fresh schema."""
    path = Path(ckpt_path)
    if path.exists():
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        data.setdefault("completed_steps", {})
        data.setdefault("universality_summary", {})
        return data
    return {
        "schema_version": "post_v295_tpu2_v1",
        "created_utc": _utc_now_iso(),
        "updated_utc": _utc_now_iso(),
        "pre_registered_targets": {
            "ln2_over_ln3": LN2_OVER_LN3,
            "ln2_over_ln5": LN2_OVER_LN5,
            "universality_tolerance": PRE_REGISTERED_UNIVERSALITY_TOL,
            "free_fitting_parameters": 0,
        },
        "hardware": configure_tpu_precision(),
        "completed_steps": {},
        "universality_summary": {},
    }


def save_checkpoint_atomic(ckpt_path: str | Path, data: dict[str, Any]) -> None:
    """Atomically write checkpoint JSON via temp file + fsync + os.replace."""
    path = Path(ckpt_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f"{path.name}.tmp.{os.getpid()}")
    data["updated_utc"] = _utc_now_iso()
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, path)


def step_is_completed(ckpt: dict[str, Any], step_key: str) -> bool:
    """Return True if step_key is already present in checkpoint completed_steps."""
    return step_key in ckpt.get("completed_steps", {})


def record_completed_step(
    ckpt_path: str | Path,
    ckpt: dict[str, Any],
    step_key: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Store payload under step_key and atomically flush checkpoint to disk."""
    ckpt.setdefault("completed_steps", {})[step_key] = payload
    save_checkpoint_atomic(ckpt_path, ckpt)
    return ckpt


# ---------------------------------------------------------------------------
# 2. Physics Primitives, Operators & Pre-Registered Falsification Criteria
# ---------------------------------------------------------------------------


def theta_re_exact(hilbert_dim: int) -> float:
    """Exact 0 = Theta modular/decoherence susceptibility 1 / ln(D)."""
    if hilbert_dim <= 1:
        raise ValueError(f"hilbert_dim must be > 1, got {hilbert_dim}")
    return 1.0 / math.log(float(hilbert_dim))


def evaluate_universality_ratio(
    theta_d: float,
    theta_2: float,
    d: int,
    tol: float = PRE_REGISTERED_UNIVERSALITY_TOL,
) -> dict[str, Any]:
    """Evaluate pre-registered universality ratio Theta_Re(d)/Theta_Re(2) vs ln(2)/ln(d).

    Zero post-hoc fitting parameters: strictly classifies '< tol' as UNIVERSALITY_CONFIRMED
    and '>= tol' as GEOMETRIC_OR_SCRAMBLING_SHIFT_DETECTED with exact signed deviation.
    """
    if d <= 2:
        raise ValueError(f"Target dimension d must be > 2, got {d}")
    if theta_2 <= 0.0 or theta_d <= 0.0:
        raise ValueError(f"Theta values must be positive: theta_d={theta_d}, theta_2={theta_2}")
    target = math.log(2.0) / math.log(float(d))
    observed = float(theta_d) / float(theta_2)
    signed_dev = observed - target
    rel_dev = abs(signed_dev) / target
    confirmed = rel_dev < tol
    return {
        "d": int(d),
        "theta_d": float(theta_d),
        "theta_2": float(theta_2),
        "observed_ratio": observed,
        "target_ln2_over_lnd": target,
        "signed_deviation": signed_dev,
        "relative_deviation": rel_dev,
        "relative_deviation_pct": 100.0 * rel_dev,
        "tolerance": float(tol),
        "verdict": (
            "UNIVERSALITY_CONFIRMED"
            if confirmed
            else "GEOMETRIC_OR_SCRAMBLING_SHIFT_DETECTED"
        ),
        "universality_confirmed": bool(confirmed),
    }


def make_normalized_zd_operators(d: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build Frobenius-normalized traceless Hermitian Z_d clock-Ising generators:
        Tr(hx^2)/d = 1, Tr(hz^2)/d = 1, Tr(zz^2)/d^2 = 1.
    Works for all d >= 2 (including d=2 qubits, d=3 qutrits, d=5 ququints).
    """
    if d < 2:
        raise ValueError(f"Local dimension d must be >= 2, got {d}")
    w = np.exp(2j * np.pi / d)
    z_diag = np.array([w**m for m in range(d)], dtype=np.complex128)
    z_mat = np.diag(z_diag)
    x_mat = np.zeros((d, d), dtype=np.complex128)
    for m in range(d):
        x_mat[(m + 1) % d, m] = 1.0

    hx = 0.5 * (x_mat + x_mat.conj().T)
    hz = 0.5 * (z_mat + z_mat.conj().T)
    zz_diag = np.real(np.outer(z_diag, z_diag.conj()))

    hx = hx / math.sqrt(float(np.real(np.trace(hx @ hx))) / d)
    hz = hz / math.sqrt(float(np.real(np.trace(hz @ hz))) / d)
    zz_diag = zz_diag / math.sqrt(float(np.sum(zz_diag**2)) / (d * d))
    return hx, hz, zz_diag


def su_d_generators(d: int, frobenius_unit: bool = True) -> np.ndarray:
    """Construct all d^2 - 1 traceless Hermitian generalized Gell-Mann generators of su(d).

    If frobenius_unit=True:  Tr(T_a T_b) / d = delta_{ab}.
    If frobenius_unit=False: Tr(T_a T_b) = 2 delta_{ab}.
    """
    if d < 2:
        raise ValueError(f"Local dimension d must be >= 2, got {d}")
    gens: list[np.ndarray] = []
    # Symmetric off-diagonal
    for j in range(d):
        for k in range(j + 1, d):
            mat = np.zeros((d, d), dtype=np.complex128)
            mat[j, k] = 1.0
            mat[k, j] = 1.0
            gens.append(mat)
    # Antisymmetric off-diagonal
    for j in range(d):
        for k in range(j + 1, d):
            mat = np.zeros((d, d), dtype=np.complex128)
            mat[j, k] = -1.0j
            mat[k, j] = 1.0j
            gens.append(mat)
    # Diagonal Cartan generators
    for m in range(1, d):
        mat = np.zeros((d, d), dtype=np.complex128)
        for j in range(m):
            mat[j, j] = 1.0
        mat[m, m] = -float(m)
        mat *= math.sqrt(2.0 / float(m * (m + 1)))
        gens.append(mat)

    arr = np.stack(gens, axis=0)
    if frobenius_unit:
        arr = arr * math.sqrt(float(d) / 2.0)
    return arr


def zero_energy_initial_site_state(d: int) -> np.ndarray:
    """Single-site pure state with exact <hz> = 0 and <hx> = 0 (infinite-temperature beta=0 energy)."""
    if d == 2:
        return np.array([1.0, 1.0j], dtype=np.complex128) / math.sqrt(2.0)
    if d == 3:
        return (
            np.array([1.0, np.exp(2j * np.pi / 3.0), 1.0], dtype=np.complex128)
            / math.sqrt(3.0)
        )
    if d == 5:
        # Uniform |phi_m|^2 = 1/5 => <hz> = 0 identically.
        # Phases (0, pi/2, pi, 3pi/2, pi/4) => sum cos(delta_m) = 0 + 0 + 0 - sqrt(2)/2 + sqrt(2)/2 = 0.
        phases = np.array(
            [0.0, 0.5 * np.pi, np.pi, 1.5 * np.pi, 0.25 * np.pi], dtype=np.float64
        )
        return np.exp(1j * phases) / math.sqrt(5.0)
    raise ValueError(f"Unsupported local dimension d={d}; expected 2, 3, or 5.")


def von_neumann_entropy_from_rdm(rho: np.ndarray) -> float:
    """Compute exact von Neumann entropy S_vN(rho) = -Tr(rho ln rho) in nats."""
    rho_h = 0.5 * (rho + rho.conj().T)
    evals = np.linalg.eigvalsh(rho_h)
    evals = np.clip(np.real(evals), 0.0, 1.0)
    total = float(np.sum(evals))
    if total <= 0.0:
        return 0.0
    evals = evals / total
    mask = evals > 1e-15
    return float(-np.sum(evals[mask] * np.log(evals[mask])))


# ---------------------------------------------------------------------------
# 3. Part 2A: 2D Horizon Lattice Topologies (Torus & Triangulated/Icosahedral S^2)
# ---------------------------------------------------------------------------


def build_2d_torus_graph(lx: int, ly: int) -> dict[str, Any]:
    """Build periodic 2D Torus L_x x L_y horizon graph with snake-MPS vertex ordering."""
    if lx < 2 or ly < 2:
        raise ValueError(f"Torus dimensions must satisfy lx, ly >= 2; got {lx}x{ly}")
    n_sites = lx * ly
    coord_to_idx: dict[tuple[int, int], int] = {}
    idx_to_coord: list[tuple[int, int]] = []
    # Boustrophedon (snake) ordering minimizes 1D MPS edge span
    idx = 0
    for y in range(ly):
        xs = range(lx) if (y % 2 == 0) else range(lx - 1, -1, -1)
        for x in xs:
            coord_to_idx[(x, y)] = idx
            idx_to_coord.append((x, y))
            idx += 1

    edge_set: set[tuple[int, int]] = set()
    for x in range(lx):
        for y in range(ly):
            u = coord_to_idx[(x, y)]
            for nx, ny in [((x + 1) % lx, y), (x, (y + 1) % ly)]:
                v = coord_to_idx[(nx, ny)]
                if u != v:
                    edge_set.add((min(u, v), max(u, v)))
    edges = sorted(edge_set)
    max_span = max((v - u) for u, v in edges)
    return {
        "topology": "torus",
        "label": f"torus_{lx}x{ly}",
        "lx": int(lx),
        "ly": int(ly),
        "n_sites": int(n_sites),
        "n_edges": len(edges),
        "edges": edges,
        "snake_max_span": int(max_span),
        "euler_characteristic": 0,
    }


def build_s2_horizon_graph(n_sites: int) -> dict[str, Any]:
    """Build exact triangulated polyhedral S^2 horizon graph (Euler V - E + F = 2, E = 3V - 6).

    - N = 6:  Regular Octahedron (4-regular Platonic S^2, great for Gate-A).
    - N = 12: Regular Icosahedron (5-regular Platonic S^2).
    - General N >= 4 (e.g. N=8, 10, 16, 20, 24): Golden-spiral Fibonacci sphere
      triangulated via 3D ConvexHull on S^2, ordered by latitude for snake-MPS locality.
    """
    if n_sites < 4:
        raise ValueError(f"S^2 triangulation requires n_sites >= 4, got {n_sites}")

    if n_sites == 6:
        pts = np.array(
            [
                [0.0, 0.0, 1.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [-1.0, 0.0, 0.0],
                [0.0, -1.0, 0.0],
                [0.0, 0.0, -1.0],
            ],
            dtype=np.float64,
        )
        poly_name = "octahedron"
    elif n_sites == 12:
        phi = 0.5 * (1.0 + math.sqrt(5.0))
        raw = np.array(
            [
                [-1, phi, 0],
                [1, phi, 0],
                [-1, -phi, 0],
                [1, -phi, 0],
                [0, -1, phi],
                [0, 1, phi],
                [0, -1, -phi],
                [0, 1, -phi],
                [phi, 0, -1],
                [phi, 0, 1],
                [-phi, 0, -1],
                [-phi, 0, 1],
            ],
            dtype=np.float64,
        )
        pts = raw / np.linalg.norm(raw, axis=1, keepdims=True)
        poly_name = "icosahedron"
    else:
        # Deterministic Fibonacci golden-spiral sphere
        indices = np.arange(n_sites, dtype=np.float64) + 0.5
        z = 1.0 - 2.0 * indices / float(n_sites)
        r = np.sqrt(np.maximum(0.0, 1.0 - z * z))
        golden_angle = math.pi * (3.0 - math.sqrt(5.0))
        theta = golden_angle * indices
        pts = np.stack([r * np.cos(theta), r * np.sin(theta), z], axis=1)
        poly_name = f"geodesic_s2_{n_sites}"

    # Order vertices from north pole to south pole (then azimuth) for low-bandwidth snake MPS
    azimuth = np.arctan2(pts[:, 1], pts[:, 0])
    order = np.lexsort((azimuth, -pts[:, 2]))
    pts = pts[order]

    hull = ConvexHull(pts)
    edge_set: set[tuple[int, int]] = set()
    for simplex in hull.simplices:
        a, b, c = int(simplex[0]), int(simplex[1]), int(simplex[2])
        for u, v in ((a, b), (b, c), (a, c)):
            edge_set.add((min(u, v), max(u, v)))
    edges = sorted(edge_set)
    n_faces = int(len(hull.simplices))
    euler = n_sites - len(edges) + n_faces
    max_span = max((v - u) for u, v in edges)
    return {
        "topology": "s2_horizon",
        "label": f"s2_{poly_name}_N{n_sites}",
        "polyhedron": poly_name,
        "n_sites": int(n_sites),
        "n_edges": len(edges),
        "n_faces": n_faces,
        "edges": edges,
        "snake_max_span": int(max_span),
        "euler_characteristic": int(euler),
    }


def _single_site_entropies_mps(psi: Any) -> list[float]:
    """Compute exact single-site von Neumann entropies S_vN(rho_i) from a quimb MPS."""
    n_sites = psi.L
    p = psi.copy()
    p.normalize()
    entropies: list[float] = []
    for i in range(n_sites):
        p.canonize(i)
        t = p[i]
        phys_ind = p.site_ind(i)
        other_inds = [ix for ix in t.inds if ix != phys_ind]
        arr = t.transpose(phys_ind, *other_inds).data
        mat = arr.reshape(arr.shape[0], -1)
        rho = mat @ mat.conj().T
        entropies.append(von_neumann_entropy_from_rdm(rho))
    return entropies


def _build_2d_graph_mpo_quimb(
    graph: dict[str, Any],
    d: int,
    hx_coeff: float,
    hz_coeff: float,
    kappa_probe: float,
    kappa_bulk: float,
    mpo_max_bond: int = 64,
) -> Any:
    """Build exact compressed quimb MatrixProductOperator for a 2D graph clock-Ising Hamiltonian."""
    import quimb.tensor as qtn

    n_sites = int(graph["n_sites"])
    edges = graph["edges"]
    hx_op, hz_op, zz_diag = make_normalized_zd_operators(d)
    h1 = (hx_coeff * hx_op + hz_coeff * hz_op).astype(np.complex128)
    eye = np.eye(d, dtype=np.complex128)

    # Decompose zz_diag(a, b) = sum_r u_r(a) v_r(b) via SVD (rank <= 2 for Z_d clock)
    u_svd, s_svd, vh_svd = np.linalg.svd(zz_diag)
    keep = s_svd > 1e-12
    u_vecs = u_svd[:, keep] * np.sqrt(s_svd[keep])[None, :]
    v_vecs = vh_svd[keep, :] * np.sqrt(s_svd[keep])[:, None]
    rank_zz = int(np.sum(keep))

    def _product_mpo(site_ops: dict[int, np.ndarray], scale: float = 1.0) -> Any:
        arrays: list[np.ndarray] = []
        for i in range(n_sites):
            op = site_ops.get(i, eye)
            if i == 0:
                op = scale * op
            if i == 0:
                arrays.append(op[None, :, :])  # (bond_r=1, d, d) -> wait quimb shape
            elif i == n_sites - 1:
                arrays.append(op[None, :, :])
            else:
                arrays.append(op[None, None, :, :])
        # Standard quimb MPO array shapes:
        # site 0: (bond_r, p_up, p_dn), middle: (bond_l, bond_r, p_up, p_dn), last: (bond_l, p_up, p_dn)
        return qtn.MatrixProductOperator(arrays, shape="lrud")

    mpo_total = None
    # 1-site terms
    for i in range(n_sites):
        term = _product_mpo({i: h1}, scale=1.0)
        mpo_total = term if mpo_total is None else (mpo_total + term)
    mpo_total.compress(max_bond=mpo_max_bond, cutoff=1e-12)

    # 2-site graph edge terms
    for u, v in edges:
        kappa = kappa_probe if (u == 0 or v == 0) else kappa_bulk
        for r in range(rank_zz):
            op_u = np.diag(u_vecs[:, r].astype(np.complex128))
            op_v = np.diag(v_vecs[r, :].astype(np.complex128))
            term = _product_mpo({u: op_u, v: op_v}, scale=kappa)
            mpo_total = mpo_total + term
        if mpo_total.max_bond() > mpo_max_bond:
            mpo_total.compress(max_bond=mpo_max_bond, cutoff=1e-12)

    mpo_total.compress(max_bond=mpo_max_bond, cutoff=1e-12)
    return mpo_total


def run_2d_snake_mps_quimb(
    graph: dict[str, Any],
    d: int,
    chi: int = 64,
    t_final: float = 1.20,
    dt: float = 0.05,
    hx_coeff: float = 1.05,
    hz_coeff: float = 0.50,
    kappa_probe: float = 0.85,
    kappa_bulk: float = 1.00,
    run_dmrg: bool = True,
    dmrg_max_sweeps: int = 4,
) -> dict[str, Any]:
    """Part 2A Solver 1: Snake-MPS swap+split 2D Trotter quench + optional DMRG2 ground-state audit."""
    import quimb.tensor as qtn

    t0 = time.perf_counter()
    n_sites = int(graph["n_sites"])
    edges = graph["edges"]
    hx_op, hz_op, zz_diag = make_normalized_zd_operators(d)
    h1 = (hx_coeff * hx_op + hz_coeff * hz_op).astype(np.complex128)
    phi = zero_energy_initial_site_state(d)

    # 2nd-order Suzuki-Trotter gates
    n_steps = max(1, int(round(t_final / dt)))
    dt_actual = t_final / float(n_steps)
    u1_half = expm(-0.5j * dt_actual * h1)
    u2_probe = np.diag(np.exp(-1.0j * dt_actual * kappa_probe * zz_diag.reshape(-1))).reshape(
        d, d, d, d
    )
    u2_bulk = np.diag(np.exp(-1.0j * dt_actual * kappa_bulk * zz_diag.reshape(-1))).reshape(
        d, d, d, d
    )

    psi = qtn.MPS_product_state([phi.copy() for _ in range(n_sites)])
    for _ in range(n_steps):
        for i in range(n_sites):
            psi.gate_(u1_half, i, contract=True)
        for u, v in edges:
            gate = u2_probe if (u == 0 or v == 0) else u2_bulk
            psi.gate_(
                gate,
                (u, v),
                contract="swap+split",
                max_bond=chi,
                cutoff=1e-10,
            )
        for i in range(n_sites):
            psi.gate_(u1_half, i, contract=True)

    norm_before = float(psi.norm())
    max_bond_reached = int(psi.max_bond())
    entropies = _single_site_entropies_mps(psi)
    n_env = n_sites - 1
    s_env_loc = float(sum(entropies[1:]))
    theta_dyn = 1.0 / s_env_loc if s_env_loc > 1e-15 else float("inf")
    mean_s_over_lnd = float(np.mean(entropies[1:])) / math.log(float(d))

    dmrg_result: dict[str, Any] | None = None
    if run_dmrg:
        t_dmrg = time.perf_counter()
        mpo = _build_2d_graph_mpo_quimb(
            graph=graph,
            d=d,
            hx_coeff=hx_coeff,
            hz_coeff=hz_coeff,
            kappa_probe=kappa_probe,
            kappa_bulk=kappa_bulk,
            mpo_max_bond=min(64, max(16, chi)),
        )
        bond_schedule = sorted(set([min(16, chi), min(64, chi), chi]))
        dmrg = qtn.DMRG2(mpo, bond_dims=bond_schedule, cutoffs=1e-10)
        converged = bool(dmrg.solve(max_sweeps=dmrg_max_sweeps, tol=1e-6, verbosity=0))
        gs_entropies = _single_site_entropies_mps(dmrg.state)
        gs_s_env = float(sum(gs_entropies[1:]))
        dmrg_result = {
            "energy": float(np.real(dmrg.energy)),
            "converged": converged,
            "max_bond_reached": int(dmrg.state.max_bond()),
            "gs_S_E_loc": gs_s_env,
            "gs_theta_dyn": (1.0 / gs_s_env) if gs_s_env > 1e-15 else float("inf"),
            "wall_time_sec": round(time.perf_counter() - t_dmrg, 3),
        }

    wall_sec = time.perf_counter() - t0
    return {
        "solver": "quimb_2d_snake_mps",
        "topology": graph["topology"],
        "label": graph["label"],
        "d": int(d),
        "N": n_sites,
        "N_E": n_env,
        "n_edges": int(graph["n_edges"]),
        "chi": int(chi),
        "max_bond_reached": max_bond_reached,
        "t_final": float(t_final),
        "dt": float(dt_actual),
        "n_steps": int(n_steps),
        "norm_before_renorm": norm_before,
        "norm_drift": abs(norm_before - 1.0),
        "probe_entropy": float(entropies[0]),
        "site_entropies": [round(float(s), 8) for s in entropies],
        "S_E_loc": s_env_loc,
        "mean_bath_entropy_over_ln_d": mean_s_over_lnd,
        "theta_dyn": float(theta_dyn),
        "theta_re_exact": theta_re_exact(d**n_env),
        "dmrg2_crosscheck": dmrg_result,
        "wall_time_sec": round(wall_sec, 3),
    }


def run_2d_netket_nqs(
    graph: dict[str, Any],
    d: int,
    alpha: int = 2,
    n_samples: int = 512,
    n_iter: int = 50,
    lr: float = 0.02,
    hx_coeff: float = 1.05,
    hz_coeff: float = 0.50,
    kappa_probe: float = 0.85,
    kappa_bulk: float = 1.00,
    seed: int = 42,
) -> dict[str, Any]:
    """Part 2A Solver 2: NetKet Neural Quantum State (RBM on JAX/TPU) variational cross-check.

    Computes the variational ground-state energy E_NQS on the exact same 2D graph Hamiltonian
    and extracts single-site RDMs rho_i via local operator expectations (scales to N=24+ on TPU).
    """
    import netket as nk
    import optax

    t0 = time.perf_counter()
    n_sites = int(graph["n_sites"])
    edges = graph["edges"]
    hx_op, hz_op, zz_diag = make_normalized_zd_operators(d)
    h1 = (hx_coeff * hx_op + hz_coeff * hz_op).astype(np.complex64)
    zz_mat = np.diag(zz_diag.reshape(-1)).astype(np.complex64)

    hi = nk.hilbert.Fock(n_max=d - 1, N=n_sites)
    ha = nk.operator.LocalOperator(hi, dtype=np.complex64)
    for i in range(n_sites):
        ha += nk.operator.LocalOperator(hi, h1, [i], dtype=np.complex64)
    for u, v in edges:
        kappa = kappa_probe if (u == 0 or v == 0) else kappa_bulk
        ha += nk.operator.LocalOperator(hi, kappa * zz_mat, [u, v], dtype=np.complex64)

    ma = nk.models.RBM(alpha=alpha, param_dtype=jnp.complex64)
    sa = nk.sampler.MetropolisLocal(hi, n_chains_per_rank=16)
    vs = nk.vqs.MCState(sa, ma, n_samples=n_samples, seed=seed)
    opt = optax.adam(learning_rate=lr)
    gs = nk.driver.VMC(ha, opt, variational_state=vs)
    gs.run(n_iter=n_iter, show_progress=False)

    e_stats = vs.expect(ha)
    e_mean = float(np.real(e_stats.mean))
    e_err = float(np.real(e_stats.error_of_mean))

    # Extract single-site RDMs rho_i via Hermitian basis expectations (O(N * d^2) local operators)
    site_entropies: list[float] = []
    for i in range(n_sites):
        rho = np.zeros((d, d), dtype=np.complex128)
        for a in range(d):
            proj = np.zeros((d, d), dtype=np.complex64)
            proj[a, a] = 1.0
            op = nk.operator.LocalOperator(hi, proj, [i], dtype=np.complex64)
            rho[a, a] = float(np.real(vs.expect(op).mean))
            for b in range(a + 1, d):
                sym = np.zeros((d, d), dtype=np.complex64)
                sym[a, b] = 1.0
                sym[b, a] = 1.0
                asym = np.zeros((d, d), dtype=np.complex64)
                asym[a, b] = -1.0j
                asym[b, a] = 1.0j
                re_val = 0.5 * float(
                    np.real(
                        vs.expect(
                            nk.operator.LocalOperator(hi, sym, [i], dtype=np.complex64)
                        ).mean
                    )
                )
                im_val = 0.5 * float(
                    np.real(
                        vs.expect(
                            nk.operator.LocalOperator(hi, asym, [i], dtype=np.complex64)
                        ).mean
                    )
                )
                rho[a, b] = re_val + 1.0j * im_val
                rho[b, a] = re_val - 1.0j * im_val
        site_entropies.append(von_neumann_entropy_from_rdm(rho))

    n_env = n_sites - 1
    s_env_loc = float(sum(site_entropies[1:]))
    theta_nqs = 1.0 / s_env_loc if s_env_loc > 1e-15 else float("inf")
    wall_sec = time.perf_counter() - t0
    return {
        "solver": "netket_rbm_vmc",
        "topology": graph["topology"],
        "label": graph["label"],
        "d": int(d),
        "N": n_sites,
        "N_E": n_env,
        "alpha": int(alpha),
        "n_samples": int(n_samples),
        "n_iter": int(n_iter),
        "energy_mean": e_mean,
        "energy_error": e_err,
        "probe_entropy": float(site_entropies[0]),
        "site_entropies": [round(float(s), 8) for s in site_entropies],
        "S_E_loc": s_env_loc,
        "theta_nqs": float(theta_nqs),
        "wall_time_sec": round(wall_sec, 3),
    }


# ---------------------------------------------------------------------------
# 4. Part 2B: All-to-All SYK-Type su(d) Fast-Scrambling jax.vmap Ensemble
# ---------------------------------------------------------------------------


def _apply_1site_jax(
    state_flat: jax.Array, op: jax.Array, left: int, d: int, right: int
) -> jax.Array:
    s_view = state_flat.reshape((left, d, right))
    return jnp.einsum("ab,lbr->lar", op, s_view).reshape(-1)


def _build_syk_compiled_kernel(n_sites: int, d: int, n_steps: int) -> Any:
    """Build & cache static-shape jax.jit + jax.vmap SYK-type su(d) fast-scrambling RK4 kernel.

    Algebraic O(N) factorization of all-to-all 2-body couplings:
        sum_{i < j} J_{ij} T_i T_j |psi> = 0.5 * sum_i T_i ( sum_j J_{ij} (T_j |psi>) )
    where J_{ij} = J_{ji}, J_{ii} = 0. Avoids O(N^2) tensor contractions and never materializes
    a d^N x d^N Hamiltonian matrix.
    """
    cache_key = (int(n_sites), int(d), int(n_steps))
    if cache_key in _SYK_KERNEL_CACHE:
        return _SYK_KERNEL_CACHE[cache_key]

    hx_np, hz_np, _ = make_normalized_zd_operators(d)
    hx_j = jnp.asarray(hx_np, dtype=jnp.complex64)
    hz_j = jnp.asarray(hz_np, dtype=jnp.complex64)
    hz_diag_j = jnp.asarray(np.real(np.diag(hz_np)), dtype=jnp.float32)

    phi_np = zero_energy_initial_site_state(d)
    phi_j = jnp.asarray(phi_np, dtype=jnp.complex64)
    psi0 = phi_j
    for _ in range(n_sites - 1):
        psi0 = (psi0[:, None] * phi_j[None, :]).reshape(-1)

    dims_lr = [(d**i, d ** (n_sites - 1 - i)) for i in range(n_sites)]
    inv_sqrt_n = jnp.asarray(1.0 / math.sqrt(float(n_sites)), dtype=jnp.float32)

    def _single_realization(
        j_x: jax.Array,
        j_z: jax.Array,
        h_x: jax.Array,
        h_z: jax.Array,
        dt: jax.Array,
    ) -> tuple[jax.Array, jax.Array, jax.Array]:
        def apply_h(psi: jax.Array) -> jax.Array:
            # 1-body disordered fields + factorized all-to-all 2-body terms
            ux_list = [
                _apply_1site_jax(psi, hx_j, left, d, right) for (left, right) in dims_lr
            ]
            uz_list = [
                (psi.reshape((left, d, right)) * hz_diag_j[None, :, None]).reshape(-1)
                for (left, right) in dims_lr
            ]
            ux_stack = jnp.stack(ux_list, axis=0)  # (N, D)
            uz_stack = jnp.stack(uz_list, axis=0)  # (N, D)

            # Local 1-body contribution
            out = jnp.tensordot(h_x.astype(jnp.complex64), ux_stack, axes=([0], [0]))
            out = out + jnp.tensordot(h_z.astype(jnp.complex64), uz_stack, axes=([0], [0]))

            # All-to-all 2-body contribution (0.5 * sum_i T_i sum_j J_{ij} u_j)
            wx_stack = jnp.matmul((0.5 * inv_sqrt_n * j_x).astype(jnp.complex64), ux_stack)
            wz_stack = jnp.matmul((0.5 * inv_sqrt_n * j_z).astype(jnp.complex64), uz_stack)

            for i, (left, right) in enumerate(dims_lr):
                out = out + _apply_1site_jax(wx_stack[i], hx_j, left, d, right)
                out = out + (
                    wz_stack[i].reshape((left, d, right)) * hz_diag_j[None, :, None]
                ).reshape(-1)
            return out

        def rk4_step(_idx: int, psi: jax.Array) -> jax.Array:
            k1 = -1.0j * apply_h(psi)
            k2 = -1.0j * apply_h(psi + 0.5 * dt * k1)
            k3 = -1.0j * apply_h(psi + 0.5 * dt * k2)
            k4 = -1.0j * apply_h(psi + dt * k3)
            return psi + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

        psi_final = jax.lax.fori_loop(0, n_steps, rk4_step, psi0)
        norm_val = jnp.linalg.norm(psi_final)
        psi_normed = psi_final / norm_val

        # Exact single-site von Neumann entropies
        entropies = []
        for left, right in dims_lr:
            s_view = psi_normed.reshape((left, d, right))
            rho = jnp.einsum("lar,lbr->ab", s_view, jnp.conj(s_view))
            rho_h = 0.5 * (rho + jnp.conj(rho.T))
            evals = jnp.linalg.eigvalsh(rho_h)
            evals = jnp.clip(jnp.real(evals), 1e-12, 1.0)
            evals = evals / jnp.sum(evals)
            entropies.append(-jnp.sum(evals * jnp.log(evals)))
        ent_vec = jnp.stack(entropies, axis=0)
        return ent_vec, norm_val, psi_normed

    vmapped = jax.vmap(_single_realization, in_axes=(0, 0, 0, 0, None))

    @jax.jit
    def compiled_batch(
        j_x_b: jax.Array,
        j_z_b: jax.Array,
        h_x_b: jax.Array,
        h_z_b: jax.Array,
        dt: jax.Array,
    ) -> tuple[jax.Array, jax.Array]:
        _SYK_COMPILE_COUNT[cache_key] = _SYK_COMPILE_COUNT.get(cache_key, 0) + 1
        ent_b, norm_b, _ = vmapped(j_x_b, j_z_b, h_x_b, h_z_b, dt)
        return ent_b, norm_b

    _SYK_KERNEL_CACHE[cache_key] = compiled_batch
    return compiled_batch


def get_syk_compile_count(n_sites: int, d: int, n_steps: int) -> int:
    """Return number of times the static-shape SYK kernel was traced/compiled."""
    return int(_SYK_COMPILE_COUNT.get((int(n_sites), int(d), int(n_steps)), 0))


def _sample_syk_disorder_batch(
    rng: np.random.Generator,
    batch_size: int,
    n_sites: int,
    j_scale: float,
    h_scale: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Sample symmetric zero-diagonal all-to-all Gaussian SYK couplings and local fields."""
    raw_x = rng.normal(0.0, j_scale, size=(batch_size, n_sites, n_sites)).astype(np.float32)
    raw_z = rng.normal(0.0, j_scale, size=(batch_size, n_sites, n_sites)).astype(np.float32)
    triu_idx = np.triu_indices(n_sites, k=1)
    j_x = np.zeros((batch_size, n_sites, n_sites), dtype=np.float32)
    j_z = np.zeros((batch_size, n_sites, n_sites), dtype=np.float32)
    j_x[:, triu_idx[0], triu_idx[1]] = raw_x[:, triu_idx[0], triu_idx[1]]
    j_x[:, triu_idx[1], triu_idx[0]] = raw_x[:, triu_idx[0], triu_idx[1]]
    j_z[:, triu_idx[0], triu_idx[1]] = raw_z[:, triu_idx[0], triu_idx[1]]
    j_z[:, triu_idx[1], triu_idx[0]] = raw_z[:, triu_idx[0], triu_idx[1]]
    h_x = rng.normal(0.0, h_scale, size=(batch_size, n_sites)).astype(np.float32)
    h_z = rng.normal(0.0, h_scale, size=(batch_size, n_sites)).astype(np.float32)
    return j_x, j_z, h_x, h_z


def run_syk_scrambling_ensemble(
    d: int,
    n_sites: int,
    n_samples: int = 32,
    batch_size: int = 16,
    t_final: float = 2.00,
    dt: float = 0.05,
    j_scale: float = 1.00,
    h_scale: float = 0.50,
    seed: int = 137,
) -> dict[str, Any]:
    """Part 2B: Disorder-averaged all-to-all SYK-type su(d) fast-scrambling ensemble via jax.vmap."""
    t0 = time.perf_counter()
    n_steps = max(1, int(round(t_final / dt)))
    dt_actual = t_final / float(n_steps)
    dt_j = jnp.asarray(dt_actual, dtype=jnp.float32)

    kernel = _build_syk_compiled_kernel(n_sites=n_sites, d=d, n_steps=n_steps)
    rng = np.random.default_rng(seed + 1000 * d + n_sites)

    eff_batch = max(1, min(batch_size, n_samples))
    n_batches = math.ceil(n_samples / eff_batch)

    all_entropies: list[np.ndarray] = []
    all_norms: list[np.ndarray] = []
    remaining = n_samples
    for _ in range(n_batches):
        # Always pass static eff_batch shape to guarantee ZERO XLA recompilation
        j_x, j_z, h_x, h_z = _sample_syk_disorder_batch(
            rng, eff_batch, n_sites, j_scale, h_scale
        )
        ent_b, norm_b = kernel(
            jnp.asarray(j_x),
            jnp.asarray(j_z),
            jnp.asarray(h_x),
            jnp.asarray(h_z),
            dt_j,
        )
        ent_np = np.asarray(ent_b)
        norm_np = np.asarray(norm_b)
        take = min(eff_batch, remaining)
        all_entropies.append(ent_np[:take])
        all_norms.append(norm_np[:take])
        remaining -= take

    ent_mat = np.concatenate(all_entropies, axis=0)  # (n_samples, n_sites)
    norm_vec = np.concatenate(all_norms, axis=0)

    n_env = n_sites - 1
    s_env_samples = np.sum(ent_mat[:, 1:], axis=1)
    theta_samples = 1.0 / np.maximum(s_env_samples, 1e-12)
    mean_s_over_lnd_samples = np.mean(ent_mat[:, 1:], axis=1) / math.log(float(d))

    theta_mean = float(np.mean(theta_samples))
    theta_sem = float(np.std(theta_samples, ddof=1) / math.sqrt(max(1, n_samples))) if n_samples > 1 else 0.0
    s_env_mean = float(np.mean(s_env_samples))
    max_norm_drift = float(np.max(np.abs(norm_vec - 1.0)))

    wall_sec = time.perf_counter() - t0
    return {
        "solver": "jax_vmap_syk_all_to_all_rk4",
        "d": int(d),
        "N": int(n_sites),
        "N_E": int(n_env),
        "hilbert_dim": int(d**n_sites),
        "n_samples": int(n_samples),
        "batch_size": int(eff_batch),
        "t_final": float(t_final),
        "dt": float(dt_actual),
        "n_steps": int(n_steps),
        "j_scale": float(j_scale),
        "h_scale": float(h_scale),
        "S_E_loc_mean": s_env_mean,
        "mean_bath_entropy_over_ln_d": float(np.mean(mean_s_over_lnd_samples)),
        "theta_dyn_mean": theta_mean,
        "theta_dyn_sem": theta_sem,
        "theta_re_exact": theta_re_exact(d**n_env),
        "max_norm_drift": max_norm_drift,
        "compile_count": get_syk_compile_count(n_sites, d, n_steps),
        "wall_time_sec": round(wall_sec, 3),
    }


# ---------------------------------------------------------------------------
# 5. Exact N=1, 2 Analytical & ED Cross-Checks (Gate-A Mandatory Verification)
# ---------------------------------------------------------------------------


def exact_n1_n2_universality_crosscheck() -> dict[str, Any]:
    """Exact N=1, 2 analytical & matrix-exponential ED cross-checks for ln(2)/ln(3) & ln(2)/ln(5)."""
    # 1. N=1 maximally mixed rho = I_d / d & N=2 generalized Bell state |Phi_d^+>
    n1_thetas: dict[int, float] = {}
    n2_bell_thetas: dict[int, float] = {}
    n2_ed_vs_jax_fidelities: dict[int, float] = {}

    for d in (2, 3, 5):
        rho_max = np.eye(d, dtype=np.complex128) / float(d)
        s1 = von_neumann_entropy_from_rdm(rho_max)
        n1_thetas[d] = 1.0 / s1

        # N=2 generalized Bell state |Phi_d^+> = (1/sqrt(d)) sum_m |m, m>
        bell = np.zeros((d, d), dtype=np.complex128)
        for m in range(d):
            bell[m, m] = 1.0 / math.sqrt(float(d))
        rho_e = bell.conj().T @ bell
        s2 = von_neumann_entropy_from_rdm(rho_e)
        n2_bell_thetas[d] = 1.0 / s2

        # N=2 dynamical ED (scipy.linalg.expm) vs matrix-free JAX SYK RK4 kernel
        hx_op, hz_op, _ = make_normalized_zd_operators(d)
        eye = np.eye(d, dtype=np.complex128)
        j_x_val, j_z_val = 0.75, -0.45
        h_x0, h_x1 = 0.30, -0.20
        h_z0, h_z1 = -0.15, 0.25
        inv_sqrt2 = 1.0 / math.sqrt(2.0)
        h_mat = (
            inv_sqrt2 * j_x_val * np.kron(hx_op, hx_op)
            + inv_sqrt2 * j_z_val * np.kron(hz_op, hz_op)
            + h_x0 * np.kron(hx_op, eye)
            + h_x1 * np.kron(eye, hx_op)
            + h_z0 * np.kron(hz_op, eye)
            + h_z1 * np.kron(eye, hz_op)
        )
        phi = zero_energy_initial_site_state(d)
        psi0 = np.kron(phi, phi)
        t_test = 0.80
        n_steps = 40
        psi_ed = expm(-1.0j * t_test * h_mat) @ psi0
        rho_ed = np.einsum("ab,ac->bc", psi_ed.reshape(d, d), psi_ed.reshape(d, d).conj())
        s_ed = von_neumann_entropy_from_rdm(rho_ed)

        kernel = _build_syk_compiled_kernel(n_sites=2, d=d, n_steps=n_steps)
        j_x_arr = np.array([[[0.0, j_x_val], [j_x_val, 0.0]]], dtype=np.float32)
        j_z_arr = np.array([[[0.0, j_z_val], [j_z_val, 0.0]]], dtype=np.float32)
        h_x_arr = np.array([[h_x0, h_x1]], dtype=np.float32)
        h_z_arr = np.array([[h_z0, h_z1]], dtype=np.float32)
        ent_b, _ = kernel(
            jnp.asarray(j_x_arr),
            jnp.asarray(j_z_arr),
            jnp.asarray(h_x_arr),
            jnp.asarray(h_z_arr),
            jnp.asarray(t_test / n_steps, dtype=jnp.float32),
        )
        s_jax = float(np.asarray(ent_b)[0, 1])
        n2_ed_vs_jax_fidelities[d] = abs(s_jax - s_ed)

    return {
        "n1_d3_over_d2": evaluate_universality_ratio(n1_thetas[3], n1_thetas[2], d=3, tol=1e-6),
        "n1_d5_over_d2": evaluate_universality_ratio(n1_thetas[5], n1_thetas[2], d=5, tol=1e-6),
        "n2_bell_d3_over_d2": evaluate_universality_ratio(
            n2_bell_thetas[3], n2_bell_thetas[2], d=3, tol=1e-6
        ),
        "n2_bell_d5_over_d2": evaluate_universality_ratio(
            n2_bell_thetas[5], n2_bell_thetas[2], d=5, tol=1e-6
        ),
        "n2_ed_vs_jax_entropy_abs_err": n2_ed_vs_jax_fidelities,
    }


# ---------------------------------------------------------------------------
# 6. Pre-Flight Micro-Benchmark & Full Checkpoint-Resumable Sweep Orchestrator
# ---------------------------------------------------------------------------


def run_preflight_microbenchmark() -> dict[str, Any]:
    """Run a ~5-10s warmup + timed micro-benchmark and estimate TPU v6e-1 wall-clock & CU cost."""
    hw = configure_tpu_precision()
    # Warmup JIT compilation
    _ = run_syk_scrambling_ensemble(
        d=2, n_sites=8, n_samples=8, batch_size=8, t_final=0.5, dt=0.05, seed=1
    )
    t0 = time.perf_counter()
    syk_bench = run_syk_scrambling_ensemble(
        d=2, n_sites=8, n_samples=16, batch_size=8, t_final=1.0, dt=0.05, seed=2
    )
    t_syk = time.perf_counter() - t0

    g_s2 = build_s2_horizon_graph(6)
    t1 = time.perf_counter()
    mps_bench = run_2d_snake_mps_quimb(
        g_s2, d=2, chi=32, t_final=0.5, dt=0.05, run_dmrg=False
    )
    t_mps = time.perf_counter() - t1

    # Conservative full TPU v6e-1 sweep projection (2A Torus+S^2 N=12..24 + 2B SYK N=8..14 / 6..10)
    scale_factor = 1.0 if hw["is_tpu"] else 4.0
    est_hours = max(0.35, min(6.5, (0.85 * t_syk + 0.45 * t_mps) * scale_factor))
    est_cu = est_hours * TPU_V6E_CU_PER_HOUR

    return {
        "hardware": hw,
        "syk_d2_n8_16samples_sec": round(t_syk, 3),
        "mps_s2_n6_chi32_sec": round(t_mps, 3),
        "syk_max_norm_drift": syk_bench["max_norm_drift"],
        "mps_norm_drift": mps_bench["norm_drift"],
        "estimated_full_tpu_wall_hours": round(est_hours, 2),
        "estimated_full_tpu_cu": round(est_cu, 2),
        "tpu_v6e_cu_rate_per_hour": TPU_V6E_CU_PER_HOUR,
    }


def run_full_tpu2_sweep(
    ckpt_path: str | Path,
    mode: str = "tpu",
) -> dict[str, Any]:
    """Execute full checkpoint-resumable Wave 4 TPU-2 sweep (Part 2A + Part 2B).

    Modes:
      - mode="gate_a": Fast local RTX 3070 verification (Torus 2x3, S^2 N=6, SYK N=4..6).
      - mode="tpu":    Full Colab TPU v6e-1 production sweep:
                       * Part 2A: Torus (3x4, 4x4, 4x5, 4x6) & S^2 (12, 16, 20, 24),
                         quimb snake-MPS chi in (256, 512, 1024) + NetKet NQS cross-check.
                       * Part 2B: All-to-all SYK su(d) ensemble:
                         N in (8, 10, 12, 14) for d=2, 3; N in (6, 8, 10) for d=5.
    """
    configure_tpu_precision()
    ckpt = load_checkpoint(ckpt_path)

    # Step 0: Exact N=1, 2 analytical & ED cross-check
    if not step_is_completed(ckpt, "exact_n1_n2_crosscheck"):
        res0 = exact_n1_n2_universality_crosscheck()
        ckpt = record_completed_step(ckpt_path, ckpt, "exact_n1_n2_crosscheck", res0)

    if mode == "gate_a":
        graphs_2a = [build_2d_torus_graph(2, 3), build_s2_horizon_graph(6)]
        chis_2a = [16, 32]
        dims_2a = [2, 3]
        nqs_n_iter = 20
        nqs_n_samples = 128
        syk_schedule: list[tuple[int, int, int, int]] = [
            # (d, N, n_samples, batch_size)
            (2, 4, 8, 4),
            (3, 4, 8, 4),
            (5, 4, 4, 4),
            (2, 6, 8, 4),
            (3, 6, 4, 4),
        ]
        t_final_2a, t_final_2b = 0.60, 0.80
    elif mode == "tpu":
        graphs_2a = [
            build_2d_torus_graph(3, 4),  # N=12
            build_s2_horizon_graph(12),  # N=12 icosahedron
            build_2d_torus_graph(4, 4),  # N=16
            build_s2_horizon_graph(16),  # N=16 geodesic S^2
            build_2d_torus_graph(4, 5),  # N=20
            build_s2_horizon_graph(20),  # N=20 geodesic S^2
            build_2d_torus_graph(4, 6),  # N=24
            build_s2_horizon_graph(24),  # N=24 geodesic S^2
        ]
        chis_2a = [256, 512, 1024]
        dims_2a = [2, 3]
        nqs_n_iter = 120
        nqs_n_samples = 1024
        syk_schedule = [
            (2, 8, 64, 32),
            (3, 8, 64, 16),
            (5, 6, 32, 16),
            (2, 6, 64, 32),
            (2, 10, 64, 32),
            (3, 10, 32, 8),
            (5, 8, 16, 4),
            (2, 12, 32, 16),
            (3, 12, 16, 4),
            (5, 10, 8, 1),
            (2, 14, 32, 8),
            (3, 14, 8, 1),
        ]
        t_final_2a, t_final_2b = 1.40, 2.00
    else:
        raise ValueError(f"Unknown mode={mode!r}; expected 'gate_a' or 'tpu'")

    # --- Part 2A: 2D Horizon Lattice (Torus & S^2) ---
    for graph in graphs_2a:
        label = graph["label"]
        for d in dims_2a:
            for chi in chis_2a:
                step_key = f"part2a_mps_{label}_d{d}_chi{chi}"
                if not step_is_completed(ckpt, step_key):
                    res = run_2d_snake_mps_quimb(
                        graph=graph,
                        d=d,
                        chi=chi,
                        t_final=t_final_2a,
                        dt=0.05,
                        run_dmrg=(chi == chis_2a[0]),
                    )
                    ckpt = record_completed_step(ckpt_path, ckpt, step_key, res)
                    gc.collect()

            # NetKet NQS variational cross-check for each (graph, d)
            nqs_key = f"part2a_nqs_{label}_d{d}"
            if not step_is_completed(ckpt, nqs_key):
                res_nqs = run_2d_netket_nqs(
                    graph=graph,
                    d=d,
                    alpha=2,
                    n_samples=nqs_n_samples,
                    n_iter=nqs_n_iter,
                )
                ckpt = record_completed_step(ckpt_path, ckpt, nqs_key, res_nqs)
                gc.collect()

    # --- Part 2B: All-to-All SYK-Type su(d) Fast-Scrambling Ensemble ---
    for d, n_sites, n_samples, batch_size in syk_schedule:
        step_key = f"part2b_syk_d{d}_N{n_sites}"
        if not step_is_completed(ckpt, step_key):
            res_syk = run_syk_scrambling_ensemble(
                d=d,
                n_sites=n_sites,
                n_samples=n_samples,
                batch_size=batch_size,
                t_final=t_final_2b,
                dt=0.05,
            )
            ckpt = record_completed_step(ckpt_path, ckpt, step_key, res_syk)
            gc.collect()

    # --- Compute Pre-Registered Universality Summary (Zero Post-Hoc Parameters) ---
    summary: dict[str, Any] = {"part2a_2d_horizon": {}, "part2b_syk_scrambling": {}}
    steps = ckpt.get("completed_steps", {})
    chi_max = chis_2a[-1]
    for graph in graphs_2a:
        label = graph["label"]
        k2 = f"part2a_mps_{label}_d2_chi{chi_max}"
        k3 = f"part2a_mps_{label}_d3_chi{chi_max}"
        if k2 in steps and k3 in steps:
            summary["part2a_2d_horizon"][f"{label}_chi{chi_max}_d3_over_d2"] = (
                evaluate_universality_ratio(
                    steps[k3]["theta_dyn"], steps[k2]["theta_dyn"], d=3
                )
            )

    syk_ns = sorted({n for _, n, _, _ in syk_schedule})
    for n_sites in syk_ns:
        k2 = f"part2b_syk_d2_N{n_sites}"
        for d_cmp in (3, 5):
            kd = f"part2b_syk_d{d_cmp}_N{n_sites}"
            if k2 in steps and kd in steps:
                summary["part2b_syk_scrambling"][f"syk_N{n_sites}_d{d_cmp}_over_d2"] = (
                    evaluate_universality_ratio(
                        steps[kd]["theta_dyn_mean"],
                        steps[k2]["theta_dyn_mean"],
                        d=d_cmp,
                    )
                )

    ckpt["universality_summary"] = summary
    save_checkpoint_atomic(ckpt_path, ckpt)
    return ckpt
