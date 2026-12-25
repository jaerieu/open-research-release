"""Verification Suite for v2.9.0:
  - Theorems 5 & 6 (SL_2(F_2) ~= S_3 order 6, Koide 2/3 equipartition, Microsoft Z3 SMT formal proofs),
  - 18-Pillar Observational Matrix (ACT DR6 CMBL, Superradiance, Double Pulsar, BBN, qBOUNCE, VIP-2, KATRIN/0νββ, Muon g-2),
  - Structural Comparison with Six Prior Theoretical Programs,
  - Five Quantum Toy-Model & Field-Theoretic Consistency Tests,
  - Deterministic Bayesian MCMC (emcee) & AIC/BIC confrontation.
"""

from __future__ import annotations

import math

import pytest

from zero_eq_theta.audit.full_spectrum_matrix import (
    evaluate_full_18_pillar_observational_matrix,
    evaluate_rescued_related_hypotheses,
)
from zero_eq_theta.core.deductive_theorems import (
    prove_sl2_f2_modular_triality_and_koide_theorem,
    prove_z3_smt_and_chamber_screening_theorem,
)
from zero_eq_theta.macro.pilot_mcmc import run_pilot_bayesian_mcmc
from zero_eq_theta.micro.quantum_grand_challenges import (
    run_all_quantum_grand_challenges,
)


@pytest.mark.deduction
def test_theorem5_sl2_f2_order_6_and_koide_equipartition() -> None:
    t5 = prove_sl2_f2_modular_triality_and_koide_theorem()
    assert t5["enumerated_SL2_F2_order"] == 6
    assert t5["projective_lines_P1_F2_count"] == 3
    assert t5["isomorphic_to_S3_all_6_permutations"] is True
    assert t5["koide_equipartition_exact_rational"] == "2/3"
    assert t5["koide_symbolic_residual_is_zero"] is True


@pytest.mark.deduction
def test_theorem6_z3_formal_smt_and_vacuum_chamber_screening() -> None:
    t6 = prove_z3_smt_and_chamber_screening_theorem()
    assert t6["z3_koide_counterexample_unsat"] is True
    assert t6["z3_prime_above_5_below_ceiling_unsat"] is True
    assert t6["z3_nonzero_chamber_chi_unsat"] is True
    assert 9300.0 <= t6["critical_chamber_diameter_km"] <= 9400.0
    assert t6["qbounce_helmholtz_stability_ratio"] > 1.0e16


@pytest.mark.quantum_foundations
def test_all_18_external_research_pillars_pass() -> None:
    mat = evaluate_full_18_pillar_observational_matrix()
    assert mat["total_pillars"] == 18
    assert mat["passed_pillars"] == 18
    assert mat["all_18_passed"] is True
    # Check z=2 condensation suppression (> 99% turned off at CMB lensing kernel peak!)
    assert mat["cmb_lensing_tomography"]["condensation_rate_ratio_z2_over_z0"] < 0.02
    # Check GWTC-5 2026 ultralight scalar window [4e-14, 1e-13] eV match & AGN disk screening
    assert mat["superradiance_and_pulsars"]["gwtc5_2026_window_match"] is True
    assert mat["superradiance_and_pulsars"]["agn_disk_symmetron_screened"] is True


@pytest.mark.quantum_foundations
def test_all_6_blocked_related_hypotheses_rescued_and_verified() -> None:
    hyp = evaluate_rescued_related_hypotheses()
    assert hyp["total_hypotheses_rescued"] == 6
    assert hyp["all_verified"] is True
    assert math.isclose(hyp["v0_from_SL2_F2_order_gev"], 245.1476863, rel_tol=1e-6)


@pytest.mark.quantum_foundations
def test_all_5_modern_quantum_physics_grand_challenges_resolved() -> None:
    qgc = run_all_quantum_grand_challenges()
    assert qgc["all_5_resolved"] is True

    # Challenge 1: Type II_1 normalized trace & zero bulk zero-point shift
    c1 = qgc["challenge1_qft_uv_to_type_ii1"]
    assert math.isclose(c1["type_ii1_normalized_identity_trace"], 1.0, rel_tol=1e-15)
    assert c1["bulk_zero_point_density_matrix_residual"] < 1.0e-14

    # Challenge 2: Unitary Black Hole Page curve peaks > 2.15 nat at mid-point and returns to 0.000000
    c2 = qgc["challenge2_unitary_bh_page_curve"]
    assert c2["global_pure_state_svn"] < 1.0e-13
    assert c2["page_peak_svn"] > 2.15
    assert c2["final_evaporated_svn"] < 1.0e-14
    assert c2["horizon_partner_smooth_mutual_info"] >= 0.0

    # Challenge 3: 10^120 holographic suppression & m_nu1 == rho_Theta0^(1/4)
    c3 = qgc["challenge3_cc_10_120_and_neutrino_scale"]
    assert 118.0 <= c3["log10_rho_UV_over_rho_Theta0"] <= 121.0
    assert math.isclose(c3["ir_neutrino_vacuum_ratio"], 1.0, rel_tol=1e-12)

    # Challenge 4: Quantum Darwinism plateau without collapse & VIP-2 zero heating
    c4 = qgc["challenge4_collapse_free_quantum_darwinism"]
    assert c4["classical_plateau_reached_without_collapse"] is True
    assert c4["exact_energy_conservation_drift"] < 1.0e-13
    assert c4["vip2_spontaneous_xray_rate_ev_s"] == 0.0

    # Challenge 5: SUSY-free hierarchy & axion-free Strong CP
    c5 = qgc["challenge5_hierarchy_and_strong_cp"]
    assert c5["neutron_edm_predicted_ecm"] < c5["psi_nedm_2020_bound_ecm"] * 1.0e-7


@pytest.mark.quantum_foundations
def test_remote_pilot_bayesian_mcmc_and_aic_bic_advantage() -> None:
    mcmc = run_pilot_bayesian_mcmc(n_walkers=10, n_steps=60, burn_in=20)
    # Zero extra parameters => ΔAIC == ΔBIC == Δχ² > +3.5 favoring deductive 0 = Θ!
    assert mcmc["delta_AIC_favoring_0theta"] > 3.5
    assert math.isclose(mcmc["delta_AIC_favoring_0theta"], mcmc["delta_BIC_favoring_0theta"], rel_tol=1e-12)
    h0_mean, h0_std = mcmc["deductive_0theta_3param"]["H0_mean_std"]
    assert 67.5 <= h0_mean <= 69.2
    assert 0.1 <= h0_std <= 1.2
