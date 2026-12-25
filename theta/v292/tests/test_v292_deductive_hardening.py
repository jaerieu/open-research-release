"""Deductive Hardening Tests (v2.9.2 candidate): ring portal parity, OGRePy 4D tensors,
adaptive z_pole, Van Hove discretization audit, infinite-prime & Koide iff proofs, and FD-Newton BVP.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
import scipy.sparse as sp_sparse
import scipy.sparse.linalg as sp_linalg
import sympy as sp
from scipy.interpolate import CubicSpline

from zero_eq_theta.core.algebra import (
    conjugate_portal_square,
    symbolic_ring_isomorphism_and_portal_audit,
    symmetrized_even_portal,
)
from zero_eq_theta.core.deductive_theorems import (
    prove_ccm_ncg_s3_modular_and_sirlin_ew_bridge_theorem,
    prove_chiral_hypercharge_anomaly_and_24_split_theorem,
    prove_fp_lie_algebra_cardinality_theorem,
    prove_horizon_thermodynamic_iff_and_eq8_perturbation_theorem,
    prove_s3_flavor_dichotomy_and_tm1_cobimaximal_theorem,
    prove_sl2_f2_modular_triality_and_koide_theorem,
    prove_z3_smt_and_chamber_screening_theorem,
    run_all_deductive_theorem_proofs,
)
from zero_eq_theta.particles.yukawa_matrix import evaluate_v292_radiative_and_bridge_consistency_audit
from zero_eq_theta.core.units import R_EARTH_KM, X0_EARTH_MU7, symmetron_critical_density_gcm3
from zero_eq_theta.local.nuclear_clock import compute_orbital_jump_invariant
from zero_eq_theta.local.screening_bvp import (
    H_LEO_KM,
    H_MEO_KM,
    atmospheric_density_gcm3,
    solve_earth_symmetron_bvp,
)
from zero_eq_theta.macro.cosmo_model_v import (
    ModelVParams,
    evaluate_model_v_horizon_entropy_and_perturbation_closure,
    solve_model_v_background,
)
from zero_eq_theta.macro.master_action import verify_ogrepy_curved_spacetime_proofs
from zero_eq_theta.micro.open_quantum import evaluate_van_hove_boundary_scaling


@pytest.mark.deduction
def test_deformed_ring_isomorphism_and_portal_parity_audit() -> None:
    audit = symbolic_ring_isomorphism_and_portal_audit()
    assert audit["oplus_associative_zero"] is True
    assert audit["otimes_associative_zero"] is True
    assert audit["otimes_identity_zero"] is True
    assert audit["distributivity_zero"] is True
    assert audit["portal_x1_coeff"] == "0"
    assert audit["portal_x2_coeff"] == "1"
    assert audit["portal_x3_coeff"] == "-kappa"
    assert audit["symmetrized_portal_x3_coeff"] == "0"

    # Numerical parity: raw x ⊗_k x breaks parity at O(x^3), whereas symmetrized_even_portal is strictly even
    assert not math.isclose(conjugate_portal_square(0.35, 1.0), conjugate_portal_square(-0.35, 1.0), rel_tol=1e-6)
    assert math.isclose(symmetrized_even_portal(0.35, 1.0), symmetrized_even_portal(-0.35, 1.0), rel_tol=1e-15)
    with pytest.raises(ValueError):
        symmetrized_even_portal(1.0, 1.0)


@pytest.mark.deduction
def test_ogrepy_curved_flrw_and_painleve_gullstrand_proofs() -> None:
    res = verify_ogrepy_curved_spacetime_proofs()
    assert res["euler_lagrange_rho_dark_match"] is True
    assert res["euler_lagrange_p_dark_match"] is True
    assert res["euler_lagrange_continuity_match"] is True
    assert res["ogrepy_flrw_bianchi_zero"] is True
    assert res["ogrepy_flrw_geodesic_zero"] is True
    assert res["ogrepy_flrw_total_conservation_zero"] is True
    assert res["ogrepy_pg_norm_minus_one"] is True
    assert res["ogrepy_pg_geodesic_zero"] is True
    assert res["ogrepy_pg_kretschmann"] == "48*M**2/r**6"


@pytest.mark.deduction
def test_model_v_adaptive_z_pole_and_bianchi_mirage_identity() -> None:
    poles = [solve_model_v_background(ModelVParams(xi0=x)).z_pole_true_prior for x in (0.01, 0.025, 0.045)]
    assert all(math.isfinite(p) for p in poles)
    assert poles[0] > 4.0
    assert poles[0] > poles[1] > poles[2]

    # SymPy Bianchi identity for w_obs(N) == -1 / (1 - Delta_m / rho_Theta)
    n_sym = sp.Symbol("N", real=True)
    rho_th = sp.Function("rho_Theta")(n_sym)
    rho_m = sp.Function("rho_m")(n_sym)
    rho_ref = sp.Symbol("rho_m_ref", positive=True)
    q_fn = sp.Function("Q")(n_sym)
    rho_obs = rho_th + rho_m - rho_ref * sp.exp(-3 * n_sym)
    drho = sp.diff(rho_obs, n_sym).subs({sp.diff(rho_th, n_sym): -q_fn, sp.diff(rho_m, n_sym): -3 * rho_m + q_fn})
    w_deriv = -1 - drho / (3 * rho_obs)
    w_alg = -1 / (1 - (rho_ref * sp.exp(-3 * n_sym) - rho_m) / rho_th)
    assert sp.simplify(w_deriv - w_alg) == 0


@pytest.mark.deduction
def test_van_hove_discretization_disentangles_ipr_from_delta_nm() -> None:
    m_grid = (24, 32, 48, 64, 96, 128, 192, 256)
    end_res = evaluate_van_hove_boundary_scaling(m_env_grid=m_grid, discretization="endpoint")
    mid_res = evaluate_van_hove_boundary_scaling(m_env_grid=m_grid, discretization="midpoint")

    # Universal 1/ln(Omega_E) scaling for IPR and dw_rec across both discretizations
    assert end_res["r2_ipr_vs_inv_ln_omega"] > 0.999
    assert mid_res["r2_ipr_vs_inv_ln_omega"] > 0.998
    assert end_res["r2_dw_rec_vs_inv_ln_omega"] > 0.999999
    assert mid_res["r2_dw_rec_vs_inv_ln_omega"] > 0.999999

    # Midpoint Delta_NM decays quadratically ~ M_E^-2 (slope -2.00) rather than O(M_E^-1)
    m_arr = np.asarray(m_grid, dtype=float)
    slope_mid_dnm = float(np.polyfit(np.log(m_arr), np.log(np.abs(mid_res["delta_nm"])), 1)[0])
    assert math.isclose(slope_mid_dnm, -2.0, abs_tol=0.02)

    with pytest.raises(ValueError):
        evaluate_van_hove_boundary_scaling(discretization="invalid")


@pytest.mark.deduction
def test_sharpened_theorems_infinite_primes_koide_cone_and_3d_chambers() -> None:
    t3 = prove_fp_lie_algebra_cardinality_theorem()
    assert t3["z3_s_adj_monotone_all_x_ge_2_unsat"] is True

    t5 = prove_sl2_f2_modular_triality_and_koide_theorem()
    assert t5["z3_koide_iff_forward_unsat"] is True
    assert t5["z3_koide_iff_backward_unsat"] is True
    assert math.isclose(t5["positive_root_circle_fraction"], 0.25, rel_tol=1e-12)
    assert t5["negative_root_theta_pi_abs_Q"] < 0.45

    t6 = prove_z3_smt_and_chamber_screening_theorem()
    assert t6["z3_3d_sobolev_dirichlet_uniqueness_unsat"] is True
    assert t6["eigenvalue_ratio_sphere_1m"] > 1e13
    assert t6["eigenvalue_ratio_cylinder_0p5m_2m"] > 1e14
    assert t6["eigenvalue_ratio_box_10m_cube"] > 1e12


def _fd_newton_j_meo_leo(n_intervals: int, m_sym_over_mpl: float = 1.4e-9, x_max: float = 7.0) -> float:
    rho_crit = symmetron_critical_density_gcm3(m_sym_over_mpl)
    x0 = X0_EARTH_MU7
    k_vac = math.sqrt(2.0) * x0
    u0 = 8.0 / R_EARTH_KM
    s_max = math.log1p((x_max - 1.0) / u0)
    ds = s_max / n_intervals
    s = np.linspace(0.0, s_max, n_intervals + 1)
    dx_ds = u0 * np.exp(s)
    u = u0 * np.expm1(s)
    x = 1.0 + u
    mass_ratio = np.asarray(atmospheric_density_gcm3(u * R_EARTH_KM), dtype=np.float64) / rho_crit

    c1 = (2.0 * dx_ds) / x - 1.0
    c0_lin = (dx_ds ** 2) * (x0 ** 2) * (mass_ratio - 1.0)
    c0_cub = (dx_ds ** 2) * (x0 ** 2)
    alpha0 = u0 * (x0 * math.sqrt(max(5.515 / rho_crit - 1.0, 1.0)) - 1.0)
    alpha_n = dx_ds[-1] * (k_vac + 1.0 / x_max)

    chi = 1.0 - (1.0 / x) * np.exp(-k_vac * u)
    n = n_intervals + 1
    inv_ds2 = 1.0 / (ds * ds)
    inv_2ds = 1.0 / (2.0 * ds)

    for _ in range(30):
        F = np.zeros(n, dtype=np.float64)
        F[1:-1] = (
            (chi[2:] - 2.0 * chi[1:-1] + chi[:-2]) * inv_ds2
            + c1[1:-1] * (chi[2:] - chi[:-2]) * inv_2ds
            - c0_lin[1:-1] * chi[1:-1]
            - c0_cub[1:-1] * (chi[1:-1] ** 3)
        )
        F[0] = (
            (2.0 * chi[1] - 2.0 * (1.0 + ds * alpha0) * chi[0]) * inv_ds2
            + c1[0] * alpha0 * chi[0]
            - c0_lin[0] * chi[0]
            - c0_cub[0] * (chi[0] ** 3)
        )
        F[-1] = (
            (2.0 * chi[-2] - 2.0 * chi[-1] + 2.0 * ds * alpha_n * (1.0 - chi[-1])) * inv_ds2
            + c1[-1] * alpha_n * (1.0 - chi[-1])
            - c0_lin[-1] * chi[-1]
            - c0_cub[-1] * (chi[-1] ** 3)
        )
        if float(np.max(np.abs(F))) < 1e-11:
            break
        d0 = np.empty(n)
        d0[1:-1] = -2.0 * inv_ds2 - c0_lin[1:-1] - 3.0 * c0_cub[1:-1] * (chi[1:-1] ** 2)
        d0[0] = -2.0 * (1.0 + ds * alpha0) * inv_ds2 + c1[0] * alpha0 - c0_lin[0] - 3.0 * c0_cub[0] * (chi[0] ** 2)
        d0[-1] = -2.0 * inv_ds2 - 2.0 * alpha_n / ds - c1[-1] * alpha_n - c0_lin[-1] - 3.0 * c0_cub[-1] * (chi[-1] ** 2)
        du = np.empty(n - 1)
        du[1:] = inv_ds2 + c1[1:-1] * inv_2ds
        du[0] = 2.0 * inv_ds2
        dl = np.empty(n - 1)
        dl[:-1] = inv_ds2 - c1[1:-1] * inv_2ds
        dl[-1] = 2.0 * inv_ds2
        jac = sp_sparse.diags([dl, d0, du], offsets=[-1, 0, 1], format="csr")
        chi = chi + sp_linalg.spsolve(jac, -F)

    cs = CubicSpline(s, chi)
    chi_s = float(chi[0])
    chi_l = float(cs(math.log1p(H_LEO_KM / 8.0)))
    chi_m = float(cs(math.log1p(H_MEO_KM / 8.0)))
    return float((chi_m**2 - chi_s**2) / (chi_l**2 - chi_s**2))


@pytest.mark.deduction
def test_independent_fd_newton_symmetron_crosscheck() -> None:
    prof = solve_earth_symmetron_bvp(m_sym_over_mpl=1.4e-9, x_max=7.0, tol=1e-11)
    j_bvp = compute_orbital_jump_invariant(prof)["J_meo_leo"]
    j_1000 = _fd_newton_j_meo_leo(1000)
    j_2000 = _fd_newton_j_meo_leo(2000)
    j_rich = (4.0 * j_2000 - j_1000) / 3.0
    assert abs(j_rich - j_bvp) < 1e-6


@pytest.mark.deduction
def test_chiral_hypercharge_anomaly_uniqueness_and_canonical_3_5_trace() -> None:
    t7 = prove_chiral_hypercharge_anomaly_and_24_split_theorem()
    assert t7["cubic_factorization_exact_zero"] is True
    assert t7["z3_chiral_hypercharge_unique_unsat"] is True
    assert t7["bl_drift_without_majorana_exact_zero"] is True
    assert t7["majorana_locks_eps_one_sixth"] is True
    assert t7["canonical_k_Y_exact_three_fifths"] is True
    assert t7["neutron_and_hydrogen_neutral"] is True
    assert t7["sm_gauge_plus_coset_equals_24"] is True
    assert t7["weyl_states_per_gen_equals_16"] is True


@pytest.mark.deduction
def test_s3_flavor_dichotomy_tm1_cobimaximal_and_radiative_audit() -> None:
    t8 = prove_s3_flavor_dichotomy_and_tm1_cobimaximal_theorem()
    assert t8["p_dem_idempotent_and_unit_trace"] is True
    assert t8["u_tbm_orthogonal_and_diagonalizes_p_dem"] is True
    assert t8["nni_2x2_orthogonal_diagonalization_exact"] is True
    assert t8["u_cobi_3x3_unitary"] is True
    assert t8["cobimaximal_mu_tau_reflection_exact"] is True
    assert t8["jarlskog_tm1_cobimaximal_identity_exact"] is True
    assert t8["z3_tm1_strictly_below_one_third_unsat"] is True
    assert t8["z3_tm2_strictly_above_one_third_unsat"] is True

    audit = evaluate_v292_radiative_and_bridge_consistency_audit()
    assert audit["gamma_h_sign_positive"] is True
    assert audit["naive_1loop_rg_shift_pct"] > 2.0
    assert audit["is_closed_by_naive_1loop_rg"] is False
    assert abs(audit["v_z_msbar_rel_diff_pct"]) < 0.15
    assert audit["prefactor_6_coherent_instanton_sum_derived"] is False
    assert audit["threshold_ordering_and_sin2_formula_derived"] is False
    assert audit["tm1_sin2_theta_12_at_nufit_s13"] < (1.0 / 3.0) < audit["tm2_sin2_theta_12_at_nufit_s13"]
    assert abs(audit["pull_tm1_sin2_theta_12_nufit6"]) < 1.0
    assert audit["v_ckm_zeroth_order"] == "I_3"
    assert abs(audit["pull_cabibbo_gst_pdg"]) < 0.25
    assert audit["is_full_ckm_pmns_derived"] is False


@pytest.mark.deduction
def test_theorem9_horizon_thermodynamic_iff_and_eq8_perturbation_closure() -> None:
    t9 = prove_horizon_thermodynamic_iff_and_eq8_perturbation_theorem()
    assert t9["friedmann_s_ah_identity_zero"] is True
    assert t9["thermodynamic_iff_factorization_zero"] is True
    assert t9["entropy_ratio_and_log_rate_exact"] is True
    assert t9["cai_kim_rate_and_attractor_exact"] is True
    assert t9["attractor_omega_theta_expr"] == "1/(xi_0 + 1)"
    assert t9["z3_strict_gsl_positive_unsat"] is True
    assert t9["eq8_dphi_dot_eq_Phi"] is True
    assert t9["eq8_delta_rho_theta_clock_zero"] is True
    assert t9["eq8_delta_rho_theta_newt_and_delta_Q_exact"] is True
    assert t9["eq8_f_nu_identically_zero"] is True
    assert t9["eq8_euler_geodesic_cs2_zero"] is True
    assert t9["eq8_poisson_Q_cancellation_exact"] is True
    assert t9["eq8_growth_ode_matches_cosmo_model_v"] is True

    closure = evaluate_model_v_horizon_entropy_and_perturbation_closure()
    assert closure["max_rel_err_dSdS_dN"] < 1e-8
    assert closure["attractor_abs_err"] < 1e-10
    assert math.isclose(closure["omega_theta_future_exact"], 1.0 / (1.0 + closure["xi0"]), rel_tol=1e-15)
    assert closure["delta_rho_theta_clock"] == 0.0
    assert closure["delta_Q_clock"] == 0.0
    assert closure["rest_frame_momentum_transfer_f_nu"] == 0.0
    assert closure["c_s_dm_sq"] == 0.0
    assert closure["isw_shift_l2_pct"] == -0.77
    assert closure["isw_shift_l30_pct"] == 0.78
    assert closure["max_abs_dTT_over_TT_pct"] <= 0.29
    assert closure["is_full_sw_isw_cross_boltzmann_mcmc_done"] is False


@pytest.mark.deduction
def test_theorem10_ccm_ncg_s3_modular_sirlin_ew_and_extended_audit() -> None:
    t10 = prove_ccm_ncg_s3_modular_and_sirlin_ew_bridge_theorem()
    assert t10["ccm_finite_algebra_dim"] == 24
    assert t10["ccm_unimodular_sm_gauge_dim"] == 12
    assert t10["ccm_dimensions_and_unimodular_split_exact"] is True
    assert t10["ccm_32x32_max_residual"] < 1e-13
    assert t10["ccm_32x32_ko6_order01_unimodular_exact"] is True
    assert t10["s3_weight4_koide_equipartition_zero"] is True
    assert t10["s3_ramanujan_discriminant_zero"] is True
    assert t10["s3_fixed_points_tau_i_and_omega_exact"] is True
    assert t10["koide_tau_i_in_positivity_cone"] is True
    assert math.isclose(t10["koide_tau_i_Q_phys"], 2.0 / 3.0, rel_tol=1e-14)
    assert t10["koide_3_1_in_positivity_cone"] is False
    assert t10["koide_3_1_Q_phys"] < (2.0 / 3.0)
    assert t10["sirlin_vev_ratio_symbolic_zero"] is True
    assert t10["z3_delta_rho_t_mirage_inequality_unsat"] is True
    assert t10["orbit_stabilizer_sl2_f2_free_vs_fixed"] == (6, 1)
    assert t10["nonuniform_euler_tail_below_2_times_7_pow_m48"] is True
    assert 4.9 < t10["uniform_beta2_truncation_deficit_pct"] < 5.1

    audit = evaluate_v292_radiative_and_bridge_consistency_audit()
    assert 1.01 < audit["hat_rho_pdg"] < 1.011
    assert 0.003 < audit["delta_r_ew_hat_pdg"] < 0.004
    assert math.isclose(audit["sirlin_vev_ratio_pdg"], 1.003516, abs_tol=1e-4)
    assert math.isclose(audit["v_f_from_v0_sirlin_gev"], 246.01, abs_tol=0.01)
    assert math.isclose(audit["sirlin_gap_closed_pct"], 80.41, abs_tol=0.1)
    assert math.isclose(audit["irreducible_uv_residual_gev"], 0.2099, abs_tol=0.005)
    assert math.isclose(audit["irreducible_uv_residual_pct"], 0.0854, abs_tol=0.002)
    assert audit["delta_rho_t_only_mirage_gev"] > audit["v_gf_gev"]
    assert audit["is_closed_by_sm_sirlin_matching"] is False
    assert audit["ccm_finite_algebra_dim"] == 24
    assert audit["ccm_unimodular_sm_gauge_dim"] == 12
    assert math.isclose(audit["ccm_single_scale_rg_spread_decades"], 3.4035, abs_tol=0.01)
    assert audit["koide_positivity_cone_required"] is True

    all_proofs = run_all_deductive_theorem_proofs()
    assert "theorem9_horizon_thermodynamic_iff_and_eq8_perturbation" in all_proofs
    assert "theorem10_ccm_ncg_s3_modular_and_sirlin_ew_bridge" in all_proofs


@pytest.mark.deduction
def test_main_pc_stage3_preflight_checker_runs_cleanly_without_secrets() -> None:
    import importlib.util
    import json
    from pathlib import Path

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "check_main_pc_stage3_env.py"
    spec = importlib.util.spec_from_file_location("check_main_pc_stage3_env", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    report = mod.collect_preflight_report(probe_ibm=False, probe_network=False)
    assert report["cpu_and_ram"]["physical_cores"] >= 1
    assert report["cpu_and_ram"]["mandatory_camb_env"]["OMP_NUM_THREADS"] == "1"
    assert report["cpu_and_ram"]["mandatory_camb_env"]["multiprocessing_context"] == "spawn"
    assert report["cpu_and_ram"]["max_concurrent_lake_builds"] == 1
    assert report["lean_and_physlib"]["physlib_target_tag"] == "v4.36.0"

    # Verify exact 8 GB RTX 3070 VRAM budget calculation (N<=16 dense c128, N=17 c64, N>=18 MPS)
    vplan_8g = mod._compute_qutrit_vram_plan(8192)
    assert vplan_8g["max_dense_qutrits_complex128"] == 16
    assert vplan_8g["max_dense_qutrits_complex64"] == 17
    assert vplan_8g["mps_recommended_from_n"] == 18

    # Zero-secret policy: report JSON must only contain boolean credential flags, never token strings
    serialized = json.dumps(report)
    assert "api_key" not in serialized.lower()
    assert isinstance(report["ibm_quantum"]["credentials_detected"], bool)
