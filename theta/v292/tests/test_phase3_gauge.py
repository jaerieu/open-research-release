"""Strict TDD tests for Phase 3 (Gate 5): Prime Waveguide Cutoff and 2-Loop SM Gauge Couplings."""

from __future__ import annotations

import math

import pytest

from zero_eq_theta.core.algebra import oplus_k, otimes_k
from zero_eq_theta.core.primes import (
    prime_adjoint_capacity,
    propagating_prime_channels,
    verify_division_free_counting_identity,
)
from zero_eq_theta.core.units import ATOL_STRICT, RTOL_STRICT
from zero_eq_theta.particles.gauge_couplings import (
    evaluate_prime_gauge_couplings,
    find_qcd_second_prime_crossing_gev,
)


@pytest.mark.gate5
def test_division_free_counting_identity_up_to_one_million() -> None:
    res = verify_division_free_counting_identity(n_max=1_000_000)
    assert res["num_primes"] == 78_498
    assert res["mismatches"] == 0


@pytest.mark.gate5
def test_spacetime_waveguide_ceiling_selects_only_2_3_5() -> None:
    wg = propagating_prime_channels(s_ceiling=57.0, p_scan_max=100_000)
    assert wg["propagating_primes"] == [2, 3, 5]
    assert wg["first_evanescent_prime"] == 7
    assert prime_adjoint_capacity(5) < 57.0
    assert prime_adjoint_capacity(7) > 93.0
    assert prime_adjoint_capacity(137) > 9.0e4


@pytest.mark.gate5
def test_semiring_distributivity_on_prime_capacities() -> None:
    s1 = prime_adjoint_capacity(2)
    s2 = prime_adjoint_capacity(3)
    s3 = prime_adjoint_capacity(5)
    for kap in [0.25, 1.0, 2.5]:
        lhs = otimes_k(s1, oplus_k(s2, s3, kap), kap)
        rhs = oplus_k(otimes_k(s1, s2, kap), otimes_k(s1, s3, kap), kap)
        assert math.isclose(lhs, rhs, rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)


@pytest.mark.gate5
def test_two_loop_sm_gauge_couplings_and_top_threshold_necessity() -> None:
    res = evaluate_prime_gauge_couplings(mu_ew_gev=2449.03, use_top_threshold=True)

    # 1. Pure single-prime anchors at M_Z vs PDG 2025: sin²θ̂_W (+0.019%), α_3⁻¹ (+0.099% = +0.13σ vs 1/0.1180)
    assert math.isclose(res["sin2_theta_w_mz"], 0.23126303, rel_tol=1e-6)
    assert math.isclose(res["alpha_3_inv_mz"], 8.48296018, rel_tol=1e-6)
    assert abs(res["rel_err_pct"]["sin2_theta_w_mz"]) < 0.025
    assert abs(res["rel_err_pct"]["alpha_3_inv_mz"]) < 0.110
    assert abs(res["z_scores"]["alpha_3_inv_mz"]) < 0.20

    # 2. 2-loop RG downward evolution with m_t = 172.69 GeV threshold matching:
    #    α_2⁻¹(M_Z) = 29.592 (+0.024%), α_EM⁻¹(M_Z) = 127.958 (+0.005%), α_EM⁻¹(0) = 137.036
    assert math.isclose(res["alpha_Y_inv_mz"], 98.3660, rel_tol=1e-5)
    assert math.isclose(res["alpha_2_inv_mz"], 29.5920, rel_tol=1e-4)
    assert math.isclose(res["alpha_em_inv_mz"], 127.9580, rel_tol=1e-5)
    assert math.isclose(res["alpha_em_inv_0"], 137.0360, rel_tol=1e-5)
    assert abs(res["rel_err_pct"]["alpha_2_inv_mz"]) < 0.030
    assert abs(res["rel_err_pct"]["alpha_em_inv_mz"]) < 0.010

    # 3. Verify v2.8.1 Fix #2: omitting top-quark threshold shifts α_EM⁻¹(M_Z) > 128.05 (> 10σ off PDG!)
    res_notop = evaluate_prime_gauge_couplings(mu_ew_gev=2449.03, use_top_threshold=False)
    assert res_notop["alpha_em_inv_mz"] > 128.05
    assert abs(res_notop["z_scores"]["alpha_em_inv_mz"]) > 10.0
    assert abs(res["z_scores"]["alpha_em_inv_mz"]) < 1.0

    # 4. QCD upward running crosses S_2 = 8 ln 3 right near the Higgs scale (~122.9 GeV)
    mu_s2 = find_qcd_second_prime_crossing_gev()
    assert 115.0 <= mu_s2 <= 126.0
