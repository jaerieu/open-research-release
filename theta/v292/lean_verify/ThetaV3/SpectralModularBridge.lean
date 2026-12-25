module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Basic.Complex.Basic
public import Mathlib.Analysis.Real.Pi.Bounds
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
public import Mathlib.Data.Fintype.Card
public import Mathlib.Data.ZMod.Basic
public import Mathlib.GroupTheory.GroupAction.Basic
public import Mathlib.GroupTheory.GroupAction.Quotient
public import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
public import Mathlib.LinearAlgebra.Matrix.Notation
public import ThetaV3.PrimeGaugeKoide
public import ThetaV3.FlavorAndAnomaly
import all ThetaV3.PrimeGaugeKoide
import all ThetaV3.FlavorAndAnomaly
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public noncomputable def rho_S_mod : Matrix (Fin 2) (Fin 2) ℝ :=
  !![-(1 / 2), -(Real.sqrt 3 / 2); -(Real.sqrt 3 / 2), 1 / 2]

public theorem ccm_finite_algebra_dim_24_and_unimodular_hypercharges :
    ((2 + 4 + 2 * 3 ^ 2 = 24) ∧
      (2 + 4 + 2 * 3 ^ 2 = 5 ^ 2 - 1) ∧
      (2 + 4 + 2 * 3 ^ 2 =
        4 * Fintype.card { M : Matrix (Fin 2) (Fin 2) (ZMod 2) // Matrix.det M = 1 })) ∧
    (((1 + (2 ^ 2 - 1) + 3 ^ 2) - 1 = 12) ∧
      (12 = (3 ^ 2 - 1) + (2 ^ 2 - 1) + 1) ∧
      (24 - 12 = 11 + 1)) ∧
    ((∀ theta_lam tr_m : ℝ, 4 * theta_lam + 4 * tr_m = 0 ↔ tr_m = -theta_lam) ∧
      (let y_c : ℝ := -(1 / 6 : ℝ)
       (0 - y_c = 1 / 6 ∧
        1 / 2 - y_c = 2 / 3 ∧
        -(1 / 2) - y_c = -(1 / 3) ∧
        0 - (1 / 2 : ℝ) = -(1 / 2) ∧
        -(1 / 2) - (1 / 2 : ℝ) = -1 ∧
        (1 / 2 : ℝ) - 1 / 2 = 0) ∧
       anomaly_su3_sq_u1 (1 / 6) (2 / 3) (-(1 / 3)) = 0 ∧
       anomaly_su2_sq_u1 (1 / 6) (-(1 / 2)) = 0 ∧
       anomaly_grav_sq_u1 (1 / 6) (2 / 3) (-(1 / 3)) (-(1 / 2)) (-1) 0 = 0 ∧
       anomaly_u1_cubed (1 / 6) (2 / 3) (-(1 / 3)) (-(1 / 2)) (-1) 0 = 0 ∧
       (2 : ℝ) / (10 / 3 : ℝ) = 3 / 5)) := by
  refine ⟨⟨by decide, by decide, ?_⟩, ⟨by decide, by decide, by decide⟩, ⟨?_, ?_⟩⟩
  · rw [sl2_f2_card_eq_six]
    decide
  · intro theta_lam tr_m
    constructor <;> intro h <;> linarith
  · dsimp only
    unfold anomaly_su3_sq_u1 anomaly_su2_sq_u1 anomaly_grav_sq_u1 anomaly_u1_cubed
    norm_num

public theorem s3_modular_koide_equipartition_and_fixed_points :
    ((∀ Y1 Y2 : ℝ, (Y2 ^ 2 - Y1 ^ 2) ^ 2 + (2 * Y1 * Y2) ^ 2 = (Y1 ^ 2 + Y2 ^ 2) ^ 2) ∧
      (∀ Y1 Y2 : ℝ,
        let u0 := Y1 ^ 2 + Y2 ^ 2
        let u1 := Y2 ^ 2 - Y1 ^ 2
        let u2 := 2 * Y1 * Y2
        0 < u0 →
        0 ≤ koide_root u0 u1 u2 0 →
        0 ≤ koide_root u0 u1 u2 1 →
        0 ≤ koide_root u0 u1 u2 2 →
        ((koide_root u0 u1 u2 0) ^ 2 + (koide_root u0 u1 u2 1) ^ 2 +
          (koide_root u0 u1 u2 2) ^ 2) /
          (|koide_root u0 u1 u2 0| + |koide_root u0 u1 u2 1| + |koide_root u0 u1 u2 2|) ^ 2 =
          2 / 3)) ∧
    ((rho_S_mod * rho_S_mod = 1) ∧
      (∀ v1 v2 : ℝ, Matrix.mulVec rho_S_mod ![v1, v2] = -![v1, v2] ↔ v2 = v1 / Real.sqrt 3) ∧
      (∀ Y1 : ℝ, 0 < Y1 →
        let Y2 := Y1 / Real.sqrt 3
        let u0 := Y1 ^ 2 + Y2 ^ 2
        let u1 := Y2 ^ 2 - Y1 ^ 2
        let u2 := 2 * Y1 * Y2
        Y1 ^ 3 - 3 * Y1 * Y2 ^ 2 = 0 ∧
        0 < koide_root u0 u1 u2 0 ∧
        0 < koide_root u0 u1 u2 1 ∧
        0 < koide_root u0 u1 u2 2 ∧
        ((koide_root u0 u1 u2 0) ^ 2 + (koide_root u0 u1 u2 1) ^ 2 +
          (koide_root u0 u1 u2 2) ^ 2) /
          (|koide_root u0 u1 u2 0| + |koide_root u0 u1 u2 1| + |koide_root u0 u1 u2 2|) ^ 2 =
          2 / 3)) ∧
    ((∀ Y1 : ℂ, Y1 ^ 2 + (-Complex.I * Y1) ^ 2 = 0) ∧
      (∀ Y1 Y2 : ℝ,
        (Y1 ^ 2 + Y2 ^ 2) ^ 3 - (Y1 ^ 3 - 3 * Y1 * Y2 ^ 2) ^ 2 =
          (3 * Y1 ^ 2 * Y2 - Y2 ^ 3) ^ 2)) := by
  have hs2_pos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
  have hs3_pos : 0 < Real.sqrt 3 := Real.sqrt_pos.mpr (by norm_num)
  have hs2_sq : Real.sqrt 2 ^ 2 = 2 := Real.sq_sqrt (by norm_num)
  have hs3_sq : Real.sqrt 3 ^ 2 = 3 := Real.sq_sqrt (by norm_num)
  have hequip : ∀ Y1 Y2 : ℝ, (Y2 ^ 2 - Y1 ^ 2) ^ 2 + (2 * Y1 * Y2) ^ 2 = (Y1 ^ 2 + Y2 ^ 2) ^ 2 := by
    intro Y1 Y2
    ring
  have hkoide_phys : ∀ Y1 Y2 : ℝ,
      let u0 := Y1 ^ 2 + Y2 ^ 2
      let u1 := Y2 ^ 2 - Y1 ^ 2
      let u2 := 2 * Y1 * Y2
      0 < u0 →
      0 ≤ koide_root u0 u1 u2 0 →
      0 ≤ koide_root u0 u1 u2 1 →
      0 ≤ koide_root u0 u1 u2 2 →
      ((koide_root u0 u1 u2 0) ^ 2 + (koide_root u0 u1 u2 1) ^ 2 +
        (koide_root u0 u1 u2 2) ^ 2) /
        (|koide_root u0 u1 u2 0| + |koide_root u0 u1 u2 1| + |koide_root u0 u1 u2 2|) ^ 2 =
        2 / 3 := by
    intro Y1 Y2 u0 u1 u2 hu0 h0 h1 h2
    rw [abs_of_nonneg h0, abs_of_nonneg h1, abs_of_nonneg h2]
    exact ((koide_two_thirds_iff_equipartition u0 u1 u2).2.2 hu0.ne').mpr (hequip Y1 Y2)
  have hrho_sq : rho_S_mod * rho_S_mod = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [rho_S_mod, Matrix.mul_apply, Fin.sum_univ_two] <;>
      ring_nf <;> (rw [hs3_sq]; ring)
  have hrho_eig :
      ∀ v1 v2 : ℝ, Matrix.mulVec rho_S_mod ![v1, v2] = -![v1, v2] ↔ v2 = v1 / Real.sqrt 3 := by
    intro v1 v2
    constructor
    · intro h
      have h0 : (Matrix.mulVec rho_S_mod ![v1, v2]) 0 = (-![v1, v2]) 0 := congrFun h 0
      simp [rho_S_mod, Matrix.mulVec, dotProduct, Fin.sum_univ_two] at h0
      rw [eq_div_iff hs3_pos.ne']
      linarith
    · intro hv2
      ext i
      fin_cases i <;>
        simp [rho_S_mod, Matrix.mulVec, dotProduct, Fin.sum_univ_two, hv2] <;>
        field_simp [hs3_pos.ne']
      ring_nf
      rw [hs3_sq]
      ring
  have hcos1 : Real.cos (2 * Real.pi / 3) = -(1 / 2) := by
    have h : 2 * Real.pi / 3 = Real.pi - Real.pi / 3 := by ring
    rw [h, Real.cos_pi_sub, Real.cos_pi_div_three]
  have hsin1 : Real.sin (2 * Real.pi / 3) = Real.sqrt 3 / 2 := by
    have h : 2 * Real.pi / 3 = Real.pi - Real.pi / 3 := by ring
    rw [h, Real.sin_pi_sub, Real.sin_pi_div_three]
  have hcos2 : Real.cos (2 * Real.pi * (2 : ℝ) / 3) = -(1 / 2) := by
    have h : 2 * Real.pi * (2 : ℝ) / 3 = Real.pi / 3 + Real.pi := by ring
    rw [h, Real.cos_add_pi, Real.cos_pi_div_three]
  have hsin2 : Real.sin (2 * Real.pi * (2 : ℝ) / 3) = -(Real.sqrt 3 / 2) := by
    have h : 2 * Real.pi * (2 : ℝ) / 3 = Real.pi / 3 + Real.pi := by ring
    rw [h, Real.sin_add_pi, Real.sin_pi_div_three]
  have hs2_lt_2 : Real.sqrt 2 < 2 := by
    nlinarith [hs2_sq, hs2_pos]
  refine ⟨⟨hequip, hkoide_phys⟩, ⟨hrho_sq, hrho_eig, ?_⟩, ⟨?_, ?_⟩⟩
  · intro Y1 hY1
    dsimp only
    set Y2 : ℝ := Y1 / Real.sqrt 3
    set u0 : ℝ := Y1 ^ 2 + Y2 ^ 2
    set u1 : ℝ := Y2 ^ 2 - Y1 ^ 2
    set u2 : ℝ := 2 * Y1 * Y2
    have hY2_sq : Y2 ^ 2 = Y1 ^ 2 / 3 := by
      dsimp only [Y2]
      rw [div_pow, hs3_sq]
    have hE6 : Y1 ^ 3 - 3 * Y1 * Y2 ^ 2 = 0 := by
      rw [hY2_sq]
      ring
    have hu0_eq : u0 = (4 / 3 : ℝ) * Y1 ^ 2 := by
      dsimp only [u0]
      rw [hY2_sq]
      ring
    have hu1_eq : u1 = -(2 / 3 : ℝ) * Y1 ^ 2 := by
      dsimp only [u1]
      rw [hY2_sq]
      ring
    have hu2_mul : u2 * (Real.sqrt 3 / 2) = Y1 ^ 2 := by
      dsimp only [u2, Y2]
      field_simp [hs3_pos.ne']
    have hr0_eq : koide_root u0 u1 u2 0 = (2 / 3 : ℝ) * (2 - Real.sqrt 2) * Y1 ^ 2 := by
      unfold koide_root
      simp [hu0_eq, hu1_eq]
      ring
    have hr1_eq : koide_root u0 u1 u2 1 = (4 / 3 : ℝ) * (1 + Real.sqrt 2) * Y1 ^ 2 := by
      unfold koide_root
      have harg : 2 * Real.pi * ((1 : ℕ) : ℝ) / 3 = 2 * Real.pi / 3 := by norm_num
      rw [harg, hcos1, hsin1, hu0_eq, hu1_eq, hu2_mul]
      ring
    have hr2_eq : koide_root u0 u1 u2 2 = (2 / 3 : ℝ) * (2 - Real.sqrt 2) * Y1 ^ 2 := by
      unfold koide_root
      have harg : 2 * Real.pi * ((2 : ℕ) : ℝ) / 3 = 2 * Real.pi * (2 : ℝ) / 3 := by norm_num
      rw [harg, hcos2, hsin2]
      have hneg : u2 * -(Real.sqrt 3 / 2) = -(Y1 ^ 2) := by
        linarith [hu2_mul]
      rw [hu0_eq, hu1_eq, hneg]
      ring
    have hY1_sq_pos : 0 < Y1 ^ 2 := by positivity
    have hr0_pos : 0 < koide_root u0 u1 u2 0 := by
      rw [hr0_eq]
      have h2m : 0 < 2 - Real.sqrt 2 := by linarith
      positivity
    have hr1_pos : 0 < koide_root u0 u1 u2 1 := by
      rw [hr1_eq]
      positivity
    have hr2_pos : 0 < koide_root u0 u1 u2 2 := by
      rw [hr2_eq]
      have h2m : 0 < 2 - Real.sqrt 2 := by linarith
      positivity
    have hu0_pos : 0 < u0 := by
      rw [hu0_eq]
      positivity
    refine ⟨hE6, hr0_pos, hr1_pos, hr2_pos, ?_⟩
    exact hkoide_phys Y1 Y2 hu0_pos hr0_pos.le hr1_pos.le hr2_pos.le
  · intro Y1
    calc
      Y1 ^ 2 + (-Complex.I * Y1) ^ 2 = Y1 ^ 2 + Complex.I ^ 2 * Y1 ^ 2 := by ring
      _ = Y1 ^ 2 + (-1) * Y1 ^ 2 := by rw [Complex.I_sq]
      _ = 0 := by ring
  · intro Y1 Y2
    ring

public theorem sirlin_pdg_vev_ratio_nielsen_and_orbit_stabilizer :
    (∀ M_W M_Z G_F alpha_hat s_hat_sq dr_ew : ℝ,
      0 < M_W → 0 < M_Z → 0 < G_F → 0 < alpha_hat → 0 < s_hat_sq → s_hat_sq < 1 →
      1 - dr_ew ≠ 0 →
      let c_hat_sq := 1 - s_hat_sq
      let rho_hat := M_W ^ 2 / (M_Z ^ 2 * c_hat_sq)
      let v_F_sq := 1 / (Real.sqrt 2 * G_F)
      let v_Z_hat_sq := 4 * M_Z ^ 2 * s_hat_sq * c_hat_sq / (4 * Real.pi * alpha_hat)
      M_W ^ 2 * s_hat_sq = (Real.pi * alpha_hat / (Real.sqrt 2 * G_F)) / (1 - dr_ew) →
      v_F_sq / v_Z_hat_sq = rho_hat * (1 - dr_ew) ∧
      (0 < dr_ew → rho_hat * (1 - dr_ew) < rho_hat)) ∧
    (∀ xi C dV_dxi dV_dphi dphi_dxi : ℝ,
      xi ≠ 0 → xi * dV_dxi + C * dV_dphi = 0 → dV_dphi = 0 →
      dV_dxi + dV_dphi * dphi_dxi = 0) ∧
    (∀ (α : Type) [Fintype α] [DecidableEq α] [MulAction (Equiv.Perm P1F2) α] (x : α)
      [Fintype (MulAction.orbit (Equiv.Perm P1F2) x)]
      [Fintype (MulAction.stabilizer (Equiv.Perm P1F2) x)],
      (Fintype.card (MulAction.stabilizer (Equiv.Perm P1F2) x) = 1 →
        Fintype.card (MulAction.orbit (Equiv.Perm P1F2) x) = 6) ∧
      ((∀ g : Equiv.Perm P1F2, g • x = x) →
        Fintype.card (MulAction.orbit (Equiv.Perm P1F2) x) = 1)) ∧
    (((7 : ℝ) ^ (-48 : ℤ) + (11 : ℝ) ^ (-120 : ℤ) < 2 * (7 : ℝ) ^ (-48 : ℤ) ∧
      (1 : ℝ) / ((7 : ℝ) ^ 48 - 1) < 2 / (7 : ℝ) ^ 48) ∧
      ((1 - 1 / 4 : ℝ)⁻¹ * (1 - 1 / 9)⁻¹ * (1 - 1 / 25)⁻¹ = 25 / 16 ∧
      (0.08 : ℝ) < Real.pi ^ 2 / 6 - 25 / 16)) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro M_W M_Z G_F alpha_hat s_hat_sq dr_ew hMW hMZ hGF halpha hs_pos hs_lt hdr
    dsimp only
    intro hsirlin
    have hc_pos : 0 < 1 - s_hat_sq := by linarith
    have hs2_pos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
    have hpi_pos : 0 < Real.pi := Real.pi_pos
    have hrho_pos : 0 < M_W ^ 2 / (M_Z ^ 2 * (1 - s_hat_sq)) := by positivity
    constructor
    · have hmul :
          M_W ^ 2 * s_hat_sq * (1 - dr_ew) = Real.pi * alpha_hat / (Real.sqrt 2 * G_F) := by
        rw [hsirlin, div_mul_cancel₀ _ hdr]
      have hmul2 :
          Real.pi * alpha_hat = M_W ^ 2 * s_hat_sq * (1 - dr_ew) * (Real.sqrt 2 * G_F) := by
        rw [hmul, div_mul_cancel₀ _ (by positivity)]
      field_simp [hMW.ne', hMZ.ne', hGF.ne', halpha.ne', hs_pos.ne', hc_pos.ne', hs2_pos.ne',
        hpi_pos.ne']
      rw [hmul2]
      ring
    · intro hdr_pos
      have hprod : 0 < M_W ^ 2 / (M_Z ^ 2 * (1 - s_hat_sq)) * dr_ew := mul_pos hrho_pos hdr_pos
      linarith
  · intro xi C dV_dxi dV_dphi dphi_dxi hxi hnielsen hcrit
    rw [hcrit] at hnielsen ⊢
    have hdxi : xi * dV_dxi = 0 := by linarith
    rcases mul_eq_zero.mp hdxi with hxi0 | hzero
    · exact absurd hxi0 hxi
    · linarith
  · intro α _ _ _ x _ _
    have hcardG : Fintype.card (Equiv.Perm P1F2) = 6 := gl2_f2_mulEquiv_perm_p1.2.1
    constructor
    · intro hstab
      have horb := MulAction.card_orbit_mul_card_stabilizer_eq_card_group (Equiv.Perm P1F2) x
      rw [hstab, hcardG, mul_one] at horb
      exact horb
    · intro hfix
      exact MulAction.mem_fixedPoints_iff_card_orbit_eq_one.mp hfix
  · refine ⟨⟨?_, ?_⟩, ⟨by norm_num, ?_⟩⟩
    · have h7_lt_11 : (7 : ℝ) ^ (48 : ℕ) < (11 : ℝ) ^ (120 : ℕ) :=
        lt_trans
          (pow_lt_pow_left₀ (by norm_num : (7 : ℝ) < 11) (by norm_num) (by norm_num : 48 ≠ 0))
          (pow_lt_pow_right₀ (by norm_num : (1 : ℝ) < 11) (by norm_num : 48 < 120))
      have h7_pos : (0 : ℝ) < (7 : ℝ) ^ (48 : ℕ) := by positivity
      have h11_lt : (11 : ℝ) ^ (-120 : ℤ) < (7 : ℝ) ^ (-48 : ℤ) := by
        rw [show (-120 : ℤ) = -(120 : ℕ) by rfl, show (-48 : ℤ) = -(48 : ℕ) by rfl,
          zpow_neg, zpow_neg, zpow_natCast, zpow_natCast]
        exact inv_strictAnti₀ h7_pos h7_lt_11
      linarith
    · have h7_gt : (2 : ℝ) < (7 : ℝ) ^ (48 : ℕ) :=
        lt_of_lt_of_le (by norm_num : (2 : ℝ) < (7 : ℝ) ^ (1 : ℕ))
          (pow_le_pow_right₀ (by norm_num : (1 : ℝ) ≤ 7) (by norm_num : 1 ≤ 48))
      have hden1 : (0 : ℝ) < (7 : ℝ) ^ 48 - 1 := by linarith
      have hden2 : (0 : ℝ) < (7 : ℝ) ^ 48 := by positivity
      rw [div_lt_div_iff₀ hden1 hden2]
      linarith
    · have hpi_gt : (3.14 : ℝ) < Real.pi := Real.pi_gt_d2
      have hpi_sq : (3.14 : ℝ) ^ 2 < Real.pi ^ 2 := by nlinarith
      linarith

#print axioms ccm_finite_algebra_dim_24_and_unimodular_hypercharges
#print axioms s3_modular_koide_equipartition_and_fixed_points
#print axioms sirlin_pdg_vev_ratio_nielsen_and_orbit_stabilizer
