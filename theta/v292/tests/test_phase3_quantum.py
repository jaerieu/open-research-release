"""Strict TDD tests for Phase 3 (Gate 4): Open Quantum Purification, 1/ln(Ω_E) Recurrence, and 10-Qubit Horizon."""

from __future__ import annotations

import math

import pytest

from zero_eq_theta.micro.open_quantum import (
    evaluate_shi2023_horizon_fidelity,
    evaluate_van_hove_boundary_scaling,
    verify_equipotential_phase_cancellation,
    verify_tripartite_purification,
)


@pytest.mark.gate4
def test_tripartite_global_purification_and_probe_coherence() -> None:
    res = verify_tripartite_purification(n_env_qubits=2, n_hor_qubits=2, t_max=2.0)
    # 1. Global von Neumann entropy S_vN(ρ_total) < 1e-14 at t=0 and t=t_max
    assert res["global_svn_init"] < 1e-14
    assert res["global_svn_end"] < 1e-14
    assert res["norm_drift"] < 1e-14
    # 2. Initial probe coherence |ρ_{01}(0)| == 0.5000 ± 1e-14
    assert math.isclose(res["probe_coherence_init"], 0.5, rel_tol=1e-14, abs_tol=1e-14)
    # Local reduced state acquires positive entanglement entropy upon tracing out E and hor
    assert res["local_system_svn_end"] > 0.05


@pytest.mark.gate4
def test_equipotential_phase_cancellation_and_differential_beating() -> None:
    # Same capacity layer (ΔΘ_Re == 0) cancels global phase to < 1e-14
    eq = verify_equipotential_phase_cancellation(omega_1=64, omega_2=64)
    assert abs(eq["delta_theta_re"]) == 0.0
    assert eq["equipotential_density_diff"] < 1e-14
    assert eq["equipotential_phase_residual"] < 1e-14

    # Distinct capacity layers (Ω_1 = 16 vs Ω_2 = 128) accumulate non-zero observable phase
    neq = verify_equipotential_phase_cancellation(omega_1=16, omega_2=128)
    assert neq["delta_theta_re"] > 0.05


@pytest.mark.gate4
def test_van_hove_boundary_observables_inv_ln_omega_scaling() -> None:
    scaling = evaluate_van_hove_boundary_scaling()
    # Markovian bulk decoherence rate converges to a finite O(1) constant as M_E grows
    assert 2.5 < scaling["gamma_dec"][-1] < 3.5
    assert scaling["gamma_dec_rel_drift_high_m"] < 0.005

    # All three finite-window boundary observables obey linear 1/ln(Ω_E) scaling with R² > 0.999
    assert scaling["r2_delta_nm_vs_inv_ln_omega"] > 0.999
    assert scaling["r2_dw_rec_vs_inv_ln_omega"] > 0.999
    assert scaling["r2_ipr_vs_inv_ln_omega"] > 0.999

    # Confirm 1/ln(Ω_E) vastly outperforms naive 1/Ω_E scaling
    assert scaling["r2_ipr_vs_inv_omega_naive"] < 0.65


@pytest.mark.gate4
def test_shi2023_superconducting_10qubit_horizon_fidelity() -> None:
    shi = evaluate_shi2023_horizon_fidelity()
    assert shi["omega_ext"] == 128
    assert math.isclose(shi["theta_re_ext"], 1.0 / math.log(128.0), rel_tol=1e-14, abs_tol=1e-15)
    # Initial 7-qubit exterior fidelity matches Fig. 3a (99.2%)
    assert math.isclose(shi["model_fidelity_0ns"], 0.992, rel_tol=1e-12, abs_tol=1e-12)
    # 400 ns fidelity stays high (~96.7%, consistent with main text ~97%)
    assert 0.955 <= shi["model_fidelity_400ns"] <= 0.980
    # 1000 ns exterior 7-qubit fidelity matches Fig. 3b (88.1%) well within 1% tolerance
    assert shi["abs_error_1000ns"] < 0.01
