"""TPU v6e-1 JAX Kernels for Experiment TPU-1:
p = 5 Ququint (su(5)) CP^4 Luders Partial-Observation Ladder & Barren Plateau Scaling.

Precision & XLA Guarantees:
- Enforces `jax.config.update("jax_default_matmul_precision", "highest")` at import
  so TPU v6e MXUs run full IEEE fp32 multi-pass matrix multiplies (~1e-7 accuracy).
- Every `jax.jit` kernel uses static structural arguments (`static_argnums`) and
  fixed-shape tensors so repeated calls incur zero XLA recompilations.
- Provides atomic JSON checkpointing and skip-completed-step resume helpers for
  isolated Tab 1 Google Drive persistence.
"""

from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import Any, Callable

import jax

# Mandatory TPU v6e IEEE fp32 MXU precision enforcement
jax.config.update("jax_default_matmul_precision", "highest")

import jax.numpy as jnp
import numpy as np

QUQUINT_DIM: int = 5
SU5_NUM_GENERATORS: int = QUQUINT_DIM * QUQUINT_DIM - 1  # 24
CP4_MAX_DIM: int = QUQUINT_DIM - 1  # 4


def configure_jax_precision(precision: str = "highest") -> dict[str, Any]:
    """Configure JAX matmul precision and return runtime device diagnostics."""
    jax.config.update("jax_default_matmul_precision", precision)
    devices = jax.devices()
    return {
        "jax_version": jax.__version__,
        "matmul_precision": jax.config.jax_default_matmul_precision,
        "backend": jax.default_backend(),
        "device_count": len(devices),
        "devices": [str(d) for d in devices],
    }


# =============================================================================
# Atomic JSON Checkpoint Save & Skip-Completed-Step Resume Helpers
# =============================================================================


def _to_jsonable(obj: Any) -> Any:
    """Recursively convert JAX/NumPy scalars and arrays to pure JSON types."""
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_jsonable(v) for v in obj]
    if isinstance(obj, (np.ndarray, jax.Array)):
        arr = np.asarray(obj)
        if np.iscomplexobj(arr):
            return {"real": arr.real.tolist(), "imag": arr.imag.tolist()}
        return arr.tolist()
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        return None if (math.isnan(val) or math.isinf(val)) else val
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    return obj


def load_checkpoint(ckpt_path: str | Path) -> dict[str, Any]:
    """Load an existing JSON checkpoint or return a fresh schema."""
    path = Path(ckpt_path)
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("completed_steps", {})
        data.setdefault("results", {})
        data.setdefault("metadata", {})
        return data
    return {
        "experiment": "exp1_ququint_cp4_luders_barren_plateau",
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "completed_steps": {},
        "results": {},
        "metadata": {},
    }


def save_checkpoint_atomic(ckpt_path: str | Path, data: dict[str, Any]) -> None:
    """Atomically persist checkpoint JSON using temp-file + fsync + os.replace."""
    path = Path(ckpt_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f"{path.name}.tmp.{os.getpid()}")
    payload = _to_jsonable(data)
    payload["updated_utc"] = datetime.now(timezone.utc).isoformat()
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)
    if hasattr(os, "sync"):
        try:
            os.sync()
        except OSError:
            pass


def is_step_completed(ckpt: dict[str, Any], step_key: str) -> bool:
    """Return True iff `step_key` is marked completed and present in results."""
    return bool(
        ckpt.get("completed_steps", {}).get(step_key, False)
        and step_key in ckpt.get("results", {})
    )


