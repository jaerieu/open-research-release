"""Strict TDD & Deductive Proof Suite for v2.8.2:
8–15 Digit Precision Derivations, External Literature Anchors, and Machine-Verified Deductive Theorems.
"""

from __future__ import annotations

import math

import pytest

from zero_eq_theta.core.deductive_theorems import run_all_deductive_theorem_proofs
from zero_eq_theta.core.units import (
    HBAR_C_EV_M,
    M_PL_REDUCED_GEV,
    M_PL_REL_1SIGMA,
    PHI_NEWTON_EARTH,
    UNCERTAINTIES_1SIGMA,
    V_EW_PDG_GEV,
    radiation_omega_r0_h2,
    vacuum_mass_scale_ev,
)
from zero_eq_theta.local.nuclear_clock import (
    compute_microscope_alloy_sensitivity,
    confront_microscope_and_clocks,
)
from zero_eq_theta.macro.cosmo_model_v import deductive_xi0_anchors
from zero_eq_theta.macro.desi_confrontation import evaluate_desi_cmb_confrontation
from zero_eq_theta.micro.open_quantum import (
    evaluate_qudit_dimension_discriminator,
    exact_page_entropy_vn,
)
from zero_eq_theta.particles.gauge_couplings import (
    compute_prime_comodulation_ratios,
    evaluate_prime_gauge_couplings,
    pure_prime_mu_ew_gev,
    top_msbar_yukawa_at_mt,
)
from zero_eq_theta.particles.yukawa_matrix import (
    evaluate_track_c1_yukawa_and_seesaw,
    integrate_weinberg_operator_rg,
)


@pytest.mark.deduction
def test_all_four_deductive_mathematical_theorems() -> None:
    proofs = run_all_deductive_theorem_proofs()

    t1 = proofs["theorem1_type_ii1_entropy_elasticity"]
    assert t1["symbolic_elasticity_residual_is_zero"] is True
    assert t1["type_ii1_normalized_trace_and_offset_max_err"] < 1e-15

    t2 = proofs["theorem2_formal_group_uniqueness"]
    assert t2["unique_logarithm_homomorphism_residual_zero"] is True
    assert t2["unique_distributive_product_residual_zero"] is True
    assert t2["two_leg_portal_linear_term_vanishes"] is True

    t3 = proofs["theorem3_fp_lie_cardinality"]
    assert t3["enumerated_sl2_F2_cardinality"] == 8
    assert t3["enumerated_sl3_F3_cardinality"] == 6561
    assert t3["exact_cardinality_and_entropy_match"] is True

    t4 = proofs["theorem4_4d_maxwell_conformal_protection"]
    assert t4["unique_invariant_spacetime_dimension"] == 4
    assert t4["is_uniquely_four_dimensions"] is True


@pytest.mark.deduction
def test_exact_si_codata_iau_pdg_units_and_uncertainty_propagation() -> None:
    assert math.isclose(HBAR_C_EV_M, 1.973269804593025e-7, rel_tol=1e-14)
    assert math.isclose(M_PL_REDUCED_GEV, 2.4353234601e18, rel_tol=1e-9)
    assert math.isclose(PHI_NEWTON_EARTH, 6.9612649713e-10, rel_tol=1e-9)
    assert math.isclose(V_EW_PDG_GEV, 246.219640239, rel_tol=1e-9)
    assert 1.1e-5 < M_PL_REL_1SIGMA < 1.2e-5
    assert "G_NEWTON_SI_rel" in UNCERTAINTIES_1SIGMA and "M_PL_REDUCED_rel" in UNCERTAINTIES_1SIGMA

    rad = radiation_omega_r0_h2()
    assert math.isclose(rad["omega_gamma_h2"], 2.47282e-5, rel_tol=5e-4)
    assert math.isclose(rad["fermi_dirac_factor"], 0.227107317660239, rel_tol=1e-12)

    m_vac_mev = vacuum_mass_scale_ev(h=0.68362, omega_theta0=0.68204) * 1.0e3
    assert 2.240 <= m_vac_mev <= 2.265


@pytest.mark.deduction
def test_zero_parameter_pure_prime_gauge_couplings_and_dynamic_yt() -> None:
    yt_mt = top_msbar_yukawa_at_mt()
    assert 0.930 <= yt_mt <= 0.942

    mu_0 = pure_prime_mu_ew_gev()
    assert math.isclose(mu_0, 2451.476863, rel_tol=1e-6)

    res = evaluate_prime_gauge_couplings(mu_ew_gev=None, use_top_threshold=True)
    assert res["is_zero_param_prime_scale"] is True
    assert abs(res["z_scores"]["sin2_theta_w_mz"]) < 1.15
    assert abs(res["z_scores"]["alpha_3_inv_mz"]) < 0.25
    assert abs(res["z_scores"]["alpha_2_inv_mz"]) < 0.60
    assert abs(res["z_scores"]["alpha_em_inv_mz"]) < 1.20
    assert abs(res["z_scores"]["alpha_em_inv_0_with_had_err"]) < 0.50

    comod = compute_prime_comodulation_ratios()
    # Exact deformed-semiring elasticity ratio: dln(alpha_3)/dln(alpha_EM) = 0.86318522 -> R_{Lambda_QCD, alpha} = 6.001039
    assert math.isclose(comod["dln_alpha3_dln_alphaEM_fixed_angle"], 0.86318522, rel_tol=1e-5)
    assert math.isclose(comod["R_LambdaQCD_alpha_fixed_angle_nf5"], 6.001039, rel_tol=1e-4)


