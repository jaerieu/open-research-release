module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.SpecialFunctions.Log.Basic
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
public import Mathlib.Data.Fintype.Card
public import Mathlib.Data.Nat.Prime.Basic
public import Mathlib.Data.ZMod.Basic
public import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
public import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public theorem prime_waveguide_selects_2_3_5 :
    ∀ p : ℕ, Nat.Prime p → (p ^ 2 - 1 ≤ 24 ↔ p = 2 ∨ p = 3 ∨ p = 5) := by
  intro p hp
  constructor
  · intro h
    have hp2 : 2 ≤ p := hp.two_le
    have hsq : p ^ 2 ≤ 25 := by omega
    have hp5 : p ≤ 5 := by nlinarith
    have hcases : p = 2 ∨ p = 3 ∨ p = 4 ∨ p = 5 := by omega
    rcases hcases with rfl | rfl | rfl | rfl
    · exact Or.inl rfl
    · exact Or.inr (Or.inl rfl)
    · exfalso
      exact (by decide : ¬ Nat.Prime 4) hp
    · exact Or.inr (Or.inr rfl)
  · intro h
    rcases h with rfl | rfl | rfl <;> decide

public theorem adjoint_capacity_strict_mono :
    ∀ x y : ℝ, 2 ≤ x → x < y → (x ^ 2 - 1) * Real.log x < (y ^ 2 - 1) * Real.log y := by
  intro x y hx hxy
  have h1 : 0 < x ^ 2 - 1 := by nlinarith
  have h2 : x ^ 2 - 1 < y ^ 2 - 1 := by nlinarith
  have hlog_pos : 0 < Real.log x := Real.log_pos (by linarith)
  have hlog_lt : Real.log x < Real.log y := Real.log_lt_log (by linarith) hxy
  nlinarith

public theorem sl_succ_zmod_traceless_card :
    ∀ (p m : ℕ) [NeZero p],
      Fintype.card { M : Matrix (Fin (m + 1)) (Fin (m + 1)) (ZMod p) // Matrix.trace M = 0 } =
        p ^ ((m + 1) ^ 2 - 1) := by
  intro p m _
  let e :
      { M : Matrix (Fin (m + 1)) (Fin (m + 1)) (ZMod p) // Matrix.trace M = 0 } ≃
        ({ ij : Fin (m + 1) × Fin (m + 1) // ij ≠ (0, 0) } → ZMod p) :=
    { toFun := fun M ij => M.1 ij.1.1 ij.1.2
      invFun := fun f =>
        ⟨fun i j =>
            if h : (i, j) = (0, 0) then
              - ∑ k : Fin m, f ⟨(k.succ, k.succ), by simp⟩
            else
              f ⟨(i, j), h⟩,
          by
            change ∑ i : Fin (m + 1), _ = 0
            rw [Fin.sum_univ_succ]
            simp [Matrix.diag]⟩
      left_inv := fun M => by
        apply Subtype.ext
        funext i j
        by_cases h : (i, j) = (0, 0)
        · rcases Prod.mk.inj h with ⟨rfl, rfl⟩
          simp only [↓reduceDIte]
          have htr : M.1 0 0 + ∑ k : Fin m, M.1 k.succ k.succ = 0 := by
            have h0 : Matrix.trace M.1 = 0 := M.2
            change ∑ i : Fin (m + 1), M.1 i i = 0 at h0
            rwa [Fin.sum_univ_succ] at h0
          exact (add_eq_zero_iff_eq_neg.mp htr).symm
        · simp [h]
      right_inv := fun f => by
        funext ⟨⟨i, j⟩, h⟩
        simp [h] }
  rw [Fintype.card_congr e, Fintype.card_fun, ZMod.card]
  simp [Fintype.card_subtype_compl, sq]

public theorem sl2_f2_card_eq_six :
    Fintype.card { M : Matrix (Fin 2) (Fin 2) (ZMod 2) // Matrix.det M = 1 } = 6 := by
  decide

public noncomputable def koide_root (u0 u1 u2 : ℝ) (k : ℕ) : ℝ :=
  u0 + Real.sqrt 2 *
    (u1 * Real.cos (2 * Real.pi * (k : ℝ) / 3) + u2 * Real.sin (2 * Real.pi * (k : ℝ) / 3))

public theorem koide_two_thirds_iff_equipartition (u0 u1 u2 : ℝ) :
    (koide_root u0 u1 u2 0 + koide_root u0 u1 u2 1 + koide_root u0 u1 u2 2 = 3 * u0) ∧
    ((koide_root u0 u1 u2 0) ^ 2 + (koide_root u0 u1 u2 1) ^ 2 + (koide_root u0 u1 u2 2) ^ 2 =
      3 * (u0 ^ 2 + u1 ^ 2 + u2 ^ 2)) ∧
    (u0 ≠ 0 →
      (((koide_root u0 u1 u2 0) ^ 2 + (koide_root u0 u1 u2 1) ^ 2 + (koide_root u0 u1 u2 2) ^ 2) /
        (koide_root u0 u1 u2 0 + koide_root u0 u1 u2 1 + koide_root u0 u1 u2 2) ^ 2 = 2 / 3 ↔
        u1 ^ 2 + u2 ^ 2 = u0 ^ 2)) := by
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
  have hr0 : koide_root u0 u1 u2 0 = u0 + Real.sqrt 2 * u1 := by
    unfold koide_root
    simp
  have hr1 :
      koide_root u0 u1 u2 1 = u0 + Real.sqrt 2 * (u1 * (-(1 / 2)) + u2 * (Real.sqrt 3 / 2)) := by
    unfold koide_root
    norm_num [hcos1, hsin1]
  have hr2 :
      koide_root u0 u1 u2 2 = u0 + Real.sqrt 2 * (u1 * (-(1 / 2)) + u2 * (-(Real.sqrt 3 / 2))) := by
    unfold koide_root
    norm_num [hcos2, hsin2]
  have hsum : koide_root u0 u1 u2 0 + koide_root u0 u1 u2 1 + koide_root u0 u1 u2 2 = 3 * u0 := by
    rw [hr0, hr1, hr2]
    ring
  have hsum_sq :
      (koide_root u0 u1 u2 0) ^ 2 + (koide_root u0 u1 u2 1) ^ 2 + (koide_root u0 u1 u2 2) ^ 2 =
        3 * (u0 ^ 2 + u1 ^ 2 + u2 ^ 2) := by
    rw [hr0, hr1, hr2]
    have h2 : Real.sqrt 2 ^ 2 = 2 := Real.sq_sqrt (by positivity)
    have h3 : Real.sqrt 3 ^ 2 = 3 := Real.sq_sqrt (by positivity)
    ring_nf
    rw [h2, h3]
    ring
  refine ⟨hsum, hsum_sq, ?_⟩
  intro hu0
  rw [hsum, hsum_sq]
  have h3u0 : (3 * u0) ^ 2 ≠ 0 := by positivity
  constructor
  · intro h
    field_simp at h
    linarith
  · intro h
    field_simp
    linarith

#print axioms prime_waveguide_selects_2_3_5
#print axioms adjoint_capacity_strict_mono
#print axioms sl_succ_zmod_traceless_card
#print axioms sl2_f2_card_eq_six
#print axioms koide_two_thirds_iff_equipartition
