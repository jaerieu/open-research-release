module

public import ThetaV3.CoreTier1
public import ThetaV3.CoreTier2Calculus
public import ThetaV3.DeformedSemiring
public import ThetaV3.PrimeGaugeKoide
public import ThetaV3.CosmoAndScreening
public import ThetaV3.FailureRegimes
public import ThetaV3.CurvedGravityAndAction
public import ThetaV3.ModelVDynamics
public import ThetaV3.QuantumFoundations
public import ThetaV3.GaugeMetroAndSpectral
public import ThetaV3.MasterBridge
public import ThetaV3.FlavorAndAnomaly
public import ThetaV3.HorizonPerturbationBridge
public import ThetaV3.SpectralModularBridge
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public theorem nonvacuity_tier1_witnesses :
    ((3 / 8 : ℝ) = ((1 : ℝ) ^ 2 / (2 * 1)) * (1 - (1 / 2 : ℝ) ^ 2) ∧ (0 : ℝ) < 3 / 8) ∧
    ((1 / 5 : ℝ) + 4 / 5 = 1) ∧
    ((1 / (2 : ℝ) ^ 2) * ((7 + 2 * 5 / (3 : ℝ)) ^ 2 - (7 ^ 2 + 2 * (5 / (3 : ℝ)) ^ 2)) =
      (2 / ((2 : ℝ) ^ 2 * (3 : ℝ) ^ 2)) * (2 * 3 * 5 * 7 + (5 : ℝ) ^ 2)) ∧
    ((Real.log 5 / (2 * 3)) * ((2 * 3) / (4 * Real.pi ^ 2)) = Real.log 5 / (4 * Real.pi ^ 2)) :=
  ⟨(doran_donut_buffer_inequalities 1 1 1 2 3 (5 / 4) (3 / 8) (1 / 8) (5 / 3)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num)).1,
   (clock_duality_and_curvature_cancellation.1 5 3 (1 / 5) (4 / 5)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num)).1,
   clock_duality_and_curvature_cancellation.2 2 3 5 7 (by norm_num) (by norm_num),
   boltzmann_echo_invariant 2 3 5 (Real.log 5 / (2 * 3)) ((2 * 3) / (4 * Real.pi ^ 2))
      (by norm_num) (by norm_num) (by norm_num) rfl rfl⟩