def run_or_resume_step(
    ckpt_path: str | Path,
    ckpt: dict[str, Any],
    step_key: str,
    fn: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> tuple[Any, bool]:
    """Execute `fn(*args, **kwargs)` unless `step_key` is already checkpointed.

    Returns:
        (step_result, skipped_flag)
    """
    if is_step_completed(ckpt, step_key):
        return ckpt["results"][step_key], True
    t0 = time.perf_counter()
    res = fn(*args, **kwargs)
    elapsed_s = time.perf_counter() - t0
    if isinstance(res, dict):
        res = {**res, "wall_time_s": float(elapsed_s)}
    ckpt["results"][step_key] = _to_jsonable(res)
    ckpt["completed_steps"][step_key] = True
    save_checkpoint_atomic(ckpt_path, ckpt)
    return ckpt["results"][step_key], False


# =============================================================================
# Part 1A: Explicit su(d) Generalized Gell-Mann Basis & f_{abc} / d_{abc} Audit
# =============================================================================


def build_gell_mann_generators(dim: int = QUQUINT_DIM) -> jnp.ndarray:
    """Construct all (dim^2 - 1) traceless Hermitian su(dim) Gell-Mann generators.

    Normalized strictly to Tr(T_a T_b) = 2 delta_{ab}.
    For dim = 5 (su(5)), returns shape (24, 5, 5) complex64 array.
    """
    if dim < 2:
        raise ValueError(f"dim must be >= 2, got {dim}")
    mats: list[np.ndarray] = []

    # 1. Symmetric off-diagonal generators: |j><k| + |k><j| (j < k)
    for j in range(dim):
        for k in range(j + 1, dim):
            m = np.zeros((dim, dim), dtype=np.complex64)
            m[j, k] = 1.0
            m[k, j] = 1.0
            mats.append(m)

    # 2. Antisymmetric off-diagonal generators: -i|j><k| + i|k><j| (j < k)
    for j in range(dim):
        for k in range(j + 1, dim):
            m = np.zeros((dim, dim), dtype=np.complex64)
            m[j, k] = -1.0j
            m[k, j] = 1.0j
            mats.append(m)

    # 3. Diagonal Cartan generators (m = 1 .. dim - 1)
    for m_idx in range(1, dim):
        m = np.zeros((dim, dim), dtype=np.complex64)
        norm = math.sqrt(2.0 / (m_idx * (m_idx + 1)))
        for j in range(m_idx):
            m[j, j] = norm
        m[m_idx, m_idx] = -m_idx * norm
        mats.append(m)

    return jnp.asarray(np.stack(mats, axis=0), dtype=jnp.complex64)


@jax.jit
def compute_structure_tensors(
    generators: jnp.ndarray,
) -> tuple[jnp.ndarray, jnp.ndarray]:
    """Compute antisymmetric f_{abc} and symmetric d_{abc} tensors for su(d).

    Using [T_a, T_b] = 2i f_{abc} T_c and {T_a, T_b} = (4/d) delta_{ab} I + 2 d_{abc} T_c:
        Tr(T_a T_b T_c) = 2 (d_{abc} + i f_{abc})
    so:
        f_{abc} = 0.5 * Im(Tr(T_a T_b T_c))
        d_{abc} = 0.5 * Re(Tr(T_a T_b T_c))
    """
    # triple_tr[a, b, c] = Tr(T_a T_b T_c)
    # T_ab[a, b, i, k] = sum_j T_a[i, j] T_b[j, k]
    ab = jnp.einsum("aij,bjk->abik", generators, generators)
    triple_tr = jnp.einsum("abik,cki->abc", ab, generators)
    f_abc = 0.5 * jnp.imag(triple_tr)
    d_abc = 0.5 * jnp.real(triple_tr)
    return f_abc, d_abc


@jax.jit
def _audit_su_algebra_jit(generators: jnp.ndarray) -> dict[str, jnp.ndarray]:
    """Static-shape JIT verification of su(d) Gell-Mann invariants."""
    n_gen = generators.shape[0]
    dim = generators.shape[1]

    # Hermiticity: max |T_a - T_a^dagger|
    herm_err = jnp.max(jnp.abs(generators - jnp.conj(jnp.swapaxes(generators, -1, -2))))
    # Tracelessness: max |Tr(T_a)|
    traces = jnp.einsum("aii->a", generators)
    trace_err = jnp.max(jnp.abs(traces))
    # Orthonormality: Tr(T_a T_b) = 2 delta_{ab}
    gram = jnp.einsum("aij,bji->ab", generators, generators)
    ortho_err = jnp.max(jnp.abs(gram - 2.0 * jnp.eye(n_gen, dtype=jnp.complex64)))

    f_abc, d_abc = compute_structure_tensors(generators)

    # Antisymmetry of f_{abc} under swaps (a,b) and (b,c)
    f_antisym_ab = jnp.max(jnp.abs(f_abc + jnp.swapaxes(f_abc, 0, 1)))
    f_antisym_bc = jnp.max(jnp.abs(f_abc + jnp.swapaxes(f_abc, 1, 2)))
    # Symmetry of d_{abc} under swaps (a,b) and (b,c)
    d_sym_ab = jnp.max(jnp.abs(d_abc - jnp.swapaxes(d_abc, 0, 1)))
    d_sym_bc = jnp.max(jnp.abs(d_abc - jnp.swapaxes(d_abc, 1, 2)))

    # Quadratic Casimir contractions:
    # sum f_{abc}^2 = d (d^2 - 1)
    # sum d_{abc}^2 = (d^2 - 4)(d^2 - 1) / d
    f_sq_sum = jnp.sum(f_abc * f_abc)
    d_sq_sum = jnp.sum(d_abc * d_abc)
    f_max = jnp.max(jnp.abs(f_abc))
    d_max = jnp.max(jnp.abs(d_abc))
    f_nnz = jnp.sum(jnp.abs(f_abc) > 1e-5)
    d_nnz = jnp.sum(jnp.abs(d_abc) > 1e-5)

    # Commutator and anticommutator reconstruction errors:
    # [T_a, T_b] - 2i f_{abc} T_c
    ab = jnp.einsum("aij,bjk->abik", generators, generators)
    ba = jnp.swapaxes(ab, 0, 1)
    comm_rhs = 2.0j * jnp.einsum("abc,cij->abij", f_abc, generators)
    comm_err = jnp.max(jnp.abs((ab - ba) - comm_rhs))

    eye_d = jnp.eye(dim, dtype=jnp.complex64)
    delta_ab = jnp.eye(n_gen, dtype=jnp.complex64)
    acomm_rhs = (4.0 / dim) * jnp.einsum("ab,ij->abij", delta_ab, eye_d) + 2.0 * jnp.einsum(
        "abc,cij->abij", d_abc, generators
    )
    acomm_err = jnp.max(jnp.abs((ab + ba) - acomm_rhs))

    return {
        "herm_err": herm_err,
        "trace_err": trace_err,
        "ortho_err": ortho_err,
        "f_antisym_ab": f_antisym_ab,
        "f_antisym_bc": f_antisym_bc,
        "d_sym_ab": d_sym_ab,
        "d_sym_bc": d_sym_bc,
        "f_sq_sum": f_sq_sum,
        "d_sq_sum": d_sq_sum,
        "f_max": f_max,
        "d_max": d_max,
        "f_nnz": f_nnz,
        "d_nnz": d_nnz,
        "comm_err": comm_err,
        "acomm_err": acomm_err,
    }


def run_part1a_su5_algebra_audit() -> dict[str, Any]:
    """Run Part 1A audit for su(5) vs su(2) (and su(3) reference)."""
    results: dict[str, Any] = {}
    for dim in (5, 3, 2):
        gens = build_gell_mann_generators(dim)
        raw = _audit_su_algebra_jit(gens)
        f_sq_exact = float(dim * (dim * dim - 1))
        d_sq_exact = float((dim * dim - 4) * (dim * dim - 1) / dim)
        entry = {k: float(v) if k not in ("f_nnz", "d_nnz") else int(v) for k, v in raw.items()}
        entry.update(
            {
                "dim": dim,
                "num_generators": dim * dim - 1,
                "f_sq_sum_exact": f_sq_exact,
                "f_sq_sum_rel_err": abs(entry["f_sq_sum"] - f_sq_exact) / max(f_sq_exact, 1e-12),
                "d_sq_sum_exact": d_sq_exact,
                "d_sq_sum_abs_err": abs(entry["d_sq_sum"] - d_sq_exact),
                "has_nonvanishing_d_abc": bool(entry["d_max"] > 1e-5),
            }
        )
        results[f"su{dim}"] = entry

    return {
        "part": "1A_su5_gell_mann_algebra_audit",
        "algebras": results,
        "su5_vs_su2_d_abc_contrast": {
            "su5_d_sq_sum": results["su5"]["d_sq_sum"],
            "su2_d_sq_sum": results["su2"]["d_sq_sum"],
            "su5_d_nnz": results["su5"]["d_nnz"],
            "su2_d_nnz": results["su2"]["d_nnz"],
            "verified_su5_nonvanishing_su2_vanishing": bool(
                results["su5"]["has_nonvanishing_d_abc"]
                and not results["su2"]["has_nonvanishing_d_abc"]
            ),
        },
    }


# =============================================================================
# Part 1B: CP^4 -> CP^3 -> CP^2 -> CP^1 -> CP^0 Sequential Luders Ladder
#          & Quantum Darwinism (Statevector + vmap Kraus Trajectories)
# =============================================================================


def build_luders_projector(rank_r: int, dim: int = QUQUINT_DIM) -> jnp.ndarray:
    """Return rank-r orthogonal projector P_r = sum_{k=0}^{r-1} |k><k|."""
    if not (1 <= rank_r <= dim):
        raise ValueError(f"rank_r must be in [1, {dim}], got {rank_r}")
    diag = np.zeros(dim, dtype=np.complex64)
    diag[:rank_r] = 1.0
    return jnp.diag(jnp.asarray(diag, dtype=jnp.complex64))


def build_luders_kraus_set(rank_r: int, dim: int = QUQUINT_DIM) -> jnp.ndarray:
    """Return padded (dim, dim, dim) Kraus operator array for rank-r Luders channel.

    Slot 0: P_r = sum_{k=0}^{r-1} |k><k| (coherent CP^{r-1} subspace).
    Slots 1 .. (dim - r): Q_k = |k><k| for k = r .. dim - 1 (classicalized outcomes).
    Remaining slots: zero matrices (padded to static shape (5, 5, 5) for zero XLA recompile).
    """
    if not (1 <= rank_r <= dim):
        raise ValueError(f"rank_r must be in [1, {dim}], got {rank_r}")
    kraus = np.zeros((dim, dim, dim), dtype=np.complex64)
    for k in range(rank_r):
        kraus[0, k, k] = 1.0
    for idx, k in enumerate(range(rank_r, dim), start=1):
        kraus[idx, k, k] = 1.0
    return jnp.asarray(kraus, dtype=jnp.complex64)


@jax.jit
def apply_luders_channel_rho(rho: jnp.ndarray, kraus: jnp.ndarray) -> jnp.ndarray:
    """Apply non-selective CPTP Luders channel L_r(rho) = sum_m K_m rho K_m^dagger."""
    return jnp.einsum("mij,jk,mlk->il", kraus, rho, jnp.conj(kraus))


@jax.jit
def audit_density_matrix_invariants(rho: jnp.ndarray) -> dict[str, jnp.ndarray]:
    """Check trace = 1, Hermiticity, PSD eigenvalues, and von Neumann entropy."""
    tr = jnp.real(jnp.trace(rho))
    tr_err = jnp.abs(tr - 1.0)
    herm_err = jnp.max(jnp.abs(rho - jnp.conj(rho.T)))
    rho_h = 0.5 * (rho + jnp.conj(rho.T))
    evals = jnp.linalg.eigvalsh(rho_h)
    min_eval = jnp.min(evals)
    clipped = jnp.clip(evals, 0.0, 1.0)
    probs = clipped / jnp.maximum(jnp.sum(clipped), 1e-12)
    entropy = -jnp.sum(jnp.where(probs > 1e-12, probs * jnp.log(jnp.maximum(probs, 1e-12)), 0.0))
    eff_rank = jnp.sum(probs > 1e-6)
    return {
        "trace": tr,
        "trace_err": tr_err,
        "herm_err": herm_err,
        "min_eval": min_eval,
        "entropy": entropy,
        "eff_rank": eff_rank,
    }


@partial(jax.jit, static_argnums=(1,))
def build_ququint_darwinism_state(
    branch_fidelity: jnp.ndarray,
    n_ququints: int,
) -> jnp.ndarray:
    """Construct an N-ququint Quantum Darwinism branching statevector (static shape (5,)*N).

    System S (axis 0) starts in uniform superposition |+>_5 = (1/sqrt(5)) sum_{k=0}^4 |k>.
    Each environment ququint E_j (j = 1 .. N-1) is imperfectly correlated with S:
        |e_k> = sqrt(f) |k> + sqrt((1 - f) / 4) sum_{m != k} |m>
    where `branch_fidelity` f in (0, 1] controls environment record quality.
    Exact f = 1 gives GHZ-5 branching; f = 0.88 gives realistic partial-information
    environment fragments with classic Quantum Darwinism plateau I(S:F_f) ~ f_plateau ln(r).
    """
    f = jnp.clip(branch_fidelity, 0.2, 1.0)
    a = jnp.sqrt(f)
    b = jnp.sqrt(jnp.maximum(1.0 - f, 0.0) / 4.0)
    # Single-env conditional state matrix E[k, m] = <m | e_k> (shape 5x5)
    env_mat = b * jnp.ones((5, 5), dtype=jnp.complex64) + (a - b) * jnp.eye(5, dtype=jnp.complex64)

    # Build sum_{k=0}^4 (1/sqrt(5)) |k>_S |e_k>^{otimes (N-1)} iteratively
    # Start with branch_states[k] = |k> (shape (5, 5))
    # Actually we can accumulate each branch k as outer product of env_mat[k]
    def build_branch(k_idx: int) -> jnp.ndarray:
        vec = env_mat[k_idx]  # (5,)
        state_e = vec
        for _ in range(n_ququints - 2):
            state_e = jnp.tensordot(state_e, vec, axes=0)
        return state_e  # shape (5,)*(N-1)

    branches = jnp.stack([build_branch(k) for k in range(5)], axis=0)  # (5, 5, ..., 5)
    psi = branches / jnp.sqrt(5.0)
    norm = jnp.linalg.norm(psi)
    return (psi / jnp.maximum(norm, 1e-12)).astype(jnp.complex64)


@partial(jax.jit, static_argnums=(1,))
def apply_selective_luders_statevector(
    psi: jnp.ndarray,
    rank_r: int,
) -> tuple[jnp.ndarray, jnp.ndarray]:
    """Apply selective rank-r Luders projector P_r on system ququint S (axis 0).

    Returns:
        (normalized_post_state, projection_probability)
    """
    mask = (jnp.arange(QUQUINT_DIM) < rank_r).astype(jnp.complex64)
    reshape_mask = mask.reshape((QUQUINT_DIM,) + (1,) * (psi.ndim - 1))
    projected = psi * reshape_mask
    prob = jnp.real(jnp.sum(jnp.conj(projected) * projected))
    post_psi = projected / jnp.sqrt(jnp.maximum(prob, 1e-12))
    return post_psi, prob


@partial(jax.jit, static_argnums=(1, 2))
def _von_neumann_entropy_prefix_jit(
    psi: jnp.ndarray,
    n_left: int,
    n_total: int,
) -> jnp.ndarray:
    """Exact von Neumann entropy of the first `n_left` ququints of a pure state `psi`.

    Uses the smaller side of the bipartition so the Gram matrix has dimension
    5^min(n_left, n_total - n_left).
    """
    n_right = n_total - n_left
    dim_l = QUQUINT_DIM ** n_left
    dim_r = QUQUINT_DIM ** n_right
    mat = psi.reshape((dim_l, dim_r))
    if dim_l <= dim_r:
        rho = mat @ jnp.conj(mat.T)
    else:
        rho = jnp.conj(mat.T) @ mat
    rho_h = 0.5 * (rho + jnp.conj(rho.T))
    evals = jnp.linalg.eigvalsh(rho_h)
    probs = jnp.clip(evals, 0.0, 1.0)
    probs = probs / jnp.maximum(jnp.sum(probs), 1e-12)
    return -jnp.sum(jnp.where(probs > 1e-12, probs * jnp.log(jnp.maximum(probs, 1e-12)), 0.0))


@partial(jax.jit, static_argnums=(1, 2))
def compute_mutual_info_fragment_jit(
    psi: jnp.ndarray,
    frag_size: int,
    n_total: int,
) -> tuple[jnp.ndarray, jnp.ndarray, jnp.ndarray, jnp.ndarray]:
    """Compute exact (S_S, S_F, S_SF, I(S:F)) for fragment F = E_1 .. E_{frag_size}.

    System S is axis 0; F is axes 1 .. frag_size; remainder R is axes frag_size+1 .. N-1.
    """
    # S(rho_S): prefix of length 1
    s_s = _von_neumann_entropy_prefix_jit(psi, 1, n_total)
    # S(rho_{S F}): prefix of length 1 + frag_size
    s_sf = _von_neumann_entropy_prefix_jit(psi, 1 + frag_size, n_total)
    # S(rho_F): move axis 0 (S) to the end so F occupies axes 0 .. frag_size-1
    psi_f_first = jnp.moveaxis(psi, 0, -1)
    s_f = _von_neumann_entropy_prefix_jit(psi_f_first, frag_size, n_total)
    mutual_info = jnp.maximum(s_s + s_f - s_sf, 0.0)
    return s_s, s_f, s_sf, mutual_info


@jax.jit
def reduced_rho_system(psi: jnp.ndarray) -> jnp.ndarray:
    """Compute exact 5x5 reduced density matrix of system ququint S (axis 0)."""
    mat = psi.reshape((QUQUINT_DIM, -1))
    return mat @ jnp.conj(mat.T)


@partial(jax.jit, static_argnums=(2, 3))
def _kraus_trajectory_batch_jit(
    psi_init: jnp.ndarray,
    kraus: jnp.ndarray,
    batch_size: int,
    rank_r: int,
    rng_key: jax.Array,
) -> tuple[jnp.ndarray, jnp.ndarray, jnp.ndarray]:
    """Run a static-shape `jax.vmap` batch of stochastic Luders Kraus trajectories.

    For each trajectory:
      1. Compute outcome probabilities p_m = || (K_m otimes I_E) |psi> ||^2 for m = 0..4.
      2. Sample m ~ Categorical(p_m).
      3. Collapse statevector to |psi_m> = (K_m otimes I_E) |psi> / sqrt(p_m).
      4. Compute single-trajectory 5x5 reduced density matrix rho_S^(t).
    Returns:
      (mean_rho_S, coherent_branch_fraction, mean_post_entropy)
    """
    # Precompute all 5 candidate unnormalized states once (shape: (5, 5, 5^(N-1)))
    mat = psi_init.reshape((QUQUINT_DIM, -1))  # (5, D_E)
    # cand[m] = K_m @ mat -> shape (5, 5, D_E)
    cand = jnp.einsum("mij,je->mie", kraus, mat)
    probs = jnp.real(jnp.sum(jnp.conj(cand) * cand, axis=(1, 2)))
    probs = jnp.clip(probs, 0.0, 1.0)
    probs = probs / jnp.maximum(jnp.sum(probs), 1e-12)
    log_probs = jnp.log(jnp.maximum(probs, 1e-30))

    # Precompute normalized candidate system density matrices (5, 5, 5)
    # Wait: for each outcome m, rho_S^{(m)} = (cand[m] @ cand[m]^dagger) / p_m
    cand_rho_s = jnp.einsum("mie,mje->mij", cand, jnp.conj(cand))
    cand_rho_s = cand_rho_s / jnp.maximum(probs[:, None, None], 1e-12)

    keys = jax.random.split(rng_key, batch_size)

    def one_traj(k: jax.Array) -> tuple[jnp.ndarray, jnp.ndarray]:
        m = jax.random.categorical(k, log_probs)
        rho_m = cand_rho_s[m]
        is_coherent = (m == 0).astype(jnp.float32)
        return rho_m, is_coherent

    rhos, coh_flags = jax.vmap(one_traj)(keys)
    mean_rho = jnp.mean(rhos, axis=0)
    coh_frac = jnp.mean(coh_flags)

    # Entropy of mean_rho
    inv = audit_density_matrix_invariants(mean_rho)
    return mean_rho, coh_frac, inv["entropy"]


def run_part1b_luders_ladder(
    n_ququints_list: list[int] | tuple[int, ...] = (6, 7, 8, 9, 10),
    kraus_n_list: list[int] | tuple[int, ...] = (4, 5, 6, 7),
    n_trajectories: int = 4096,
    traj_batch_size: int = 512,
    branch_fidelity: float = 0.92,
    max_eigh_subspace_ququints: int = 4,
    seed: int = 42,
) -> dict[str, Any]:
    """Execute Part 1B: CP^4 -> CP^3 -> CP^2 -> CP^1 -> CP^0 Luders ladder & Darwinism."""
    sv_results: dict[str, Any] = {}
    f_arr = jnp.asarray(branch_fidelity, dtype=jnp.float32)

    for n_q in n_ququints_list:
        psi0 = build_ququint_darwinism_state(f_arr, n_q)
        rho0_s = reduced_rho_system(psi0)
        n_env = n_q - 1

        ladder_steps: list[dict[str, Any]] = []
        for rank_r in (5, 4, 3, 2, 1):
            d_cp = rank_r - 1
            codim_c = QUQUINT_DIM - rank_r
            # Exact rank-complementarity on CP^4: d_CP + c = 4 (and rank_r + c = 5)
            assert d_cp + codim_c == CP4_MAX_DIM

            # 1. Non-selective CPTP Luders channel invariants on rho_S
            kraus = build_luders_kraus_set(rank_r)
            rho_ns = apply_luders_channel_rho(rho0_s, kraus)
            ns_inv = audit_density_matrix_invariants(rho_ns)

            # 2. Selective Luders projection onto CP^{r-1}
            psi_r, prob_r = apply_selective_luders_statevector(psi0, rank_r)
            rho_sel_s = reduced_rho_system(psi_r)
            sel_inv = audit_density_matrix_invariants(rho_sel_s)

            # 3. Quantum Darwinism I(S : F_f) across fragment fractions f = m / (N - 1)
            darwinism_curve: list[dict[str, Any]] = []
            plateau_vals: list[float] = []
            for m in range(1, n_env + 1):
                # Guard eigendecomposition dimension for memory/runtime safety
                min_side_f = min(m, n_q - m)
                min_side_sf = min(1 + m, n_q - (1 + m))
                if max(min_side_f, min_side_sf) > max_eigh_subspace_ququints:
                    continue
                s_s, s_f, s_sf, mi = compute_mutual_info_fragment_jit(psi_r, m, n_q)
                frac = m / float(n_env)
                mi_val = float(mi)
                ln_r = math.log(rank_r) if rank_r > 1 else 0.0
                ratio = (mi_val / ln_r) if ln_r > 1e-12 else 0.0
                darwinism_curve.append(
                    {
                        "frag_size": m,
                        "frag_fraction": frac,
                        "S_S": float(s_s),
                        "S_F": float(s_f),
                        "S_SF": float(s_sf),
                        "I_S_F": mi_val,
                        "I_over_ln_r": ratio,
                    }
                )
                if 0.2 <= frac <= 0.8:
                    plateau_vals.append(mi_val)

            ln_r = math.log(rank_r)
            mean_plateau = float(np.mean(plateau_vals)) if plateau_vals else 0.0
            f_plateau = (mean_plateau / ln_r) if ln_r > 1e-12 else 0.0

            ladder_steps.append(
                {
                    "rank_r": rank_r,
                    "cp_manifold": f"CP^{d_cp}",
                    "d_cp": d_cp,
                    "codim_c": codim_c,
                    "d_cp_plus_c": d_cp + codim_c,
                    "rank_r_plus_c": rank_r + codim_c,
                    "selective_prob": float(prob_r),
                    "nonselective_channel": {
                        "trace": float(ns_inv["trace"]),
                        "trace_err": float(ns_inv["trace_err"]),
                        "herm_err": float(ns_inv["herm_err"]),
                        "min_eval": float(ns_inv["min_eval"]),
                        "entropy": float(ns_inv["entropy"]),
                        "eff_rank": int(ns_inv["eff_rank"]),
                    },
                    "selective_subspace": {
                        "trace": float(sel_inv["trace"]),
                        "trace_err": float(sel_inv["trace_err"]),
                        "herm_err": float(sel_inv["herm_err"]),
                        "min_eval": float(sel_inv["min_eval"]),
                        "entropy": float(sel_inv["entropy"]),
                        "eff_rank": int(sel_inv["eff_rank"]),
                        "ln_rank_r": ln_r,
                    },
                    "darwinism_plateau_I": mean_plateau,
                    "f_plateau_ratio": f_plateau,
                    "darwinism_curve": darwinism_curve,
                }
            )

        sv_results[f"N={n_q}"] = {
            "n_ququints": n_q,
            "hilbert_dim": QUQUINT_DIM ** n_q,
            "branch_fidelity": float(branch_fidelity),
            "ladder": ladder_steps,
        }

    # 4. jax.vmap Kraus trajectory ensemble verification
    kraus_results: dict[str, Any] = {}
    master_key = jax.random.PRNGKey(seed)
    n_chunks = max(1, (n_trajectories + traj_batch_size - 1) // traj_batch_size)
    actual_batch = min(traj_batch_size, n_trajectories)
    total_traj = n_chunks * actual_batch

    for n_q in kraus_n_list:
        psi0 = build_ququint_darwinism_state(f_arr, n_q)
        rho0_s = reduced_rho_system(psi0)
        per_rank: list[dict[str, Any]] = []
        for rank_r in (5, 4, 3, 2, 1):
            kraus = build_luders_kraus_set(rank_r)
            rho_exact = apply_luders_channel_rho(rho0_s, kraus)

            acc_rho = jnp.zeros((QUQUINT_DIM, QUQUINT_DIM), dtype=jnp.complex64)
            acc_coh = 0.0
            for _ in range(n_chunks):
                master_key, subkey = jax.random.split(master_key)
                b_rho, b_coh, _ = _kraus_trajectory_batch_jit(
                    psi0, kraus, actual_batch, rank_r, subkey
                )
                acc_rho = acc_rho + b_rho
                acc_coh += float(b_coh)

            mean_rho = acc_rho / float(n_chunks)
            coh_frac = acc_coh / float(n_chunks)
            inv = audit_density_matrix_invariants(mean_rho)
            mc_l2_err = float(jnp.linalg.norm(mean_rho - rho_exact))
            per_rank.append(
                {
                    "rank_r": rank_r,
                    "d_cp": rank_r - 1,
                    "codim_c": QUQUINT_DIM - rank_r,
                    "n_trajectories": total_traj,
                    "coherent_branch_fraction": coh_frac,
                    "expected_coherent_fraction": rank_r / float(QUQUINT_DIM),
                    "mc_vs_exact_frobenius_err": mc_l2_err,
                    "trace_err": float(inv["trace_err"]),
                    "herm_err": float(inv["herm_err"]),
                    "min_eval": float(inv["min_eval"]),
                    "entropy": float(inv["entropy"]),
                }
            )
        kraus_results[f"N={n_q}"] = {
            "n_ququints": n_q,
            "n_trajectories": total_traj,
            "ranks": per_rank,
        }

    return {
        "part": "1B_cp4_luders_ladder_and_darwinism",
        "statevector_ladder": sv_results,
        "kraus_trajectories": kraus_results,
    }


# =============================================================================
# Part 1C: Multi-Body su(5) Barren Plateau Scaling Var(d_theta C) vs N
# =============================================================================


def _build_cz5_pair_phases() -> jnp.ndarray:
    """Return 5x5 diagonal phase table omega^{j*k} with omega = exp(2*pi*i/5)."""
    j = jnp.arange(QUQUINT_DIM, dtype=jnp.float32)[:, None]
    k = jnp.arange(QUQUINT_DIM, dtype=jnp.float32)[None, :]
    return jnp.exp(1.0j * (2.0 * math.pi / QUQUINT_DIM) * (j * k)).astype(jnp.complex64)


_CZ5_PHASES = _build_cz5_pair_phases()
_SU5_GENS = build_gell_mann_generators(QUQUINT_DIM)
# Compact 8-generator universal su(5) subset (4 symmetric + 3 antisymmetric + 1 Cartan)
# spans the full Lie algebra under commutators while keeping 1-ququint expm fast.
_SU5_SUBSET_IDX = jnp.asarray([0, 4, 7, 9, 10, 14, 19, 23], dtype=jnp.int32)
_SU5_ACTIVE_GENS = _SU5_GENS[_SU5_SUBSET_IDX]  # shape (8, 5, 5)
NUM_ACTIVE_GENS: int = int(_SU5_ACTIVE_GENS.shape[0])


def _apply_single_ququint_gate(psi: jnp.ndarray, u5: jnp.ndarray, site: int) -> jnp.ndarray:
    """Apply a (5, 5) unitary to `site` of statevector `psi` with shape (5,)*N."""
    out = jnp.tensordot(u5, psi, axes=([1], [site]))
    return jnp.moveaxis(out, 0, site)


def _apply_cz5_gate(psi: jnp.ndarray, site_a: int, site_b: int) -> jnp.ndarray:
    """Apply diagonal generalized CZ^(5) entangler between `site_a` and `site_b`."""
    ndim = psi.ndim
    shape = [1] * ndim
    shape[site_a] = QUQUINT_DIM
    shape[site_b] = QUQUINT_DIM
    return psi * _CZ5_PHASES.reshape(shape)


def _ququint_circuit_layer(
    psi: jnp.ndarray,
    layer_thetas: jnp.ndarray,
    n_ququints: int,
    layer_idx: int,
) -> jnp.ndarray:
    """Apply one su(5) hardware-efficient brickwork layer to statevector `psi`."""
    # layer_thetas: (n_ququints, NUM_ACTIVE_GENS)
    # Hermitian generator H_i = sum_a theta_{i,a} T_a
    h_mats = jnp.einsum("ia,ajk->ijk", layer_thetas, _SU5_ACTIVE_GENS)
    # Exact unitary via eigendecomposition (faster & cleaner grad on TPU than padé expm)
    evals, evecs = jnp.linalg.eigh(h_mats)  # (N, 5), (N, 5, 5)
    phases = jnp.exp(-1.0j * evals)
    u_mats = jnp.einsum("ijk,ik,ilk->ijl", evecs, phases, jnp.conj(evecs))

    for i in range(n_ququints):
        psi = _apply_single_ququint_gate(psi, u_mats[i], i)

    # Brickwork CZ^(5) entangling pairs (even then odd, alternating with layer_idx)
    start = layer_idx % 2
    for i in range(start, n_ququints - 1, 2):
        psi = _apply_cz5_gate(psi, i, i + 1)
    if n_ququints >= 3 and (layer_idx % 2 == 1):
        psi = _apply_cz5_gate(psi, n_ququints - 1, 0)
    return psi


def _evolve_ququint_circuit(
    thetas: jnp.ndarray,
    n_ququints: int,
    depth: int,
) -> jnp.ndarray:
    """Evolve |0>^{otimes N} through `depth` layers of su(5) + CZ^(5) circuit.

    Uses `jax.checkpoint` per layer to keep HBM peak O(5^N) even at N = 11.
    """
    psi = jnp.zeros((QUQUINT_DIM ** n_ququints,), dtype=jnp.complex64).at[0].set(1.0 + 0.0j)
    psi = psi.reshape((QUQUINT_DIM,) * n_ququints)
    for l_idx in range(depth):
        layer_fn = jax.checkpoint(
            lambda p, th, li=l_idx: _ququint_circuit_layer(p, th, n_ququints, li)
        )
        psi = layer_fn(psi, thetas[l_idx])
    return psi


def _cost_from_state(
    psi: jnp.ndarray,
    readout_mode: str,
    rank_r: int,
    n_ququints: int,
) -> jnp.ndarray:
    """Evaluate Barren Plateau cost function C(theta) in [0, 1].

    Modes:
      - "global_full_proj": C = 1 - |<0...0 | psi>|^2  (rank 1 in 5^N)
      - "global_luders_r":  C = 1 - <psi | P_r^{otimes N} | psi> (rank r^N)
      - "local_cone_luders_r": C = 1 - <psi | P_r^{(0)} otimes I | psi> (local causal cone)
      - "local_mean_luders_r": C = 1 - (1/N) sum_i <psi | P_r^{(i)} | psi>
    """
    probs = jnp.real(jnp.conj(psi) * psi)
    if readout_mode == "global_full_proj":
        p0 = probs.reshape((-1,))[0]
        return 1.0 - p0
    if readout_mode == "global_luders_r":
        slices = (slice(0, rank_r),) * n_ququints
        return 1.0 - jnp.sum(probs[slices])
    if readout_mode == "local_cone_luders_r":
        return 1.0 - jnp.sum(probs[:rank_r])
    if readout_mode == "local_mean_luders_r":
        total = jnp.asarray(0.0, dtype=jnp.float32)
        for i in range(n_ququints):
            # Sum probability where axis i < rank_r
            p_moved = jnp.moveaxis(probs, i, 0)
            total = total + jnp.sum(p_moved[:rank_r])
        return 1.0 - total / float(n_ququints)
    raise ValueError(f"Unknown readout_mode: {readout_mode}")


@partial(jax.jit, static_argnums=(1, 2, 3, 4))
def _barren_plateau_batch_grads_jit(
    thetas_batch: jnp.ndarray,
    n_ququints: int,
    depth: int,
    readout_mode: str,
    rank_r: int,
) -> tuple[jnp.ndarray, jnp.ndarray, jnp.ndarray]:
    """Static-shape `jax.vmap(jax.value_and_grad)` over a batch of random circuits.

    Returns:
      (costs, grad_theta_000, grad_sq_mean_per_sample)
    """

    def single_cost(thetas: jnp.ndarray) -> jnp.ndarray:
        psi = _evolve_ququint_circuit(thetas, n_ququints, depth)
        return _cost_from_state(psi, readout_mode, rank_r, n_ququints)

    val_and_grad = jax.value_and_grad(single_cost)
    costs, grads = jax.vmap(val_and_grad)(thetas_batch)
    g0 = grads[:, 0, 0, 0]
    g_sq_mean = jnp.mean(grads * grads, axis=(1, 2, 3))
    return costs, g0, g_sq_mean


def run_barren_plateau_point(
    n_ququints: int,
    depth: int,
    readout_mode: str,
    rank_r: int,
    n_samples: int = 64,
    batch_size: int = 8,
    seed: int = 1234,
) -> dict[str, Any]:
    """Measure Var(d_theta C) for a single (N, depth, readout_mode, rank_r) point."""
    actual_batch = min(batch_size, n_samples)
    n_chunks = max(1, (n_samples + actual_batch - 1) // actual_batch)
    key = jax.random.PRNGKey(seed)

    all_costs: list[np.ndarray] = []
    all_g0: list[np.ndarray] = []
    all_gsq: list[np.ndarray] = []

    for _ in range(n_chunks):
        key, subkey = jax.random.split(key)
        thetas = jax.random.uniform(
            subkey,
            shape=(actual_batch, depth, n_ququints, NUM_ACTIVE_GENS),
            minval=-math.pi,
            maxval=math.pi,
            dtype=jnp.float32,
        )
        costs, g0, gsq = _barren_plateau_batch_grads_jit(
            thetas, n_ququints, depth, readout_mode, rank_r
        )
        all_costs.append(np.asarray(costs, dtype=np.float64))
        all_g0.append(np.asarray(g0, dtype=np.float64))
        all_gsq.append(np.asarray(gsq, dtype=np.float64))

    costs_np = np.concatenate(all_costs)
    g0_np = np.concatenate(all_g0)
    gsq_np = np.concatenate(all_gsq)

    var_g0 = float(np.var(g0_np, ddof=1)) if len(g0_np) > 1 else 0.0
    mean_grad_sq = float(np.mean(gsq_np))
    return {
        "n_ququints": n_ququints,
        "depth": depth,
        "readout_mode": readout_mode,
        "rank_r": rank_r,
        "n_samples": int(len(g0_np)),
        "cost_mean": float(np.mean(costs_np)),
        "cost_std": float(np.std(costs_np, ddof=1)) if len(costs_np) > 1 else 0.0,
        "grad_000_mean": float(np.mean(g0_np)),
        "grad_000_var": var_g0,
        "log10_grad_000_var": math.log10(max(var_g0, 1e-30)),
        "mean_all_param_grad_sq": mean_grad_sq,
        "log10_mean_grad_sq": math.log10(max(mean_grad_sq, 1e-30)),
    }


def fit_barren_plateau_exponent(n_values: list[int], var_values: list[float]) -> dict[str, float]:
    """Fit log(Var) = a - alpha * N * ln(5) so Var ~ 5^{-alpha * N}."""
    valid = [(n, v) for n, v in zip(n_values, var_values) if v > 1e-28]
    if len(valid) < 2:
        return {"alpha_base5": float("nan"), "slope_ln": float("nan"), "intercept_ln": float("nan")}
    xs = np.array([p[0] for p in valid], dtype=np.float64)
    ys = np.log(np.array([p[1] for p in valid], dtype=np.float64))
    slope, intercept = np.polyfit(xs, ys, 1)
    alpha_base5 = -slope / math.log(QUQUINT_DIM)
    return {
        "alpha_base5": float(alpha_base5),
        "slope_ln": float(slope),
        "intercept_ln": float(intercept),
    }


def run_part1c_barren_plateau_sweep(
    n_values: list[int] | tuple[int, ...] = (4, 5, 6, 7, 8, 9, 10, 11),
    depth: int = 4,
    n_samples: int = 64,
    seed: int = 2026,
    ckpt_path: str | Path | None = None,
    ckpt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run Part 1C Barren Plateau scaling sweep comparing readout modes across N."""
    configs: list[tuple[str, int]] = [
        ("global_full_proj", 1),
        ("global_luders_r", 2),
        ("global_luders_r", 3),
        ("global_luders_r", 4),
        ("local_cone_luders_r", 2),
        ("local_cone_luders_r", 3),
        ("local_mean_luders_r", 3),
    ]

    series: dict[str, list[dict[str, Any]]] = {f"{m}_r{r}": [] for m, r in configs}

    for n_q in n_values:
        # Adaptive static batch_size to keep HBM well within 31.25 GiB TPU / 8 GB GPU
        if n_q <= 7:
            bsize = min(16, n_samples)
        elif n_q <= 9:
            bsize = min(4, n_samples)
        else:
            bsize = 1

        for mode, rank_r in configs:
            label = f"{mode}_r{rank_r}"
            step_key = f"part1c_N{n_q}_L{depth}_{label}"
            point_seed = seed + n_q * 100 + rank_r * 10 + len(mode)

            if ckpt_path is not None and ckpt is not None:
                res, _ = run_or_resume_step(
                    ckpt_path,
                    ckpt,
                    step_key,
                    run_barren_plateau_point,
                    n_q,
                    depth,
                    mode,
                    rank_r,
                    n_samples=n_samples,
                    batch_size=bsize,
                    seed=point_seed,
                )
            else:
                res = run_barren_plateau_point(
                    n_q,
                    depth,
                    mode,
                    rank_r,
                    n_samples=n_samples,
                    batch_size=bsize,
                    seed=point_seed,
                )
            series[label].append(res)

    exponents = {
        label: fit_barren_plateau_exponent(
            [p["n_ququints"] for p in pts],
            [p["grad_000_var"] for p in pts],
        )
        for label, pts in series.items()
    }
    return {
        "part": "1C_su5_barren_plateau_scaling",
        "depth": depth,
        "n_samples": n_samples,
        "series": series,
        "exponents": exponents,
    }


# =============================================================================
# Optional Isolated bf16 vs fp32 (highest) Throughput Micro-Benchmark
# =============================================================================


@partial(jax.jit, static_argnums=(1,))
def _matmul_bench_jit(x: jnp.ndarray, n_iters: int) -> jnp.ndarray:
    """Static-shape MXU GEMM benchmark kernel."""

    def body(_, acc):
        return (acc @ x) / jnp.maximum(jnp.linalg.norm(acc), 1.0)

    return jax.lax.fori_loop(0, n_iters, body, x)


def run_precision_throughput_benchmark(
    mat_dim: int = 2048,
    n_iters: int = 20,
) -> dict[str, Any]:
    """Compare fp32 (highest) vs isolated bf16 GEMM throughput, then restore highest."""
    results: dict[str, Any] = {}
    key = jax.random.PRNGKey(0)

    for label, precision, dtype in (
        ("fp32_highest", "highest", jnp.float32),
        ("bf16_default", "default", jnp.bfloat16),
    ):
        jax.config.update("jax_default_matmul_precision", precision)
        x = jax.random.normal(key, (mat_dim, mat_dim), dtype=dtype)
        # Warmup / compile
        _ = _matmul_bench_jit(x, n_iters).block_until_ready()
        t0 = time.perf_counter()
        out = _matmul_bench_jit(x, n_iters).block_until_ready()
        elapsed = time.perf_counter() - t0
        flops = 2.0 * (mat_dim ** 3) * n_iters
        results[label] = {
            "precision": precision,
            "dtype": str(dtype),
            "mat_dim": mat_dim,
            "n_iters": n_iters,
            "elapsed_s": float(elapsed),
            "tflops": float(flops / max(elapsed, 1e-12) / 1e12),
            "checksum": float(jnp.linalg.norm(out.astype(jnp.float32))),
        }

    # Always restore mandatory highest precision
    jax.config.update("jax_default_matmul_precision", "highest")
    return results
