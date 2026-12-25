module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv

import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public theorem flrw_covariant_bianchi_conservation
    (rho_dm rho_b rho_r lam : ℝ → ℝ) (H Q_dm Q_rad t : ℝ)
    (h_dm : HasDerivAt rho_dm (-3 * H * rho_dm t + Q_dm) t)
    (h_b : HasDerivAt rho_b (-3 * H * rho_b t) t)
    (h_r : HasDerivAt rho_r (-4 * H * rho_r t + Q_rad) t)
    (h_lam : HasDerivAt lam (-(Q_dm + Q_rad)) t) :
    HasDerivAt (fun s => rho_dm s + rho_b s + rho_r s + lam s)
      (-3 * H * (rho_dm t + rho_b t + (4 / 3) * rho_r t)) t := by
  have hsum := ((h_dm.add h_b).add h_r).add h_lam
  have hring :
      (-3 * H * rho_dm t + Q_dm) + (-3 * H * rho_b t) + (-4 * H * rho_r t + Q_rad) +
        -(Q_dm + Q_rad) =
      -3 * H * (rho_dm t + rho_b t + (4 / 3) * rho_r t) := by
    ring
  rw [hring] at hsum
  exact hsum

public theorem dark_sector_horndeski_and_jordan_isolation
    (M_Pl M_sym lam X : ℝ) (hMpl : 0 < M_Pl) (hMsym : 0 < M_sym) (hlam : 0 < lam) :
    HasDerivAt (fun _ : ℝ => M_Pl ^ 2 / 2) 0 X ∧
    ((M_Pl ^ 2 / 2) / (M_Pl ^ 2 / 2 - 2 * X * 0) - 1 = 0) ∧
    ((-lam) / lam = -1) ∧
    HasDerivAt (fun chi : ℝ => Real.log (1 + chi ^ 2 / (2 * M_sym ^ 2))) 0 0 := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · exact hasDerivAt_const X (M_Pl ^ 2 / 2)
  · have hMpl_sq : M_Pl ^ 2 / 2 ≠ 0 := by positivity
    rw [mul_zero, sub_zero, div_self hMpl_sq, sub_self]
  · have hlam_ne : lam ≠ 0 := ne_of_gt hlam
    rw [neg_div, div_self hlam_ne]
  · have h_denom_pos : 0 < 2 * M_sym ^ 2 := by positivity
    have h_sq : HasDerivAt (fun chi : ℝ => chi ^ 2) ((2 : ℕ) * (0 : ℝ) ^ (2 - 1)) 0 :=
      hasDerivAt_pow 2 0
    have h_div :
        HasDerivAt (fun chi : ℝ => chi ^ 2 / (2 * M_sym ^ 2))
          (((2 : ℕ) * (0 : ℝ) ^ (2 - 1)) / (2 * M_sym ^ 2)) 0 :=
      h_sq.div_const (2 * M_sym ^ 2)
    have h_add :
        HasDerivAt (fun chi : ℝ => 1 + chi ^ 2 / (2 * M_sym ^ 2))
          (((2 : ℕ) * (0 : ℝ) ^ (2 - 1)) / (2 * M_sym ^ 2)) 0 :=
      h_div.const_add 1
    have h_arg_pos : 0 < 1 + (0 : ℝ) ^ 2 / (2 * M_sym ^ 2) := by
      linarith [div_nonneg (sq_nonneg (0 : ℝ)) (le_of_lt h_denom_pos)]
    have h_log := h_add.log (ne_of_gt h_arg_pos)
    have h_zero :
        (((2 : ℕ) * (0 : ℝ) ^ (2 - 1)) / (2 * M_sym ^ 2)) /
          (1 + (0 : ℝ) ^ 2 / (2 * M_sym ^ 2)) = 0 := by
      norm_num
    rw [h_zero] at h_log
    exact h_log

public theorem model_v_apparent_eos_phantom_crossing
    (Lambda_z delta_rho : ℝ) (hL : 0 < Lambda_z) (hd : 0 < delta_rho) (hdl : delta_rho < Lambda_z) :
    (-Lambda_z / (Lambda_z - delta_rho) = -1 - delta_rho / (Lambda_z - delta_rho)) ∧
    (-Lambda_z / (Lambda_z - delta_rho) < -1) := by
  have _ : 0 < Lambda_z + delta_rho := add_pos hL hd
  have h_den_pos : 0 < Lambda_z - delta_rho := sub_pos.mpr hdl
  have h_den_ne : Lambda_z - delta_rho ≠ 0 := ne_of_gt h_den_pos
  have h_eq : -Lambda_z / (Lambda_z - delta_rho) = -1 - delta_rho / (Lambda_z - delta_rho) := by
    field_simp [h_den_ne]
    ring
  refine ⟨h_eq, ?_⟩
  have h_frac_pos : 0 < delta_rho / (Lambda_z - delta_rho) := div_pos hd h_den_pos
  linarith

public theorem helmholtz_dirichlet_chamber_screening :
    (∀ k1_sq mu_sq lam_self chi_amp : ℝ,
      mu_sq < k1_sq → 0 < lam_self →
      (chi_amp * ((k1_sq - mu_sq) + lam_self * chi_amp ^ 2) = 0 ↔ chi_amp = 0)) ∧
    (∀ lam1 mu_sq lam_self norm_grad_sq norm_l2_sq norm_l4_4 : ℝ,
      mu_sq < lam1 → 0 < lam_self → 0 ≤ norm_l2_sq → 0 ≤ norm_l4_4 →
      lam1 * norm_l2_sq ≤ norm_grad_sq →
      norm_grad_sq - mu_sq * norm_l2_sq + lam_self * norm_l4_4 = 0 →
      norm_l2_sq = 0 ∧ norm_l4_4 = 0) := by
  refine ⟨?_, ?_⟩
  · intro k1_sq mu_sq lam_self chi_amp hmu hlam
    constructor
    · intro hzero
      have hpos : 0 < (k1_sq - mu_sq) + lam_self * chi_amp ^ 2 := by
        nlinarith [sq_nonneg chi_amp]
      rcases mul_eq_zero.mp hzero with h | h
      · exact h
      · linarith
    · intro hchi
      rw [hchi, zero_mul]
  · intro lam1 mu_sq lam_self norm_grad_sq norm_l2_sq norm_l4_4 hmu hlam hl2 hl4 hrayleigh hzero
    constructor <;> nlinarith

#print axioms flrw_covariant_bianchi_conservation
#print axioms dark_sector_horndeski_and_jordan_isolation
#print axioms model_v_apparent_eos_phantom_crossing
#print axioms helmholtz_dirichlet_chamber_screening