public theorem nonvacuity_tier2_and_pillars_witnesses :
    doran_delta 1 1 1 2 4 1 3 < 0 ∧
    (0 < 1 / Real.log 3) ∧
    (Real.rpow 2 4 * Real.rpow 2 (-2 : ℝ) * Real.rpow 2 (-2 : ℝ) = 1) ∧
    (phi_k_inv 1 (phi_k 1 1) = 1) ∧
    (otimes_k 1 1 (oplus_k 1 2 3) = oplus_k 1 (otimes_k 1 1 2) (otimes_k 1 1 3)) ∧
    HasDerivAt (fun x => otimes_k 1 x x) 0 0 ∧
    (5 = 2 ∨ 5 = 3 ∨ 5 = 5) ∧
    (((2 : ℝ) ^ 2 - 1) * Real.log 2 < ((3 : ℝ) ^ 2 - 1) * Real.log 3) ∧
    (Fintype.card { M : Matrix (Fin (2 + 1)) (Fin (2 + 1)) (ZMod 3) // Matrix.trace M = 0 } = 6561) ∧
    (Fintype.card { M : Matrix (Fin 2) (Fin 2) (ZMod 2) // Matrix.det M = 1 } = 6) ∧
    (((koide_root 5 3 4 0) ^ 2 + (koide_root 5 3 4 1) ^ 2 + (koide_root 5 3 4 2) ^ 2) /
      (koide_root 5 3 4 0 + koide_root 5 3 4 1 + koide_root 5 3 4 2) ^ 2 = 2 / 3) ∧
    HasDerivAt (fun s : ℝ => s + 5 + 2 * s + (-3 * s)) (-3 * 0 * (0 + 5 + (4 / 3) * (2 * 0))) 0 ∧
    HasDerivAt (fun chi : ℝ => Real.log (1 + chi ^ 2 / (2 * (1 : ℝ) ^ 2))) 0 0 ∧
    (-(3 : ℝ) / (3 - 1) < -1) ∧
    ((0 : ℝ) = 0 ∧ (0 : ℝ) = 0) :=
  ⟨(doran_smooth_horizon_calculus 1 1 1 2 4 1
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)).2.2.2.2
      3 (by norm_num) (by norm_num),
   (type_ii1_entropy_elasticity_and_telescoping.1 3 (by norm_num)).2.2,
   (maxwell_4d_conformal_uniqueness 2 4 (by norm_num) (by norm_num)).mpr rfl,
   (phi_k_bijection 1 (by norm_num)).2 1 (by norm_num),
   (deformed_commutative_ring_laws 1 1 2 3 (by norm_num) (by norm_num) (by norm_num) (by norm_num)).2.2.2.2,
   (two_leg_portal_zero_linear_coupling_and_parity 1 (by norm_num)).2.1,
   (prime_waveguide_selects_2_3_5 5 (by decide)).mp (by decide),
   adjoint_capacity_strict_mono 2 3 (by norm_num) (by norm_num),
   (sl_succ_zmod_traceless_card 3 2).trans (by norm_num),
   sl2_f2_card_eq_six,
   ((koide_two_thirds_iff_equipartition 5 3 4).2.2 (by norm_num)).mpr (by norm_num),
   flrw_covariant_bianchi_conservation
      (fun s => s) (fun _ => 5) (fun s => 2 * s) (fun s => -3 * s) 0 1 2 0
      ((hasDerivAt_id (0 : ℝ)).congr_deriv (by norm_num))
      ((hasDerivAt_const (0 : ℝ) (5 : ℝ)).congr_deriv (by norm_num))
      (((hasDerivAt_id (0 : ℝ)).const_mul 2).congr_deriv (by norm_num))
      (((hasDerivAt_id (0 : ℝ)).const_mul (-3)).congr_deriv (by norm_num)),
   (dark_sector_horndeski_and_jordan_isolation 1 1 1 0 (by norm_num) (by norm_num) (by norm_num)).2.2.2,
   (model_v_apparent_eos_phantom_crossing 3 1 (by norm_num) (by norm_num) (by norm_num)).2,
   helmholtz_dirichlet_chamber_screening.2 2 1 1 0 0 0
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)⟩

public theorem nonvacuity_failure_regimes_witnesses :
    ((-5 / 8 : ℝ) < 0) ∧
    (0 < doran_mass_deriv 1 1 1 2 3 (1 / 4) (5 / 2)) ∧
    (doran_mass_deriv 1 1 1 2 3 1 3 < 0) ∧
    ((-(1 / 2 : ℝ)) * (3 / 2) < 0) ∧
    (Real.rpow 2 5 * Real.rpow 2 (-2 : ℝ) * Real.rpow 2 (-2 : ℝ) ≠ 1) ∧
    (otimes_k 1 (1 / 2) (1 / 2) ≠ otimes_k 1 (-(1 / 2)) (-(1 / 2))) ∧
    ¬ (7 ^ 2 - 1 ≤ 24) ∧
    ((|koide_root 1 (-1) 0 0| ^ 2 + |koide_root 1 (-1) 0 1| ^ 2 + |koide_root 1 (-1) 0 2| ^ 2) /
      (|koide_root 1 (-1) 0 0| + |koide_root 1 (-1) 0 1| + |koide_root 1 (-1) 0 2|) ^ 2 < 2 / 3) ∧
    (0 < -(1 : ℝ) / (1 - 2)) ∧
    (0 < Real.sqrt ((2 - 1) / (1 : ℝ))) ∧
    (((1 : ℝ) ^ 2 / 2) / ((1 : ℝ) ^ 2 / 2 - 2 * 3 * deriv (fun _ : ℝ => (1 : ℝ) ^ 2 / 2) 3) - 1 = 0) ∧
    (0 < 4 * (1 : ℝ) ^ 3 / (3 * ((0 : ℕ) + 1))) :=
  ⟨(doran_overextremal_and_overpumped_failure.1 1 1 3 2 (13 / 4) (-5 / 8)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num)
      (by norm_num) (by norm_num)).2.1 (by norm_num),
   (doran_overextremal_and_overpumped_failure.2 1 1 1 2 3 (1 / 4)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)).2.1
      (by norm_num) (by norm_num) (5 / 2) (by norm_num) (by norm_num),
   (doran_overextremal_and_overpumped_failure.2 1 1 1 2 3 1
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)).2.2
      (by norm_num),
   ((clock_duality_superluminal_failure 1 2 (-(1 / 2)) (3 / 2)
      (by norm_num) (by norm_num) (by norm_num)).2 (by norm_num)).1,
   maxwell_non4d_conformal_failure 2 5 (by norm_num) (by norm_num) (by norm_num),
   (raw_portal_z2_parity_failure 1 (1 / 2) (by norm_num) (by norm_num)).2 (by norm_num),
   ((evanescent_primes_fail_waveguide 7 (by decide)).1).mp (by decide),
   (koide_negative_root_branch_failure.2 1 (by norm_num)).2,
   model_v_pole_and_supercritical_unscreening.1 1 2 (by norm_num) (by norm_num),
   (model_v_pole_and_supercritical_unscreening.2.1 1 2 1 (by norm_num) (by norm_num)).1,
   model_v_pole_and_supercritical_unscreening.2.2 1 3 (by norm_num),
   (van_hove_endpoint_artifact_vs_midpoint 1 (by norm_num) 0).1.2⟩