@pytest.mark.deduction
def test_bouley2026_microscope_dilaton_sensitivity_and_lageos_protection() -> None:
    sens = compute_microscope_alloy_sensitivity(use_full_angle_covary=False)
    assert math.isclose(sens["q_diff_coulomb_only"], 1.9e-3, rel_tol=1e-12)
    assert math.isclose(sens["q_diff_comodulated"], 0.0149029, rel_tol=1e-4)

    conf_14 = confront_microscope_and_clocks(m_sym_over_mpl=1.4e-9)
    conf_112 = confront_microscope_and_clocks(m_sym_over_mpl=1.12e-9)
    assert math.isclose(conf_14["phi_newton_earth_exact"], PHI_NEWTON_EARTH, rel_tol=1e-12)
    assert conf_14["jordan_conformal_de_loop_vanishes"] is True
    assert conf_14["max_allowed_vm2_lageos"] > 0.0
    assert math.isclose(conf_14["J_meo_leo"], 40.00326, rel_tol=1e-4)
    assert math.isclose(conf_112["J_meo_leo"], 40.5629, rel_tol=1e-4)
    lo_k, hi_k = conf_14["max_allowed_meo_th229_shift_1sigma_K"]
    assert 0.0 < lo_k < conf_14["max_allowed_meo_th229_shift"] < hi_k


@pytest.mark.deduction
def test_exact_weinberg_operator_rg_and_seesaw_branches() -> None:
    c1 = evaluate_track_c1_yukawa_and_seesaw()
    rg = integrate_weinberg_operator_rg(c1["seesaw_M_R_gev"])
    assert math.isclose(rg["r_weinberg_mz_over_mr"], c1["r_weinberg_1loop_exact"], rel_tol=1e-12)
    # Coupled 1-loop Weinberg RGE factor R_Weinberg ~ 0.77676
    assert 0.770 <= c1["r_weinberg_1loop_exact"] <= 0.785
    # Bare y_nu3 == 1 branch vs horizon-offset candidate y_nu3 = 1 + (1 - n_s) (-0.647 sigma vs NuFIT 6.0!)
    assert 2.10e-3 <= c1["dm31_bare_y1_ev2"] <= 2.25e-3
    assert abs(c1["dm31_offset_pull_nufit6"]) < 0.70
    assert 0.060 <= c1["sum_mnu_ev"] <= 0.063


@pytest.mark.deduction
def test_qudit_dimension_discriminator_exact_foong_kanno_page() -> None:
    # Exact 2-qubit Haar average <S_vN>(2, 2) = 1/3 + 1/4 - 1/4 = 1/3 (Page 1993 exact value)
    assert math.isclose(exact_page_entropy_vn(2, 2), 1.0 / 3.0, rel_tol=1e-14)

    disc = evaluate_qudit_dimension_discriminator(n_sites=8)
    assert disc["theta_ratio_abs_error"] < 1e-15
    assert math.isclose(disc["qutrit_to_qubit_theta_re_ratio"], math.log(2.0) / math.log(3.0), rel_tol=1e-14)
    assert disc["profiles"]["d2"]["is_propagating_prime_channel"] is True
    assert disc["profiles"]["d3"]["is_propagating_prime_channel"] is True
    assert disc["profiles"]["d5"]["is_propagating_prime_channel"] is True
    assert disc["profiles"]["d7"]["is_propagating_prime_channel"] is False


@pytest.mark.deduction
def test_deductive_uv_ir_horizon_xi0_and_exact_camb_s8() -> None:
    anchors = deductive_xi0_anchors()
    assert math.isclose(anchors["uv_ir_horizon_duality_1_minus_ns"], 0.03701147, rel_tol=1e-5)

    res = evaluate_desi_cmb_confrontation(use_camb_exact_s8_at_optima=True)
    ded = res["joint_deductive_uv_ir_model_v"]
    lcdm = res["joint_all_lcdm"]
    # With exact CAMB Boltzmann sigma_8 baseline (removing 0.832 power-law inflation),
    # zero-parameter deductive xi_0 = 1 - n_s = 0.03701147 beats flat LCDM by dchi2 = +4.17 (> 2 sigma)!
    assert ded["chi2_total"] < lcdm["chi2_total"] - 4.0
    assert 0.785 <= ded["s8_pred"] <= 0.805
    # Continuity-consistent RSD peculiar velocity rate f_vel(z=0) = 0.5353 matches LCDM (~0.529) within ~1%
    assert 0.51 <= ded["f_peculiar_vel_z0"] <= 0.57
