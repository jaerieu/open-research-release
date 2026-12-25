"""Foundational axioms of the 0 = Θ framework: finite-window truncation and coarse-graining cancellation."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np


def _validate_window_capacity(omega: int) -> int:
    if isinstance(omega, bool) or not isinstance(omega, (int, np.integer)) or int(omega) < 2:
        raise ValueError("Observational window capacity Ω (effective Schmidt rank) must be an integer >= 2.")
    return int(omega)


def theta_re(omega: int) -> float:
    """Real Hermitian truncation boundary offset Θ_Re(Ω) = 1 / ln(Ω).

    By the Hermite-Lindemann theorem, ln(Ω) and Θ_Re(Ω) are strictly transcendental for all integer Ω >= 2.
    """
    n = _validate_window_capacity(omega)
    return 1.0 / math.log(n)


def theta_offset(omega: int, gamma: float = 0.0) -> complex:
    """Complex finite-window truncation offset Θ(Ω) = (ln Ω)^(-1) - i γ(Ω), with γ >= 0."""
    if gamma < 0.0:
        raise ValueError("Irreversible horizon leakage rate γ(Ω) must be >= 0.")
    return complex(theta_re(omega), -float(gamma))


def coarse_graining_surplus(omega_a: int, omega_b: int, mutual_info: float = 0.0) -> float:
    """Compute interior shared-boundary surplus ΔΘ_merge(A, B) = 1/S_A + 1/S_B - 1/S_AB.

    Requires joint entropy S_AB = S_A + S_B - I(A:B) > max(S_A, S_B) and 0 <= I(A:B) < min(S_A, S_B).
    """
    sa = math.log(_validate_window_capacity(omega_a))
    sb = math.log(_validate_window_capacity(omega_b))
    if mutual_info < 0.0 or mutual_info >= min(sa, sb):
        raise ValueError("Quantum mutual information must satisfy 0 <= I(A:B) < min(S_A, S_B).")
    sab = sa + sb - mutual_info
    return (1.0 / sa) + (1.0 / sb) - (1.0 / sab)


def verify_telescoping_cancellation(window_chain: Sequence[int]) -> float:
    """Verify exact K-step coarse-graining telescoping identity up to the outermost horizon.

    For sequential merging of elementary windows Ω_1, Ω_2, ..., Ω_K into cumulative composite capacities,
    the sum of individual offsets minus cumulative merge discharges equals the single outermost horizon offset.
    Returns the numerical residual (must be < 1e-15).
    """
    if len(window_chain) < 2:
        raise ValueError("window_chain must contain at least 2 capacities.")
    entropies = [math.log(_validate_window_capacity(w)) for w in window_chain]

    sum_individual = sum(1.0 / s for s in entropies)
    running_s = entropies[0]
    sum_discharges = 0.0
    for s_next in entropies[1:]:
        s_merged = running_s + s_next
        sum_discharges += (1.0 / running_s) + (1.0 / s_next) - (1.0 / s_merged)
        running_s = s_merged

    outermost_offset = 1.0 / running_s
    return (sum_individual - sum_discharges) - outermost_offset