public theorem nonvacuity_complete_extensions_witnesses :
    (phi_k 1 0 = 0) ∧
    (∀ α : Fin 2, ∑ μ : Fin 2, (fun _ : Fin 2 => (1 : ℝ)) μ *
      cov_deriv_u (fun _ => 0) (fun _ _ => 0) (fun _ _ _ => 0) μ α = 0) ∧
    (Matrix.det (g_pg 2) = -1) ∧
    (u1d_dirichlet 1 0 = 0 ∧ u1d_dirichlet 1 1 = 0) ∧
    (model_v_f_theta (1 / 3) (3 / 4) 0 = 0 ∧ model_v_f_r (3 / 4) 0 = 0) ∧
    (tr_ii1 (1 : Matrix (Fin 2) (Fin 2) ℂ) = 1) ∧
    (quantum_expect (1 : Matrix (Fin 2) (Fin 2) ℂ) (Matrix.mulVec 1 ![1, 0]) =
      quantum_expect (1 : Matrix (Fin 2) (Fin 2) ℂ) ![1, 0]) ∧
    (0 < Real.log 2 / Real.log 3 ∧ Real.log 2 / Real.log 3 < 1) ∧
    (Fintype.card P1F2 = 3 ∧ Fintype.card (Equiv.Perm P1F2) = 6) ∧
    (10 = 1 + ((Finset.Icc 1 10).filter Nat.Prime).card +
      ((Finset.Icc 1 10).filter (fun k => 2 ≤ k ∧ ¬ Nat.Prime k)).card) ∧
    (1 < 3 * Real.log 2 ∧ 50 < 48 * Real.log 7 - 24 * Real.log 5) ∧
    (2 * (1 : ℝ) ^ 2 = (Real.sqrt 2 * 1) ^ 2) ∧
    (((1 / 2 : ℝ) - (1 / 2 : ℝ) / 2 = 1 / 4)) ∧
    (4 * Fintype.card (Equiv.Perm P1F2) = 24 ∧
      54 < 48 * Real.log 7 - 24 * Real.log 5 ∧
      48 * Real.log 7 - 24 * Real.log 5 < 56) ∧
    (horndeski_alpha_T ((1 : ℝ) ^ 2 / 2) 0 0 0 1 1 1 2 = 0 ∧
      horndeski_alpha_T 10 0 0 1 1 1 1 2 ≠ 0) :=
  ⟨(lie_invariant_one_form_ode_uniqueness 1 (by norm_num)).2.1.1,
   (torsion_free_unit_gradient_geodesic (n := 2) (fun _ => 0) (fun _ _ => 0) (fun _ _ _ => 0)
      (fun _ _ => rfl) (fun _ _ _ => rfl)).2 (fun _ => 1) (fun _ => by simp [cov_deriv_u]),
   (painleve_gullstrand_metric_and_kretschmann.1 2).1,
   ⟨(dirichlet_3d_cavity_helmholtz_eigenmode.1 1 (by norm_num)).1,
    (dirichlet_3d_cavity_helmholtz_eigenmode.1 1 (by norm_num)).2.1⟩,
   ((model_v_simplex_invariance_and_fixed_points (1 / 3) (by norm_num)).2.2.2.1
      (3 / 4) 0 (by norm_num) (by norm_num) (by norm_num)).mpr (Or.inr (Or.inr ⟨by norm_num, rfl⟩)),
   (type_ii1_trace_and_uv_zeropoint_invariance.1 2 (by decide) 1 1).1,
   (unitary_energy_conservation_vip2_safety
      (1 : Matrix (Fin 2) (Fin 2) ℂ) 1 ![1, 0] (by simp) (by simp)).1,
   (qutrit_qubit_offset_ratio_and_van_hove_recurrence 1 (by decide) 1).2.2.2.1,
   ⟨gl2_f2_mulEquiv_perm_p1.1, gl2_f2_mulEquiv_perm_p1.2.1⟩,
   division_free_prime_counting_identity 10 (by decide),
   ⟨prime_gauge_electroweak_and_freezeout_bounds.1,
    prime_gauge_electroweak_and_freezeout_bounds.2.2.2.2.1⟩,
   (symmetron_screening_and_orbital_jump_invariance.1 0 1 1 1
      (by norm_num) (by norm_num) (by norm_num)).2.2.2,
   (lax_phillips_scattering_operator_identities.2.2 (1 / 2)).mpr rfl,
   ⟨master_integer_chain_and_uv_ir_bridge.2.1.2.2,
    master_integer_chain_and_uv_ir_bridge.2.2.2.1,
    master_integer_chain_and_uv_ir_bridge.2.2.2.2.1⟩,
   ⟨(horndeski_g4_g5_gw_speed_and_screening_hierarchy.1 1 1 1 1 2 (by norm_num)).2.2.1,
    horndeski_g4_g5_gw_speed_and_screening_hierarchy.2.1 10 1 1 1 1 2
      (by norm_num) (by norm_num) (by norm_num) (by norm_num)⟩⟩

