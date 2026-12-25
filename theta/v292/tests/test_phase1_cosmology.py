"""Strict TDD tests for Gate 2: Model V Cosmology ODE, Phantom Mirage, S8 Growth, and DESI DR2 Confrontation."""

from __future__ import annotations

import numpy as np
import pytest

from zero_eq_theta.macro.cosmo_model_v import (
    ModelVParams,
    apparent_w_algebraic,
    apparent_w_derivative,
    compute_linear_growth_s8,
    solve_model_v_background,
)
from zero_eq_theta.macro.desi_confrontation import (
    DESI_DR2_BAO_DATA,
    evaluate_desi_cmb_confrontation,
)


@pytest.mark.gate2
def test_model_v_asymptotic_attractor_and_recombination_safety() -> None:
    params = ModelVParams(xi0=0.045, omega_m0=0.310, h=0.678)
    bg = solve_model_v_background(params, z_max=1200.0, n_future=50.0)

    # 1. Future scaling attractor at N -> +50: Omega_Theta -> 1/(1+xi0), Omega_m -> xi0/(1+xi0)
    expected_th_inf = 1.0 / (1.0 + params.xi0)
    expected_m_inf = params.xi0 / (1.0 + params.xi0)
    assert abs(bg.omega_theta_future - expected_th_inf) < 1e-12
    assert abs(bg.omega_m_future - expected_m_inf) < 1e-12

    # 2. Early recombination safety: Omega_Theta(1100) < 1e-8
    st_1100 = bg.at_z(1100.0)
    assert st_1100["omega_theta"] < 1e-8
    assert st_1100["f_m"] < params.omega_m0


@pytest.mark.gate2
def test_apparent_eos_exact_identity_pole_and_phantom_crossing() -> None:
    params = ModelVParams(xi0=0.045, omega_m0=0.310, h=0.678)
    bg = solve_model_v_background(params, z_max=4.0)

    # 1. Intrinsic EOS is strictly -1 everywhere (ghost-free)
    assert bg.w_intr == -1.0

    # 2. True present density prior (Omega_m0) produces pole in z in [2.55, 2.85]
    assert 2.55 <= bg.z_pole_true_prior <= 2.85

    # 3. Multi-probe compromise pivot Omega_m_fit = f_m(z_cross = 0.5)
    z_cross_target = 0.50
    om_fit = bg.at_z(z_cross_target)["f_m"]
    fm_1100 = solve_model_v_background(params, z_max=1150.0).at_z(1100.0)["f_m"]
    assert fm_1100 < om_fit < params.omega_m0

    # Today w_obs(0) in (-0.99, -0.95), exact crossing w_obs(0.5) == -1, high-z phantom w_obs(1.0) < -1
    w0 = apparent_w_algebraic(bg, 0.0, om_fit)
    wc = apparent_w_algebraic(bg, z_cross_target, om_fit)
    w1 = apparent_w_algebraic(bg, 1.0, om_fit)
    assert -0.99 < w0 < -0.95
    assert abs(wc - (-1.0)) < 1e-14
    assert w1 < -1.0

    # 4. Exact identity between algebraic formula and numerical derivative reconstruction
    for z_check in [0.05, 0.25, 0.50, 0.80, 1.30]:
        w_alg = apparent_w_algebraic(bg, z_check, om_fit)
        w_der = apparent_w_derivative(bg, z_check, om_fit)
        assert abs(w_alg - w_der) < 1e-8


@pytest.mark.gate2
def test_s8_suppression_matches_des_y6_direction() -> None:
    growth = compute_linear_growth_s8(xi0=0.045, omega_m0=0.310, s8_lcdm_baseline=0.832)
    # Fractional suppression must fall cleanly in [-5.8%, -3.8%] and align with DES Y6 (0.789 +/- 0.012)
    assert -0.058 <= growth["frac_shift_s8"] <= -0.038
    assert abs(growth["s8_model_v"] - 0.789) <= 2.0 * 0.012


@pytest.mark.gate2
def test_official_desi_dr2_and_planck_cmb_confrontation_runs_cleanly() -> None:
    # Ensure all 7 official DESI DR2 redshift bins (13 measurements) from arXiv:2503.14738 are loaded
    assert len(DESI_DR2_BAO_DATA) == 7
    n_obs = sum(1 if row["type"] == "DV" else 2 for row in DESI_DR2_BAO_DATA)
    assert n_obs == 13

    report = evaluate_desi_cmb_confrontation()
    # DESI-only LCDM best-fit chi2 in paper is ~10.2 for 13-2=11 dof; verify reproduction within 0.3!
    assert 9.8 <= report["desi_only_lcdm"]["chi2_min"] <= 10.6
    assert abs(report["desi_only_lcdm"]["omega_m0"] - 0.2975) < 0.003
    assert "joint_desi_cmb_lcdm" in report
    assert "joint_desi_cmb_model_v" in report
    assert np.isfinite(report["joint_desi_cmb_model_v"]["chi2_total"])
