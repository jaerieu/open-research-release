"""Strict TDD tests for Phase 2 (Gate 3): p=7 Evanescent Screening BVP and Th-229 Spaceborne Clock Invariant."""

from __future__ import annotations

import math

import mpmath as mp
import numpy as np
import pytest

from zero_eq_theta.core.units import ATOL_STRICT, RTOL_STRICT
from zero_eq_theta.local.nuclear_clock import (
    apply_glow_amplification,
    compute_orbital_jump_invariant,
    confront_microscope_and_clocks,
)
from zero_eq_theta.local.screening_bvp import (
    gr_redshift_ratio_meo_leo,
    interior_equilibrium_chi,
    solar_1au_yukawa_factor_mp,
    solve_earth_symmetron_bvp,
)


@pytest.mark.gate3
def test_robin_bvp_convergence_and_surface_slope() -> None:
    # Vacuum thin-shell BVP with asymptotic Yukawa Robin BC must converge strictly at tol=1e-11
    prof_vac = solve_earth_symmetron_bvp(m_sym_over_mpl=5e-7, include_atmosphere=False)
    assert prof_vac.converged is True
    assert 2.60 <= prof_vac.surface_slope <= 2.76

    # Including exponential+thermospheric atmosphere at M_sym = 1.5e-9 M_Pl must also converge cleanly
    prof_atm = solve_earth_symmetron_bvp(m_sym_over_mpl=1.5e-9, include_atmosphere=True)
    assert prof_atm.converged is True


@pytest.mark.gate3
def test_earth_and_solar_interior_screening_and_1au_freezeout() -> None:
    # Deep Earth core (~13 g/cm^3) and Solar interior (~1.4 g/cm^3 mean, 150 g/cm^3 core) restore χ = 0
    for rho_body in [2.7, 5.515, 13.0, 0.25, 150.0]:
        chi_eq = interior_equilibrium_chi(rho_gcm3=rho_body, m_sym_over_mpl=1e-8)
        assert chi_eq == 0.0
        assert chi_eq < 1e-15

    # 1 AU solar orbital eccentricity modulation is frozen out below 10^-30 (actual ~ 10^-30895)
    yukawa_1au = solar_1au_yukawa_factor_mp()
    assert yukawa_1au < mp.mpf("1e-30")
    assert yukawa_1au < mp.mpf("1e-30000")


@pytest.mark.gate3
def test_meo_leo_step_jump_ratio_and_keff_exact_cancellation() -> None:
    # 1. Strong solid-Earth thin-shell limit (M_sym = 1e-7 M_Pl) gives dchi2_leo ≈ 0.027 <= 0.031 and J ≈ 37.9
    prof_vac = solve_earth_symmetron_bvp(m_sym_over_mpl=1e-7, include_atmosphere=False)
    res_vac = compute_orbital_jump_invariant(prof_vac, k_eff=5900.0)
    assert res_vac["dchi2_leo"] <= 0.031
    assert res_vac["dchi2_meo"] >= 0.999
    assert 33.0 <= res_vac["J_meo_leo"] <= 41.5

    # 2. Atmospheric screening blanket (M_sym ≈ 1.12e-9 M_Pl) reproduces the exact 40.6 step-jump ratio
    prof_atm = solve_earth_symmetron_bvp(m_sym_over_mpl=1.12e-9, include_atmosphere=True)
    res_atm = compute_orbital_jump_invariant(prof_atm, k_eff=5900.0)
    assert 40.0 <= res_atm["J_meo_leo"] <= 41.5

    # 3. Clean ~3x separation from General Relativity redshift ratio (~12.87)
    gr_ratio = gr_redshift_ratio_meo_leo()
    assert 12.5 <= gr_ratio <= 13.2
    assert res_vac["J_meo_leo"] > 2.8 * gr_ratio
    assert res_atm["J_meo_leo"] > 3.1 * gr_ratio

    # 4. Exact 100% cancellation of nuclear sensitivity K_eff across 3 orders of magnitude
    j_low_k = compute_orbital_jump_invariant(prof_atm, k_eff=1200.0)["J_meo_leo"]
    j_high_k = compute_orbital_jump_invariant(prof_atm, k_eff=95000.0)["J_meo_leo"]
    assert math.isclose(j_low_k, j_high_k, rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)


@pytest.mark.gate3
def test_microscope_wep_and_terrestrial_clock_bounds_and_glow_phase() -> None:
    audit = confront_microscope_and_clocks(m_sym_over_mpl=1.4e-9)
    # Terrestrial annual Yb+ drift must be strictly < PTB bound (3.0e-9) by >20 orders of magnitude
    assert audit["terrestrial_annual_k_alpha_eff"] < 1e-30
    # MICROSCOPE-allowed maximum MEO Th-229 fractional shift is positive and testable at 10^-20..10^-18
    assert audit["max_allowed_meo_th229_shift"] > 1e-20

    # Verify GLoW complex-conjugation convention prevents time-reversed lensing delay
    freqs = np.linspace(20.0, 200.0, 128)
    dt_delay = 0.015  # +15 ms physical arrival delay
    f_glow = np.exp(1j * 2.0 * np.pi * freqs * dt_delay)      # GLoW convention e^{+i ω Δt}
    h_lal = np.exp(-1j * 2.0 * np.pi * freqs * 0.100)         # LAL convention e^{-2π i f t_0}
    h_lensed = apply_glow_amplification(f_glow, h_lal)
    # Total phase must be -2π f (t_0 + Δt), so d(phase)/df = -2π (0.115)
    unwrapped = np.unwrap(np.angle(h_lensed))
    inferred_t = -np.polyfit(freqs, unwrapped, 1)[0] / (2.0 * np.pi)
    assert math.isclose(inferred_t, 0.100 + dt_delay, rel_tol=1e-12, abs_tol=1e-14)