#print axioms nonvacuity_tier1_witnesses
#print axioms nonvacuity_tier2_and_pillars_witnesses
#print axioms nonvacuity_failure_regimes_witnesses
#print axioms nonvacuity_complete_extensions_witnesses

public theorem nonvacuity_flavor_and_anomaly_witnesses :
    ((1 / 6 : ℝ) = 1 / 6 ∧ (2 / 3 : ℝ) = 2 / 3) ∧
    (anomaly_u1_cubed 0 (1 / 2) (-(1 / 2)) 0 (-(1 / 2)) (1 / 2) = 0 ∧
      ((1 / 2 + (0 : ℝ)) + 2 * (-(1 / 2) + (0 : ℝ)) ≠ 0)) ∧
    ((2 : ℝ) / (10 / 3 : ℝ) = 3 / 5) ∧
    ((O_nni 1 4 0 1) ^ 2 = (1 : ℝ) / (1 + 4)) ∧
    (cobi_mod_sq (Real.pi / 6) 0 0 = 2 / 3 ∧
      cobi_mod_sq (Real.pi / 6) 1 2 / (1 - cobi_mod_sq (Real.pi / 6) 0 2) = 1 / 2 ∧
      cobi_mod_sq 0 0 2 = 0) ∧
    ((0.01 : ℝ) <
      (3 * (0.939 : ℝ) ^ 2 - (9 / 4 : ℝ) * (0.652 : ℝ) ^ 2 - (3 / 4 : ℝ) * (0.357 : ℝ) ^ 2) /
        (16 * Real.pi ^ 2) ∧
      1 < oplus_k 1 2 2) := by
  refine ⟨⟨rfl, rfl⟩, ?_, canonical_hypercharge_normalization_and_24_split.2.2.1, ?_, ?_, ?_⟩
  · have h0 := majorana_seesaw_charge_quantization_and_bl_drift.1 0
    refine ⟨?_, (h0.2.2.2.2 (by norm_num)).1⟩
    simpa using h0.2.2.2.1
  · exact (s3_quark_ckm_identity_and_weinberg_nni_rotation.2.2 1 4 (by norm_num) (by norm_num)).2.2
  · have hc := tm1_cobimaximal_pmns_sum_rules_and_tbm_boundary.1 (Real.pi / 6)
    exact ⟨hc.2.1, hc.2.2.2.2.2.1, tm1_cobimaximal_pmns_sum_rules_and_tbm_boundary.2.2.1.1⟩
  · exact ⟨sm_higgs_anomalous_dimension_sign_and_rg_overshoot.2.1.1,
      (sm_higgs_anomalous_dimension_sign_and_rg_overshoot.2.2 2 (by norm_num)).1⟩

#print axioms nonvacuity_flavor_and_anomaly_witnesses

