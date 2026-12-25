-- Phase A audit supplement. Statements are the negations of the numbered
-- examples in verify_compiler_rejects_false.sh. This file is outside ThetaV3.
import ThetaV3
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Linarith

namespace ThetaProbeAudit

theorem neg_1 : ¬ ((0 : ℝ) < (-5 / 8 : ℝ)) := by
  norm_num

#print axioms neg_1

theorem neg_2 : ¬ ((0 : ℝ) ≤ (1 - (2 : ℝ) / 1) / 2 ∧ (0 : ℝ) ≤ (1 + (2 : ℝ) / 1) / 2) := by
  norm_num

#print axioms neg_2

theorem neg_3 : ¬ (Real.rpow 2 5 * Real.rpow 2 (-2 : ℝ) * Real.rpow 2 (-2 : ℝ) = 1) := by
  intro h
  have eq := (maxwell_4d_conformal_uniqueness 2 5 (by norm_num) (by norm_num)).mp h
  norm_num at eq

#print axioms neg_3

theorem neg_4 : ¬ (otimes_k 1 (1 / 2) (1 / 2) = otimes_k 1 (-(1 / 2)) (-(1 / 2))) := by
  exact (raw_portal_z2_parity_failure 1 (1 / 2) (by norm_num) (by norm_num)).2 (by norm_num)

#print axioms neg_4

theorem neg_5 : ¬ (7 ^ 2 - 1 ≤ 24) := by
  decide

#print axioms neg_5

theorem neg_6 : ¬ ((|koide_root 1 (-1) 0 0| ^ 2 + |koide_root 1 (-1) 0 1| ^ 2 + |koide_root 1 (-1) 0 2| ^ 2) /
      (|koide_root 1 (-1) 0 0| + |koide_root 1 (-1) 0 1| + |koide_root 1 (-1) 0 2|) ^ 2 = 2 / 3) := by
  exact ne_of_lt (koide_negative_root_branch_failure.2 1 (by norm_num)).2

#print axioms neg_6

theorem neg_7 : ¬ (model_v_f_theta (1 / 3) 1 0 = 0) := by
  norm_num [model_v_f_theta]

#print axioms neg_7

theorem neg_8 : ¬ (deriv (deriv (symmetron_V_eff 0 1 1 1)) (1 / Real.sqrt 1) = (1 : ℝ) ^ 2) := by
  have d := (symmetron_screening_and_orbital_jump_invariance.1 0 1 1 1
    (by norm_num) (by norm_num) (by norm_num)).2.2.1.deriv
  rw [d]
  norm_num

#print axioms neg_8

theorem neg_9 : ¬ ((1 : ℝ) ≤ Real.log 2 / Real.log 3) := by
  exact not_le.mpr (qutrit_qubit_offset_ratio_and_van_hove_recurrence 1 (by decide) 1).2.2.2.1.2

#print axioms neg_9

theorem neg_10 : ¬ ((1 / 3 : ℝ) - 1 / 2 = 0) := by
  norm_num

#print axioms neg_10

theorem neg_11 : ¬ (horndeski_alpha_T 10 0 0 1 1 1 1 2 = 0) := by
  norm_num [horndeski_alpha_T]

#print axioms neg_11

theorem neg_12 : ¬ (anomaly_u1_cubed (1 / 6) (1 / 3) 0 (-(1 / 2)) (-1) 0 = 0) := by
  norm_num [anomaly_u1_cubed]

#print axioms neg_12

theorem neg_13 : ¬ ((1 : ℝ) / (3 * (1 - (0.022 : ℝ))) ≤ 1 / 3) := by
  norm_num

#print axioms neg_13

theorem neg_14 : ¬ (3 * (0.037 : ℝ) * 100 ≤ 0) := by
  norm_num

#print axioms neg_14

theorem neg_15 : ¬ ((0 : ℝ) ≤ koide_root 10 (-8) 6 0) := by
  norm_num [koide_root]
  have h : (5 / 4 : ℝ) < Real.sqrt 2 := (Real.lt_sqrt (by norm_num)).mpr (by norm_num)
  linarith

#print axioms neg_15

theorem neg_16 : ¬ ((1.01042 : ℝ) * (1 - 0.00334) = 1.01042) := by
  norm_num

#print axioms neg_16

end ThetaProbeAudit
