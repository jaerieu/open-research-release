module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Real.Pi.Bounds
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv
public import Mathlib.Analysis.SpecialFunctions.Log.Basic
public import ThetaV3.CoreTier2Calculus
public import ThetaV3.PrimeGaugeKoide
public import ThetaV3.GaugeMetroAndSpectral
import all ThetaV3.GaugeMetroAndSpectral
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public noncomputable def horndeski_alpha_T
    (G4 G4_X G5_phi G5_X X H phi_dot phi_ddot : ℝ) : ℝ :=
  (2 * X * (2 * G4_X - 2 * G5_phi - (phi_ddot - phi_dot * H) * G5_X)) /
    (G4 - 2 * X * G4_X + X * G5_phi - phi_dot * H * X * G5_X)

public theorem master_integer_chain_and_uv_ir_bridge :
    (∀ D : ℝ,
      (∀ A : ℝ, 0 < A → A ≠ 1 →
        Real.rpow A D * Real.rpow A (-2 : ℝ) * Real.rpow A (-2 : ℝ) = 1) ↔ D = 4) ∧
    (Fintype.card { M : Matrix (Fin 2) (Fin 2) (ZMod 2) // Matrix.det M = 1 } = 6 ∧
      Fintype.card (Equiv.Perm P1F2) = 6 ∧
      4 * Fintype.card (Equiv.Perm P1F2) = 24) ∧
    ((∀ p : ℕ, Nat.Prime p →
        (p ^ 2 - 1 ≤ 4 * Fintype.card (Equiv.Perm P1F2) ↔ p = 2 ∨ p = 3 ∨ p = 5)) ∧
      (Nat.Prime 7 ∧
        ¬ (7 ^ 2 - 1 ≤ 4 * Fintype.card (Equiv.Perm P1F2)) ∧
        ∀ q : ℕ, Nat.Prime q → ¬ (q ^ 2 - 1 ≤ 4 * Fintype.card (Equiv.Perm P1F2)) → 7 ≤ q) ∧
      (5 ^ 2 - 1 = 24 ∧ 7 ^ 2 - 1 = 48)) ∧
    (let ΔS := 48 * Real.log 7 - 24 * Real.log 5
     let xi0 := 2 / ΔS + 3 / (2 * ΔS ^ 2)
     54 < ΔS ∧ ΔS < 56 ∧ (0.036 : ℝ) < xi0 ∧ xi0 < (0.038 : ℝ)) := by
  have hcard_perm : Fintype.card (Equiv.Perm P1F2) = 6 := gl2_f2_mulEquiv_perm_p1.2.1
  have h24 : 4 * Fintype.card (Equiv.Perm P1F2) = 24 := by
    rw [hcard_perm]
  have hlog49 : Real.log (49 / 5 : ℝ) = 2 * Real.log 7 - Real.log 5 := by
    have h49 : (49 / 5 : ℝ) = (7 : ℝ) ^ 2 / 5 := by norm_num
    rw [h49, Real.log_div (by norm_num) (by norm_num), Real.log_pow]
    norm_num
  have h54_lt_dS : 54 < 48 * Real.log 7 - 24 * Real.log 5 := by
    have h47 : (47 / 48 : ℝ) ≤ Real.exp (-(1 / 48 : ℝ)) := by
      have h := Real.add_one_le_exp (-(1 / 48 : ℝ))
      linarith
    have hexp_148 : Real.exp (1 / 48 : ℝ) ≤ 48 / 47 := by
      have hpos : 0 < Real.exp (1 / 48 : ℝ) := Real.exp_pos _
      have hmul :
          (47 / 48 : ℝ) * Real.exp (1 / 48 : ℝ) ≤
            Real.exp (-(1 / 48 : ℝ)) * Real.exp (1 / 48 : ℝ) :=
        mul_le_mul_of_nonneg_right h47 (le_of_lt hpos)
      rw [← Real.exp_add] at hmul
      norm_num at hmul
      linarith
    have hpow108 : Real.exp (9 / 4 : ℝ) ≤ (48 / 47 : ℝ) ^ 108 := by
      have h1 : (Real.exp (1 / 48 : ℝ)) ^ 108 = Real.exp (9 / 4 : ℝ) := by
        rw [← Real.exp_nat_mul]
        norm_num
      rw [← h1]
      exact pow_le_pow_left₀ (le_of_lt (Real.exp_pos _)) hexp_148 108
    have hnum108 : (48 / 47 : ℝ) ^ 108 < 49 / 5 := by norm_num
    have hexp_lt : Real.exp (9 / 4 : ℝ) < 49 / 5 := lt_of_le_of_lt hpow108 hnum108
    have hlog := Real.log_lt_log (Real.exp_pos (9 / 4 : ℝ)) hexp_lt
    rw [Real.log_exp, hlog49] at hlog
    linarith
  have hdS_lt_56 : 48 * Real.log 7 - 24 * Real.log 5 < 56 := by
    have h187 : (187 / 180 : ℝ) ≤ Real.exp (7 / 180 : ℝ) := by
      have h := Real.add_one_le_exp (7 / 180 : ℝ)
      linarith
    have hpow60 : (187 / 180 : ℝ) ^ 60 ≤ Real.exp (7 / 3 : ℝ) := by
      have h1 : (Real.exp (7 / 180 : ℝ)) ^ 60 = Real.exp (7 / 3 : ℝ) := by
        rw [← Real.exp_nat_mul]
        norm_num
      rw [← h1]
      exact pow_le_pow_left₀ (by norm_num) h187 60
    have hnum60 : (49 / 5 : ℝ) < (187 / 180 : ℝ) ^ 60 := by norm_num
    have hexp_gt : (49 / 5 : ℝ) < Real.exp (7 / 3 : ℝ) := lt_of_lt_of_le hnum60 hpow60
    have hlog := Real.log_lt_log (by norm_num : (0 : ℝ) < 49 / 5) hexp_gt
    rw [Real.log_exp, hlog49] at hlog
    linarith
  refine ⟨?_, ⟨sl2_f2_card_eq_six, hcard_perm, h24⟩, ⟨?_, ⟨by decide, ?_, ?_⟩, ⟨by decide, by decide⟩⟩, ?_⟩
  · intro D
    constructor
    · intro h
      exact (maxwell_4d_conformal_uniqueness 2 D (by norm_num) (by norm_num)).mp
        (h 2 (by norm_num) (by norm_num))
    · intro hD A hA hA1
      exact (maxwell_4d_conformal_uniqueness A D hA hA1).mpr hD
  · intro p hp
    rw [h24]
    exact prime_waveguide_selects_2_3_5 p hp
  · rw [h24]
    decide
  · intro q hq hnot
    rw [h24] at hnot
    by_contra hlt
    have hq2 : 2 ≤ q := hq.two_le
    have hcases : q = 2 ∨ q = 3 ∨ q = 4 ∨ q = 5 ∨ q = 6 := by omega
    rcases hcases with rfl | rfl | rfl | rfl | rfl
    · exact hnot (by decide)
    · exact hnot (by decide)
    · exact (by decide : ¬ Nat.Prime 4) hq
    · exact hnot (by decide)
    · exact (by decide : ¬ Nat.Prime 6) hq
  · dsimp only
    have hdS_pos : 0 < 48 * Real.log 7 - 24 * Real.log 5 := by linarith
    have h2_low : (2 : ℝ) / 56 < 2 / (48 * Real.log 7 - 24 * Real.log 5) :=
      div_lt_div_of_pos_left (by norm_num) hdS_pos hdS_lt_56
    have h2_high : 2 / (48 * Real.log 7 - 24 * Real.log 5) < (2 : ℝ) / 54 :=
      div_lt_div_of_pos_left (by norm_num) (by norm_num) h54_lt_dS
    have hsq_low : (2 : ℝ) * (48 * Real.log 7 - 24 * Real.log 5) ^ 2 < 2 * (56 : ℝ) ^ 2 := by
      nlinarith
    have hsq_high : (2 : ℝ) * (54 : ℝ) ^ 2 < 2 * (48 * Real.log 7 - 24 * Real.log 5) ^ 2 := by
      nlinarith
    have h3_low :
        (3 : ℝ) / (2 * (56 : ℝ) ^ 2) < 3 / (2 * (48 * Real.log 7 - 24 * Real.log 5) ^ 2) :=
      div_lt_div_of_pos_left (by norm_num) (by positivity) hsq_low
    have h3_high :
        3 / (2 * (48 * Real.log 7 - 24 * Real.log 5) ^ 2) < (3 : ℝ) / (2 * (54 : ℝ) ^ 2) :=
      div_lt_div_of_pos_left (by norm_num) (by positivity) hsq_high
    refine ⟨h54_lt_dS, hdS_lt_56, ?_, ?_⟩ <;> linarith

public theorem horndeski_g4_g5_gw_speed_and_screening_hierarchy :
    (∀ M_Pl X H phi_dot phi_ddot : ℝ, 0 < M_Pl →
      HasDerivAt (fun _ : ℝ => M_Pl ^ 2 / 2) 0 X ∧
      HasDerivAt (fun _ : ℝ => (0 : ℝ)) 0 X ∧
      horndeski_alpha_T (M_Pl ^ 2 / 2) 0 0 0 X H phi_dot phi_ddot = 0 ∧
      1 + horndeski_alpha_T (M_Pl ^ 2 / 2) 0 0 0 X H phi_dot phi_ddot = 1) ∧
    (∀ G4 G5_X X H phi_dot phi_ddot : ℝ,
      X ≠ 0 → phi_ddot - phi_dot * H ≠ 0 → G5_X ≠ 0 →
      G4 - phi_dot * H * X * G5_X ≠ 0 →
      horndeski_alpha_T G4 0 0 G5_X X H phi_dot phi_ddot ≠ 0) ∧
    (∀ mu7 hbar_c : ℝ, 0 < mu7 → 0 < hbar_c →
      let m_vac := Real.sqrt 2 * mu7
      let lam_vac := hbar_c / m_vac
      let L_crit := Real.pi * hbar_c / mu7
      L_crit / lam_vac = Real.sqrt 2 * Real.pi ∧
      (4.4 : ℝ) < L_crit / lam_vac ∧
      ∀ L_lab : ℝ, 0 < L_lab → L_lab < L_crit →
        (mu7 / hbar_c) ^ 2 < (Real.pi / L_lab) ^ 2) := by
  refine ⟨?_, ?_, ?_⟩
  · intro M_Pl X H phi_dot phi_ddot _
    have halpha : horndeski_alpha_T (M_Pl ^ 2 / 2) 0 0 0 X H phi_dot phi_ddot = 0 := by
      unfold horndeski_alpha_T
      ring
    refine ⟨hasDerivAt_const X (M_Pl ^ 2 / 2), hasDerivAt_const X (0 : ℝ), halpha, ?_⟩
    rw [halpha]
    ring
  · intro G4 G5_X X H phi_dot phi_ddot hX hphi hG5 hden
    unfold horndeski_alpha_T
    have hnum_eq :
        2 * X * (2 * 0 - 2 * 0 - (phi_ddot - phi_dot * H) * G5_X) =
          -(2 * X * ((phi_ddot - phi_dot * H) * G5_X)) := by
      ring
    have hden_eq :
        G4 - 2 * X * 0 + X * 0 - phi_dot * H * X * G5_X = G4 - phi_dot * H * X * G5_X := by
      ring
    rw [hnum_eq, hden_eq]
    refine div_ne_zero ?_ hden
    exact neg_ne_zero.mpr (mul_ne_zero (mul_ne_zero (by norm_num) hX) (mul_ne_zero hphi hG5))
  · intro mu7 hbar_c hmu hhbar
    dsimp only
    have hs2_pos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
    have hratio :
        (Real.pi * hbar_c / mu7) / (hbar_c / (Real.sqrt 2 * mu7)) = Real.sqrt 2 * Real.pi := by
      field_simp [hmu.ne', hhbar.ne', hs2_pos.ne']
    have hs2_gt : (1.41 : ℝ) < Real.sqrt 2 := by
      have hsq : (1.41 : ℝ) ^ 2 < 2 := by norm_num
      have h141 : (1.41 : ℝ) = Real.sqrt ((1.41 : ℝ) ^ 2) :=
        (Real.sqrt_sq (by norm_num : (0 : ℝ) ≤ 1.41)).symm
      rw [h141]
      exact Real.sqrt_lt_sqrt (by norm_num) hsq
    have hpi_gt : (3.14 : ℝ) < Real.pi := Real.pi_gt_d2
    refine ⟨hratio, ?_, ?_⟩
    · rw [hratio]
      nlinarith
    · intro L_lab hL_pos hL_lt
      have h1 : mu7 * L_lab < Real.pi * hbar_c := by
        have h := (lt_div_iff₀ hmu).mp hL_lt
        linarith
      have h2 : mu7 / hbar_c < Real.pi / L_lab := by
        rw [div_lt_div_iff₀ hhbar hL_pos]
        linarith
      have h3 : 0 < mu7 / hbar_c := div_pos hmu hhbar
      nlinarith

#print axioms master_integer_chain_and_uv_ir_bridge
#print axioms horndeski_g4_g5_gw_speed_and_screening_hierarchy