public theorem nonvacuity_external_bridges_witnesses :
    (S_AH_dyn 1 1 / S_dS_dyn 1 2 = 2 / 3 ∧
      0 < -(24 * Real.pi ^ 2 * (1 : ℝ) ^ 4 / (1 * (2 : ℝ) ^ 2)) *
        (-3 * (1 / 2) * 1 * 2 ^ 2 / 3)) ∧
    (3 * (1 - (2 / 3 : ℝ)) - 3 * (1 / 2) * (2 / 3) = 0 ∧
      1 - (2 / 3 : ℝ) = (1 / 2) / (1 + 1 / 2)) ∧
    (HasDerivAt (fun eps : ℝ => -((1 + eps * 1) ^ 2) / (1 + 2 * eps * 1) + 1)
        (2 * (1 - 1)) 0 ∧
      (1 + (-3 * 1 * 2 + 5) * 3) + (-5 * 3) + 3 * 1 * 2 * 3 = (1 : ℝ)) ∧
    ((2 + 4 + 2 * 3 ^ 2 = 24) ∧
      ((1 + (2 ^ 2 - 1) + 3 ^ 2) - 1 = 12) ∧
      anomaly_u1_cubed (1 / 6) (2 / 3) (-(1 / 3)) (-(1 / 2)) (-1) 0 = 0) ∧
    (rho_S_mod * rho_S_mod = 1 ∧
      0 < koide_root ((1 : ℝ) ^ 2 + (1 / Real.sqrt 3) ^ 2)
        ((1 / Real.sqrt 3) ^ 2 - 1 ^ 2) (2 * 1 * (1 / Real.sqrt 3)) 0 ∧
      ((1 : ℝ) ^ 2 + 2 ^ 2) ^ 3 - (1 ^ 3 - 3 * 1 * 2 ^ 2) ^ 2 =
        (3 * 1 ^ 2 * 2 - 2 ^ 3) ^ 2) ∧
    ((1 / (Real.sqrt 2 * (1 / Real.sqrt 2))) /
        (4 * (2 : ℝ) ^ 2 * (1 / 2) * (1 - 1 / 2) / (4 * Real.pi * (3 / (8 * Real.pi)))) =
        ((1 : ℝ) ^ 2 / ((2 : ℝ) ^ 2 * (1 - 1 / 2))) * (1 - 1 / 4) ∧
      ((1 : ℝ) ^ 2 / ((2 : ℝ) ^ 2 * (1 - 1 / 2))) * (1 - 1 / 4) <
        (1 : ℝ) ^ 2 / ((2 : ℝ) ^ 2 * (1 - 1 / 2)) ∧
      (0 : ℝ) + 0 * 1 = 0 ∧
      (0.08 : ℝ) < Real.pi ^ 2 / 6 - 25 / 16) := by
  have hm := model_v_entropy_rate_iff_vacuum_decay 1 1 2 3 (1 / 2)
    (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)
  have hc := cai_kim_apparent_horizon_attractor_iff (1 / 2) (2 / 3) (by norm_num)
  have hpi : 0 < Real.pi := Real.pi_pos
  have hs2 : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
  have hsir := sirlin_pdg_vev_ratio_nielsen_and_orbit_stabilizer.1
    1 2 (1 / Real.sqrt 2) (3 / (8 * Real.pi)) (1 / 2) (1 / 4)
    (by norm_num) (by norm_num) (by positivity) (by positivity)
    (by norm_num) (by norm_num) (by norm_num) (by
      field_simp [hpi.ne', hs2.ne']
      ring)
  refine ⟨⟨hm.1.2, hm.2.2.2 (-3 * (1 / 2) * 1 * 2 ^ 2 / 3) rfl⟩,
    ⟨hc.1.mpr (by norm_num), (hc.2.1 (by norm_num)).1⟩,
    ⟨(eq8_comoving_clock_perturbation_closure.1 1 1).1,
      eq8_comoving_clock_perturbation_closure.2.2.2 1 1 2 5 3⟩,
    ⟨ccm_finite_algebra_dim_24_and_unimodular_hypercharges.1.1,
      ccm_finite_algebra_dim_24_and_unimodular_hypercharges.2.1.1,
      ccm_finite_algebra_dim_24_and_unimodular_hypercharges.2.2.2.2.2.2.2.1⟩,
    ⟨s3_modular_koide_equipartition_and_fixed_points.2.1.1,
      (s3_modular_koide_equipartition_and_fixed_points.2.1.2.2 1 (by norm_num)).2.1,
      s3_modular_koide_equipartition_and_fixed_points.2.2.2 1 2⟩,
    ⟨hsir.1, hsir.2 (by norm_num),
      sirlin_pdg_vev_ratio_nielsen_and_orbit_stabilizer.2.1 1 1 0 0 1
        (by norm_num) (by norm_num) rfl,
      sirlin_pdg_vev_ratio_nielsen_and_orbit_stabilizer.2.2.2.2.2⟩⟩

#print axioms nonvacuity_external_bridges_witnesses
