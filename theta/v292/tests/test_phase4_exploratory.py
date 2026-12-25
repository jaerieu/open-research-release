"""Strict TDD tests for Phase 4 (Track C Exploratory Notes): Yukawa/Koide, Inflation, and Riemann Reformulation."""

from __future__ import annotations

import math

import pytest

from zero_eq_theta.exploratory.extensions import (
    evaluate_freezeout_inflation,
    verify_riemann_modular_scattering_reformulation,
)
from zero_eq_theta.particles.yukawa_matrix import evaluate_track_c1_yukawa_and_seesaw


@pytest.mark.exploratory
def test_track_c1_higgs_vev_yukawa_inversion_and_koide() -> None:
    c1 = evaluate_track_c1_yukawa_and_seesaw()
    assert c1["status"] == "exploratory_track_c1"
    # Higgs VEV v_0 = 245.15 GeV (-0.43% vs PDG 246.22 GeV)
    assert math.isclose(c1["v0_gev"], 245.15, rel_tol=1e-3)
    assert abs(c1["v0_rel_err_pct"]) < 0.5
    # First-generation inversion m_d > m_u > m_e and y_u within 2.5% of PDG MS-bar value
    assert c1["first_gen_inverted"] is True
    assert abs(c1["yu_rel_err_pct"]) < 2.5
    # Charged-lepton Koide relation holds to < 1e-5
    assert c1["koide_leptons_abs_err"] < 1e-5
    # Normal-ordering neutrino mass sum ~ 0.060..0.063 eV
    assert 0.059 <= c1["sum_mnu_ev"] <= 0.063


@pytest.mark.exploratory
def test_track_c2_freezeout_inflation_observables_and_firas_safety() -> None:
    inf = evaluate_freezeout_inflation()
    assert inf["status"] == "exploratory_track_c2"
    assert math.isclose(inf["delta_S_7_to_5"], 54.77718, rel_tol=1e-5)
    assert math.isclose(inf["n_s"], 0.96299, rel_tol=1e-4)
    assert math.isclose(inf["r_tensor"], 0.00400, rel_tol=1e-2)
    assert inf["passes_planck_1sigma"] is True
    assert inf["passes_bicep_keck"] is True
    assert inf["passes_firas"] is True
    assert inf["present_radiation_suppression"] < 1e-100


@pytest.mark.exploratory
def test_track_c3_riemann_modular_scattering_reformulation_guardrails() -> None:
    rh = verify_riemann_modular_scattering_reformulation(num_zeros=5, dps=50)
    # Guardrail: must NEVER claim deductive proof of the Riemann Hypothesis
    assert rh["is_deductive_rh_proof"] is False
    assert rh["status"] == "exploratory_operator_reformulation_only"
    # Exact symbolic & numerical operator identities
    assert rh["dilation_imag_residual_is_zero"] is True
    assert rh["phase_space_density_residual_is_zero"] is True
    assert rh["unitarity_max_err"] < 1e-35
    assert rh["xi_symmetry_max_err"] < 1e-35
    assert rh["max_pole_den_residual"] < 1e-30
    assert rh["max_horocycle_deviation"] < 1e-35
