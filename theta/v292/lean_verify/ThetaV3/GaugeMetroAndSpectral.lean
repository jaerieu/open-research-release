module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Basic.Complex.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
public import Mathlib.Data.Fintype.Card
public import Mathlib.Data.Nat.Prime.Basic
public import Mathlib.Data.ZMod.Basic
public import Mathlib.GroupTheory.Perm.Basic
public import Mathlib.LinearAlgebra.Matrix.GeneralLinearGroup.Defs
public import ThetaV3.DeformedSemiring
public import ThetaV3.PrimeGaugeKoide
import all ThetaV3.DeformedSemiring
import all ThetaV3.PrimeGaugeKoide
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Comp
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Data.Finset.Card
import Mathlib.Data.Fintype.Perm
public import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public abbrev P1F2 : Type :=
  { v : Fin 2 → ZMod 2 // v ≠ 0 }

@[expose] public noncomputable def symmetron_V_eff (rho rho_crit mu7 lam chi : ℝ) : ℝ :=
  (1 / 2 : ℝ) * (rho / rho_crit - 1) * mu7 ^ 2 * chi ^ 2 + (1 / 4 : ℝ) * lam * chi ^ 4

@[expose] public noncomputable def chi_yukawa (C x_max k_vac x : ℝ) : ℝ :=
  1 - C * (x_max / x) * Real.exp (-k_vac * (x - x_max))

@[expose] public noncomputable def chi_yukawa_deriv (C x_max k_vac x : ℝ) : ℝ :=
  (k_vac + 1 / x) * (1 - chi_yukawa C x_max k_vac x)

public theorem gl2_f2_mulEquiv_perm_p1 :
    Fintype.card P1F2 = 3 ∧
    Fintype.card (Equiv.Perm P1F2) = 6 ∧
    Nonempty ({ M : Matrix (Fin 2) (Fin 2) (ZMod 2) // Matrix.det M = 1 } ≃
      Matrix.GeneralLinearGroup (Fin 2) (ZMod 2)) ∧
    Nonempty (Matrix.GeneralLinearGroup (Fin 2) (ZMod 2) ≃* Equiv.Perm P1F2) := by
  have hcard_p1 : Fintype.card P1F2 = 3 := by
    unfold P1F2
    rw [Fintype.card_subtype_compl]
    simp [ZMod.card]
  have hcard_perm : Fintype.card (Equiv.Perm P1F2) = 6 := by
    rw [Fintype.card_perm, hcard_p1]
    norm_num
  have hdet_unit : ∀ d : ZMod 2, IsUnit d ↔ d = 1 := by
    intro d
    fin_cases d
    · exact ⟨fun h => False.elim ((by decide : (0 : ZMod 2) ≠ 1) (isUnit_zero_iff.mp h)),
        fun h => False.elim ((by decide : (0 : ZMod 2) ≠ 1) h)⟩
    · exact ⟨fun _ => rfl, fun _ => isUnit_one⟩
  have h_inv2 : ∀ A : Matrix (Fin 2) (Fin 2) (ZMod 2), Matrix.det A = 1 →
      A * !![A 1 1, A 0 1; A 1 0, A 0 0] = 1 ∧ !![A 1 1, A 0 1; A 1 0, A 0 0] * A = 1 := by
    intro A hdet
    rw [Matrix.det_fin_two] at hdet
    generalize ha : A 0 0 = a at hdet ⊢
    generalize hb : A 0 1 = b at hdet ⊢
    generalize hc : A 1 0 = c at hdet ⊢
    generalize hd : A 1 1 = d at hdet ⊢
    have hmat : A = !![a, b; c, d] := by
      ext i j
      fin_cases i <;> fin_cases j <;> simp [ha, hb, hc, hd]
    rw [hmat]
    fin_cases a <;> fin_cases b <;> fin_cases c <;> fin_cases d <;>
      first
      | (exfalso; revert hdet; decide)
      | (constructor <;> ext i j <;> fin_cases i <;> fin_cases j <;>
          simp [Matrix.mul_apply, Fin.sum_univ_two] <;> decide)
  let sl_to_gl :
      { M : Matrix (Fin 2) (Fin 2) (ZMod 2) // Matrix.det M = 1 } ≃
        Matrix.GeneralLinearGroup (Fin 2) (ZMod 2) :=
    { toFun := fun M =>
        ⟨M.1, !![M.1 1 1, M.1 0 1; M.1 1 0, M.1 0 0],
          (h_inv2 M.1 M.2).1, (h_inv2 M.1 M.2).2⟩
      invFun := fun g =>
        ⟨g.1, (hdet_unit (Matrix.det g.1)).mp
          (isUnit_iff_exists_inv.mpr ⟨Matrix.det (g⁻¹).1, by
            rw [← Matrix.det_mul]
            have h1 : g.1 * (g⁻¹).1 = 1 := by exact_mod_cast g.mul_inv
            rw [h1, Matrix.det_one]⟩)⟩
      left_inv := fun M => by
        apply Subtype.ext
        rfl
      right_inv := fun g => by
        apply Units.ext
        rfl }
  let act_ne : ∀ (g : Matrix.GeneralLinearGroup (Fin 2) (ZMod 2)) (v : P1F2),
      Matrix.mulVec g.1 v.1 ≠ 0 := by
    intro g v hzero
    have hmul : Matrix.mulVec (g⁻¹).1 (Matrix.mulVec g.1 v.1) = 0 := by
      rw [hzero, Matrix.mulVec_zero]
    rw [Matrix.mulVec_mulVec] at hmul
    have hinv : (g⁻¹).1 * g.1 = 1 := by
      exact_mod_cast g.inv_mul
    rw [hinv, Matrix.one_mulVec] at hmul
    exact v.2 hmul
  let toPermFun : Matrix.GeneralLinearGroup (Fin 2) (ZMod 2) → Equiv.Perm P1F2 :=
    fun g =>
      { toFun := fun v => ⟨Matrix.mulVec g.1 v.1, act_ne g v⟩
        invFun := fun v => ⟨Matrix.mulVec (g⁻¹).1 v.1, act_ne g⁻¹ v⟩
        left_inv := fun v => by
          apply Subtype.ext
          change Matrix.mulVec (g⁻¹).1 (Matrix.mulVec g.1 v.1) = v.1
          rw [Matrix.mulVec_mulVec]
          have hinv : (g⁻¹).1 * g.1 = 1 := by exact_mod_cast g.inv_mul
          rw [hinv, Matrix.one_mulVec]
        right_inv := fun v => by
          apply Subtype.ext
          change Matrix.mulVec g.1 (Matrix.mulVec (g⁻¹).1 v.1) = v.1
          rw [Matrix.mulVec_mulVec]
          have hinv : g.1 * (g⁻¹).1 = 1 := by exact_mod_cast g.mul_inv
          rw [hinv, Matrix.one_mulVec] }
  let phi : Matrix.GeneralLinearGroup (Fin 2) (ZMod 2) →* Equiv.Perm P1F2 :=
    { toFun := toPermFun
      map_one' := by
        ext v i
        change Matrix.mulVec (1 : Matrix (Fin 2) (Fin 2) (ZMod 2)) v.1 i = v.1 i
        rw [Matrix.one_mulVec]
      map_mul' := fun g1 g2 => by
        ext v i
        change Matrix.mulVec (g1.1 * g2.1) v.1 i = Matrix.mulVec g1.1 (Matrix.mulVec g2.1 v.1) i
        rw [Matrix.mulVec_mulVec] }
  let e0 : P1F2 := ⟨![1, 0], fun h => by have := congrFun h 0; simp at this⟩
  let e1 : P1F2 := ⟨![0, 1], fun h => by have := congrFun h 1; simp at this⟩
  let e2 : P1F2 := ⟨![1, 1], fun h => by have := congrFun h 0; simp at this⟩
  have hp1_cases : ∀ v : P1F2, v = e0 ∨ v = e1 ∨ v = e2 := by
    intro v
    generalize ha : v.1 0 = a
    generalize hb : v.1 1 = b
    fin_cases a <;> fin_cases b
    · exfalso
      apply v.2
      ext i
      fin_cases i
      · exact ha
      · exact hb
    · right; left
      apply Subtype.ext
      ext i
      fin_cases i
      · exact ha
      · exact hb
    · left
      apply Subtype.ext
      ext i
      fin_cases i
      · exact ha
      · exact hb
    · right; right
      apply Subtype.ext
      ext i
      fin_cases i
      · exact ha
      · exact hb
  have he01 : e0 ≠ e1 := fun h => by
    have := congrArg (fun x : P1F2 => x.1 0) h
    simp [e0, e1] at this
  have he02 : e0 ≠ e2 := fun h => by
    have := congrArg (fun x : P1F2 => x.1 1) h
    simp [e0, e2] at this
  have he12 : e1 ≠ e2 := fun h => by
    have := congrArg (fun x : P1F2 => x.1 0) h
    simp [e1, e2] at this
  have hsum3 : ∀ u v w : P1F2, u ≠ v → u ≠ w → v ≠ w →
      ∀ i : Fin 2, u.1 i + v.1 i + w.1 i = 0 := by
    intro u v w huv huw hvw i
    rcases hp1_cases u with rfl | rfl | rfl <;>
      rcases hp1_cases v with rfl | rfl | rfl <;>
      rcases hp1_cases w with rfl | rfl | rfl <;>
      first
      | exact absurd rfl huv
      | exact absurd rfl huw
      | exact absurd rfl hvw
      | (fin_cases i <;> simp [e0, e1, e2] <;> decide)
  have hlin : ∀ (σ : Equiv.Perm P1F2) (i : Fin 2), (σ e2).1 i = (σ e0).1 i + (σ e1).1 i := by
    have hadd2 : ∀ x y z : ZMod 2, x + y + z = 0 → z = x + y := by decide
    intro σ i
    exact hadd2 _ _ _ (hsum3 (σ e0) (σ e1) (σ e2)
      (σ.injective.ne he01) (σ.injective.ne he02) (σ.injective.ne he12) i)
  let matOfPerm : Equiv.Perm P1F2 → Matrix (Fin 2) (Fin 2) (ZMod 2) :=
    fun σ i j => if j = 0 then (σ e0).1 i else (σ e1).1 i
  have hmulVec_perm : ∀ (σ : Equiv.Perm P1F2) (v : P1F2),
      Matrix.mulVec (matOfPerm σ) v.1 = (σ v).1 := by
    intro σ v
    rcases hp1_cases v with rfl | rfl | rfl
    · ext i; simp [matOfPerm, e0, Matrix.mulVec, dotProduct, Fin.sum_univ_two]
    · ext i; simp [matOfPerm, e1, Matrix.mulVec, dotProduct, Fin.sum_univ_two]
    · ext i; simp [matOfPerm, e2, Matrix.mulVec, dotProduct, Fin.sum_univ_two, hlin σ i]
  have hmat_one : matOfPerm 1 = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;> simp [matOfPerm, e0, e1]
  have hmat_mul : ∀ σ τ : Equiv.Perm P1F2,
      matOfPerm (σ * τ) = matOfPerm σ * matOfPerm τ := by
    intro σ τ
    ext i j
    fin_cases j
    · have h := congrFun (hmulVec_perm σ (τ e0)) i
      rw [Matrix.mul_apply, Fin.sum_univ_two]
      simpa [matOfPerm, Matrix.mulVec, dotProduct, Fin.sum_univ_two] using h.symm
    · have h := congrFun (hmulVec_perm σ (τ e1)) i
      rw [Matrix.mul_apply, Fin.sum_univ_two]
      simpa [matOfPerm, Matrix.mulVec, dotProduct, Fin.sum_univ_two] using h.symm
  let glOfPerm : Equiv.Perm P1F2 → Matrix.GeneralLinearGroup (Fin 2) (ZMod 2) :=
    fun σ =>
      ⟨matOfPerm σ, matOfPerm σ⁻¹,
        by rw [← hmat_mul, mul_inv_cancel, hmat_one],
        by rw [← hmat_mul, inv_mul_cancel, hmat_one]⟩
  have hinj : Function.Injective phi := by
    intro g1 g2 heq
    apply Units.ext
    ext i j
    fin_cases j
    · have h0 : (phi g1 e0).1 i = (phi g2 e0).1 i := congrArg (fun p => (p e0).1 i) heq
      simpa [phi, toPermFun, e0, Matrix.mulVec, dotProduct, Fin.sum_univ_two] using h0
    · have h1 : (phi g1 e1).1 i = (phi g2 e1).1 i := congrArg (fun p => (p e1).1 i) heq
      simpa [phi, toPermFun, e1, Matrix.mulVec, dotProduct, Fin.sum_univ_two] using h1
  have hsurj : Function.Surjective phi := by
    intro σ
    refine ⟨glOfPerm σ, ?_⟩
    ext v i
    exact congrFun (hmulVec_perm σ v) i
  have hbij : Function.Bijective phi := ⟨hinj, hsurj⟩
  exact ⟨hcard_p1, hcard_perm, ⟨sl_to_gl⟩, ⟨MulEquiv.ofBijective phi hbij⟩⟩

public theorem division_free_prime_counting_identity :
    ∀ n : ℕ, 1 ≤ n →
      n = 1 + ((Finset.Icc 1 n).filter Nat.Prime).card +
        ((Finset.Icc 1 n).filter (fun k => 2 ≤ k ∧ ¬ Nat.Prime k)).card := by
  intro n hn
  induction n with
  | zero => omega
  | succ m ih =>
    by_cases hm : m = 0
    · subst hm
      decide
    · have hm1 : 1 ≤ m := by omega
      have hih := ih hm1
      have hIcc : Finset.Icc 1 (m + 1) = insert (m + 1) (Finset.Icc 1 m) := by
        ext k
        simp only [Finset.mem_Icc, Finset.mem_insert]
        omega
      have hnotmem : m + 1 ∉ Finset.Icc 1 m := by
        simp only [Finset.mem_Icc]
        omega
      rw [hIcc, Finset.filter_insert, Finset.filter_insert]
      have h2 : 2 ≤ m + 1 := by omega
      by_cases hp : Nat.Prime (m + 1)
      · simp only [hp, not_true_eq_false, and_false, ↓reduceIte]
        have hnotmem_p : m + 1 ∉ (Finset.Icc 1 m).filter Nat.Prime := by
          intro h
          exact hnotmem (Finset.mem_filter.mp h).1
        rw [Finset.card_insert_of_notMem hnotmem_p]
        omega
      · simp only [hp, h2, not_false_eq_true, and_true, ↓reduceIte]
        have hnotmem_c : m + 1 ∉ (Finset.Icc 1 m).filter (fun k => 2 ≤ k ∧ ¬ Nat.Prime k) := by
          intro h
          exact hnotmem (Finset.mem_filter.mp h).1
        rw [Finset.card_insert_of_notMem hnotmem_c]
        omega

public theorem koide_positive_cone_quarter_circle :
    (∀ (u0 θ : ℝ) (k : ℕ),
      u0 * (1 + Real.sqrt 2 * Real.cos (θ - 2 * Real.pi * (k : ℝ) / 3)) =
        koide_root u0 (u0 * Real.cos θ) (u0 * Real.sin θ) k) ∧
    (Real.cos (3 * Real.pi / 4) = -(Real.sqrt 2 / 2)) ∧
    (∀ (u0 θ : ℝ) (k : ℕ), 0 < u0 →
      (0 ≤ u0 * (1 + Real.sqrt 2 * Real.cos (θ - 2 * Real.pi * (k : ℝ) / 3)) ↔
        Real.cos (3 * Real.pi / 4) ≤ Real.cos (θ - 2 * Real.pi * (k : ℝ) / 3))) ∧
    (3 * (2 * Real.pi / 3 - Real.pi / 2) = Real.pi / 2 ∧
      (Real.pi / 2) / (2 * Real.pi) = 1 / 4) ∧
    (0 < 1 + Real.sqrt 2 * Real.cos (0 - 2 * Real.pi * (0 : ℝ) / 3) ∧
      0 < 1 + Real.sqrt 2 * Real.cos (0 - 2 * Real.pi * (1 : ℝ) / 3) ∧
      0 < 1 + Real.sqrt 2 * Real.cos (0 - 2 * Real.pi * (2 : ℝ) / 3) ∧
      1 + Real.sqrt 2 * Real.cos (Real.pi - 2 * Real.pi * (0 : ℝ) / 3) < 0) := by
  have hcos34 : Real.cos (3 * Real.pi / 4) = -(Real.sqrt 2 / 2) := by
    have h : 3 * Real.pi / 4 = Real.pi - Real.pi / 4 := by ring
    rw [h, Real.cos_pi_sub, Real.cos_pi_div_four]
  have hs2_sq : Real.sqrt 2 * Real.sqrt 2 = 2 := Real.mul_self_sqrt (by norm_num)
  have hs2_pos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
  have hs2_gt1 : 1 < Real.sqrt 2 := by
    have : (1 : ℝ) = Real.sqrt 1 := by simp
    rw [this]
    exact Real.sqrt_lt_sqrt (by norm_num) (by norm_num)
  have hs2_lt2 : Real.sqrt 2 < 2 := by nlinarith
  refine ⟨?_, hcos34, ?_, ⟨by ring, by field_simp [Real.pi_pos.ne']; ring⟩, ?_⟩
  · intro u0 θ k
    unfold koide_root
    rw [Real.cos_sub]
    ring
  · intro u0 θ k hu0
    rw [hcos34]
    constructor
    · intro h
      have h1 : 0 ≤ 1 + Real.sqrt 2 * Real.cos (θ - 2 * Real.pi * (k : ℝ) / 3) := by nlinarith
      nlinarith
    · intro h
      have h1 : 0 ≤ 1 + Real.sqrt 2 * Real.cos (θ - 2 * Real.pi * (k : ℝ) / 3) := by nlinarith
      exact mul_nonneg (le_of_lt hu0) h1
  · have hc1 : Real.cos (0 - 2 * Real.pi * (1 : ℝ) / 3) = -(1 / 2) := by
      have h : 0 - 2 * Real.pi * (1 : ℝ) / 3 = -(Real.pi - Real.pi / 3) := by ring
      rw [h, Real.cos_neg, Real.cos_pi_sub, Real.cos_pi_div_three]
    have hc2 : Real.cos (0 - 2 * Real.pi * (2 : ℝ) / 3) = -(1 / 2) := by
      have h : 0 - 2 * Real.pi * (2 : ℝ) / 3 = -(Real.pi / 3 + Real.pi) := by ring
      rw [h, Real.cos_neg, Real.cos_add_pi, Real.cos_pi_div_three]
    refine ⟨?_, ?_, ?_, ?_⟩
    · simp; linarith
    · rw [hc1]; linarith
    · rw [hc2]; linarith
    · simp; linarith

public theorem prime_gauge_electroweak_and_freezeout_bounds :
    (1 < 3 * Real.log 2) ∧
    (Real.exp (-(24 * Real.log 5)) = 1 / (5 : ℝ) ^ 24) ∧
    (∀ S : ℝ, oplus_k 1 S S = (1 + S) ^ 2 - 1) ∧
    ((0 : ℝ) < (2 : ℝ) ^ (-6 : ℤ) * (3 : ℝ) ^ (-8 : ℤ) ∧
      (2 : ℝ) ^ (-6 : ℤ) * (3 : ℝ) ^ (-8 : ℤ) < 3 * (2 : ℝ) ^ (-6 : ℤ) * (3 : ℝ) ^ (-8 : ℤ) ∧
      3 * (2 : ℝ) ^ (-6 : ℤ) * (3 : ℝ) ^ (-8 : ℤ) < (2 : ℝ) ^ (-3 : ℤ) * (3 : ℝ) ^ (-8 : ℤ)) ∧
    (let ΔS := 48 * Real.log 7 - 24 * Real.log 5;
      50 < ΔS ∧
      0 < 12 / ΔS ^ 2 ∧
      12 / ΔS ^ 2 < (0.0048 : ℝ) ∧
      1 - 2 / ΔS - 3 / (2 * ΔS ^ 2) < 1) := by
  have h1_lt_3log2 : 1 < 3 * Real.log 2 := by
    have hhalf : (1 / 2 : ℝ) ≤ Real.exp (-(1 / 2 : ℝ)) := by
      have h := Real.add_one_le_exp (-(1 / 2 : ℝ))
      linarith
    have hexp_half : Real.exp (1 / 2 : ℝ) ≤ 2 := by
      have hpos : 0 < Real.exp (1 / 2 : ℝ) := Real.exp_pos _
      have hmul : (1 / 2 : ℝ) * Real.exp (1 / 2 : ℝ) ≤ Real.exp (-(1 / 2 : ℝ)) * Real.exp (1 / 2 : ℝ) :=
        mul_le_mul_of_nonneg_right hhalf (le_of_lt hpos)
      rw [← Real.exp_add] at hmul
      norm_num at hmul
      linarith
    have hexp1 : Real.exp 1 ≤ 4 := by
      have hsq : Real.exp (1 / 2 : ℝ) * Real.exp (1 / 2 : ℝ) = Real.exp 1 := by
        rw [← Real.exp_add]
        norm_num
      nlinarith [Real.exp_pos (1 / 2 : ℝ)]
    have hexp_lt8 : Real.exp 1 < (2 : ℝ) ^ 3 := by linarith [show (2 : ℝ) ^ 3 = 8 by norm_num]
    have hlog := Real.log_lt_log (Real.exp_pos 1) hexp_lt8
    rw [Real.log_exp, Real.log_pow] at hlog
    norm_num at hlog
    exact hlog
  have htunnel : Real.exp (-(24 * Real.log 5)) = 1 / (5 : ℝ) ^ 24 := by
    have h24 : (24 : ℝ) = ((24 : ℕ) : ℝ) := by norm_num
    rw [h24, Real.exp_neg, Real.exp_nat_mul, Real.exp_log (by norm_num : (0 : ℝ) < 5), one_div]
  have h50_lt_dS : 50 < 48 * Real.log 7 - 24 * Real.log 5 := by
    have h78 : (7 / 8 : ℝ) ≤ Real.exp (-(1 / 8 : ℝ)) := by
      have h := Real.add_one_le_exp (-(1 / 8 : ℝ))
      linarith
    have hexp_18 : Real.exp (1 / 8 : ℝ) ≤ 8 / 7 := by
      have hpos : 0 < Real.exp (1 / 8 : ℝ) := Real.exp_pos _
      have hmul : (7 / 8 : ℝ) * Real.exp (1 / 8 : ℝ) ≤ Real.exp (-(1 / 8 : ℝ)) * Real.exp (1 / 8 : ℝ) :=
        mul_le_mul_of_nonneg_right h78 (le_of_lt hpos)
      rw [← Real.exp_add] at hmul
      norm_num at hmul
      linarith
    have hpow17 : Real.exp (17 / 8 : ℝ) ≤ (8 / 7 : ℝ) ^ 17 := by
      have h1 : (Real.exp (1 / 8 : ℝ)) ^ 17 = Real.exp (17 / 8 : ℝ) := by
        rw [← Real.exp_nat_mul]
        norm_num
      rw [← h1]
      exact pow_le_pow_left₀ (le_of_lt (Real.exp_pos _)) hexp_18 17
    have hnum17 : (8 / 7 : ℝ) ^ 17 < 49 / 5 := by norm_num
    have hexp_lt : Real.exp (50 / 24 : ℝ) < 49 / 5 := by
      have hmono : Real.exp (50 / 24 : ℝ) < Real.exp (17 / 8 : ℝ) :=
        Real.exp_lt_exp.mpr (by norm_num)
      linarith
    have hlog := Real.log_lt_log (Real.exp_pos (50 / 24 : ℝ)) hexp_lt
    rw [Real.log_exp] at hlog
    have hlog49 : Real.log (49 / 5 : ℝ) = 2 * Real.log 7 - Real.log 5 := by
      have h49 : (49 / 5 : ℝ) = (7 : ℝ) ^ 2 / 5 := by norm_num
      rw [h49, Real.log_div (by norm_num) (by norm_num), Real.log_pow]
      norm_num
    rw [hlog49] at hlog
    linarith
  refine ⟨h1_lt_3log2, htunnel, ?_, ⟨by norm_num, by norm_num, by norm_num⟩, ?_⟩
  · intro S
    unfold oplus_k
    ring
  · dsimp only
    have hdS_pos : 0 < 48 * Real.log 7 - 24 * Real.log 5 := by linarith
    have hr_pos : 0 < 12 / (48 * Real.log 7 - 24 * Real.log 5) ^ 2 := by positivity
    have hr_lt : 12 / (48 * Real.log 7 - 24 * Real.log 5) ^ 2 < (0.0048 : ℝ) := by
      have hsq : (2500 : ℝ) < (48 * Real.log 7 - 24 * Real.log 5) ^ 2 := by nlinarith
      rw [div_lt_iff₀ (sq_pos_of_pos hdS_pos)]
      nlinarith
    have hns : 1 - 2 / (48 * Real.log 7 - 24 * Real.log 5) -
        3 / (2 * (48 * Real.log 7 - 24 * Real.log 5) ^ 2) < 1 := by
      have h1 : 0 < 2 / (48 * Real.log 7 - 24 * Real.log 5) := by positivity
      have h2 : 0 < 3 / (2 * (48 * Real.log 7 - 24 * Real.log 5) ^ 2) := by positivity
      linarith
    exact ⟨h50_lt_dS, hr_pos, hr_lt, hns⟩

public theorem symmetron_screening_and_orbital_jump_invariance :
    (∀ rho rho_crit mu7 lam : ℝ, 0 < rho_crit → 0 < mu7 → 0 < lam →
      (rho_crit ≤ rho →
        (∀ chi : ℝ, 0 ≤ symmetron_V_eff rho rho_crit mu7 lam chi) ∧
        (∀ chi : ℝ, deriv (symmetron_V_eff rho rho_crit mu7 lam) chi = 0 ↔ chi = 0)) ∧
      (let v_chi := mu7 / Real.sqrt lam;
        deriv (symmetron_V_eff 0 rho_crit mu7 lam) v_chi = 0 ∧
        HasDerivAt (deriv (symmetron_V_eff 0 rho_crit mu7 lam)) (2 * mu7 ^ 2) v_chi ∧
        2 * mu7 ^ 2 = (Real.sqrt 2 * mu7) ^ 2)) ∧
    (∀ C x_max k_vac x : ℝ, 0 < x →
      HasDerivAt (chi_yukawa C x_max k_vac) (chi_yukawa_deriv C x_max k_vac x) x ∧
      HasDerivAt (chi_yukawa_deriv C x_max k_vac)
        (k_vac ^ 2 * (chi_yukawa C x_max k_vac x - 1) - (2 / x) * chi_yukawa_deriv C x_max k_vac x) x) ∧
    (∀ K_eff delta_alpha_inf chi_surf chi_leo chi_meo : ℝ,
      K_eff ≠ 0 → delta_alpha_inf ≠ 0 → chi_leo ^ 2 - chi_surf ^ 2 ≠ 0 →
      (K_eff * delta_alpha_inf * (chi_meo ^ 2 - chi_surf ^ 2)) /
        (K_eff * delta_alpha_inf * (chi_leo ^ 2 - chi_surf ^ 2)) =
      (chi_meo ^ 2 - chi_surf ^ 2) / (chi_leo ^ 2 - chi_surf ^ 2)) ∧
    (∀ R h_leo h_meo : ℝ, 0 < R → 0 < h_leo → 0 < h_meo →
      (1 - 1 / (1 + h_meo / R)) / (1 - 1 / (1 + h_leo / R)) =
        h_meo * (R + h_leo) / (h_leo * (R + h_meo))) := by
  have hV_deriv : ∀ rho rho_crit mu7 lam chi : ℝ,
      HasDerivAt (symmetron_V_eff rho rho_crit mu7 lam)
        ((rho / rho_crit - 1) * mu7 ^ 2 * chi + lam * chi ^ 3) chi := by
    intro rho rho_crit mu7 lam chi
    unfold symmetron_V_eff
    have h2 : HasDerivAt (fun x : ℝ => (1 / 2 : ℝ) * (rho / rho_crit - 1) * mu7 ^ 2 * x ^ 2)
        ((1 / 2 : ℝ) * (rho / rho_crit - 1) * mu7 ^ 2 * ((2 : ℕ) * chi ^ (2 - 1))) chi :=
      (hasDerivAt_pow 2 chi).const_mul _
    have h4 : HasDerivAt (fun x : ℝ => (1 / 4 : ℝ) * lam * x ^ 4)
        ((1 / 4 : ℝ) * lam * ((4 : ℕ) * chi ^ (4 - 1))) chi :=
      (hasDerivAt_pow 4 chi).const_mul _
    refine (h2.add h4).congr_deriv ?_
    ring
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro rho rho_crit mu7 lam hrc hmu hlam
    constructor
    · intro hrho
      have hge1 : 1 ≤ rho / rho_crit := (one_le_div hrc).mpr hrho
      have hgap : 0 ≤ rho / rho_crit - 1 := sub_nonneg.mpr hge1
      constructor
      · intro chi
        unfold symmetron_V_eff
        positivity
      · intro chi
        rw [(hV_deriv rho rho_crit mu7 lam chi).deriv]
        have hfac : (rho / rho_crit - 1) * mu7 ^ 2 * chi + lam * chi ^ 3 =
            chi * ((rho / rho_crit - 1) * mu7 ^ 2 + lam * chi ^ 2) := by ring
        rw [hfac]
        constructor
        · intro h0
          rcases mul_eq_zero.mp h0 with hc0 | hpos0
          · exact hc0
          · have hsq_zero : chi ^ 2 = 0 := by nlinarith [sq_nonneg chi]
            exact sq_eq_zero_iff.mp hsq_zero
        · intro hc0
          rw [hc0, zero_mul]
    · dsimp only
      have hfun_deriv : deriv (symmetron_V_eff 0 rho_crit mu7 lam) =
          fun x : ℝ => -(mu7 ^ 2) * x + lam * x ^ 3 := by
        funext x
        rw [(hV_deriv 0 rho_crit mu7 lam x).deriv]
        ring
      have hslam : 0 < Real.sqrt lam := Real.sqrt_pos.mpr hlam
      have hslam_sq : Real.sqrt lam ^ 2 = lam := Real.sq_sqrt (le_of_lt hlam)
      refine ⟨?_, ?_, ?_⟩
      · rw [hfun_deriv]
        dsimp only
        have h3 : (mu7 / Real.sqrt lam) ^ 3 = mu7 ^ 3 / (Real.sqrt lam ^ 2 * Real.sqrt lam) := by
          field_simp [hslam.ne']
        rw [h3, hslam_sq]
        field_simp [hlam.ne', hslam.ne']
        ring
      · rw [hfun_deriv]
        have hd1 : HasDerivAt (fun x : ℝ => -(mu7 ^ 2) * x) (-(mu7 ^ 2) * 1) (mu7 / Real.sqrt lam) :=
          (hasDerivAt_id _).const_mul (-(mu7 ^ 2))
        have hd3 : HasDerivAt (fun x : ℝ => lam * x ^ 3)
            (lam * ((3 : ℕ) * (mu7 / Real.sqrt lam) ^ (3 - 1))) (mu7 / Real.sqrt lam) :=
          (hasDerivAt_pow 3 _).const_mul lam
        refine (hd1.add hd3).congr_deriv ?_
        have h2 : (mu7 / Real.sqrt lam) ^ 2 = mu7 ^ 2 / Real.sqrt lam ^ 2 := div_pow _ _ 2
        norm_num
        rw [h2, hslam_sq]
        field_simp [hlam.ne']
        ring
      · rw [mul_pow, Real.sq_sqrt (by norm_num : (0 : ℝ) ≤ 2)]
  · intro C x_max k_vac x hx
    have hdiv : HasDerivAt (fun t : ℝ => x_max / t) ((0 * x - x_max * 1) / x ^ 2) x :=
      (hasDerivAt_const x x_max).div (hasDerivAt_id x) hx.ne'
    have hexp_arg : HasDerivAt (fun t : ℝ => -k_vac * (t - x_max)) (-k_vac * 1) x :=
      ((hasDerivAt_id x).sub_const x_max).const_mul (-k_vac)
    have hexp : HasDerivAt (fun t : ℝ => Real.exp (-k_vac * (t - x_max)))
        (Real.exp (-k_vac * (x - x_max)) * (-k_vac * 1)) x :=
      (Real.hasDerivAt_exp _).comp x hexp_arg
    have hchi1 : HasDerivAt (chi_yukawa C x_max k_vac) (chi_yukawa_deriv C x_max k_vac x) x := by
      unfold chi_yukawa
      have hprod := (hdiv.const_mul C).mul hexp
      refine ((hasDerivAt_const x (1 : ℝ)).sub hprod).congr_deriv ?_
      unfold chi_yukawa_deriv chi_yukawa
      field_simp [hx.ne']
      ring
    refine ⟨hchi1, ?_⟩
    have hfac : HasDerivAt (fun t : ℝ => k_vac + 1 / t) (0 + (0 * x - 1 * 1) / x ^ 2) x :=
      (hasDerivAt_const x k_vac).add ((hasDerivAt_const x (1 : ℝ)).div (hasDerivAt_id x) hx.ne')
    have hsub : HasDerivAt (fun t : ℝ => 1 - chi_yukawa C x_max k_vac t)
        (0 - chi_yukawa_deriv C x_max k_vac x) x :=
      (hasDerivAt_const x (1 : ℝ)).sub hchi1
    unfold chi_yukawa_deriv
    refine (hfac.mul hsub).congr_deriv ?_
    unfold chi_yukawa_deriv
    field_simp [hx.ne']
    ring
  · intro K_eff delta_alpha_inf chi_surf chi_leo chi_meo hK hda hden
    field_simp [hK, hda, hden]
  · intro R h_leo h_meo hR hleo hmeo
    have hRl : 0 < R + h_leo := by linarith
    have hRm : 0 < R + h_meo := by linarith
    have h1l : 1 + h_leo / R ≠ 0 := by positivity
    have h1m : 1 + h_meo / R ≠ 0 := by positivity
    have hden : 1 - 1 / (1 + h_leo / R) ≠ 0 := by
      have h : 1 - 1 / (1 + h_leo / R) = h_leo / (R + h_leo) := by
        field_simp [hR.ne', h1l, hRl.ne']
        ring
      rw [h]
      positivity
    field_simp [hR.ne', hleo.ne', hmeo.ne', hRl.ne', hRm.ne', h1l, h1m, hden]
    ring

public theorem lax_phillips_scattering_operator_identities :
    (∀ E : ℝ, 0 < E →
      HasDerivAt (fun x : ℝ => (x / (2 * Real.pi)) * Real.log (x / (2 * Real.pi * Real.exp 1)) + 1)
        (Real.log (E / (2 * Real.pi)) / (2 * Real.pi)) E) ∧
    (∀ (sigma tau x : ℝ), 0 < x →
      let s : ℂ := (sigma : ℂ) + Complex.I * (tau : ℂ)
      let psi : ℝ → ℂ := fun t => Complex.exp (-s * (Real.log t : ℂ))
      HasDerivAt psi ((-s / (x : ℂ)) * psi x) x ∧
      (-Complex.I * ((x : ℂ) * ((-s / (x : ℂ)) * psi x) + (1 / 2 : ℂ) * psi x) =
        ((-(tau : ℂ)) + Complex.I * (((sigma - 1 / 2 : ℝ) : ℂ))) * psi x) ∧
      (sigma - 1 / 2 = 0 ↔ sigma = 1 / 2)) ∧
    (∀ beta : ℝ, (1 / 2 : ℝ) - beta / 2 = 1 / 4 ↔ beta = 1 / 2) := by
  refine ⟨?_, ?_, ?_⟩
  · intro E hE
    have hpi : 0 < Real.pi := Real.pi_pos
    have hexp1 : 0 < Real.exp 1 := Real.exp_pos 1
    have hdenom : 0 < 2 * Real.pi * Real.exp 1 := by positivity
    have harg_pos : 0 < E / (2 * Real.pi * Real.exp 1) := div_pos hE hdenom
    have h1 : HasDerivAt (fun x : ℝ => x / (2 * Real.pi)) (1 / (2 * Real.pi)) E :=
      (hasDerivAt_id E).div_const (2 * Real.pi)
    have harg : HasDerivAt (fun x : ℝ => x / (2 * Real.pi * Real.exp 1))
        (1 / (2 * Real.pi * Real.exp 1)) E :=
      (hasDerivAt_id E).div_const (2 * Real.pi * Real.exp 1)
    have hlog : HasDerivAt (fun x : ℝ => Real.log (x / (2 * Real.pi * Real.exp 1)))
        ((E / (2 * Real.pi * Real.exp 1))⁻¹ * (1 / (2 * Real.pi * Real.exp 1))) E := by
      simpa [Function.comp_def] using (Real.hasDerivAt_log harg_pos.ne').comp E harg
    have hmul := (h1.mul hlog).add_const (1 : ℝ)
    refine hmul.congr_deriv ?_
    have hlog_split :
        Real.log (E / (2 * Real.pi * Real.exp 1)) = Real.log (E / (2 * Real.pi)) - 1 := by
      have hrew : E / (2 * Real.pi * Real.exp 1) = (E / (2 * Real.pi)) / Real.exp 1 := by
        field_simp [hpi.ne', hexp1.ne']
      rw [hrew, Real.log_div (by positivity) hexp1.ne', Real.log_exp]
    rw [hlog_split]
    field_simp [hE.ne', hpi.ne', hexp1.ne']
    ring
  · intro sigma tau x hx
    dsimp only
    have hx_ne : (x : ℂ) ≠ 0 := by exact_mod_cast hx.ne'
    have hlogR : HasDerivAt Real.log (1 / x) x := by
      refine (Real.hasDerivAt_log hx.ne').congr_deriv ?_
      field_simp [hx.ne']
    have hlogC : HasDerivAt (fun t : ℝ => (Real.log t : ℂ)) ((1 / x : ℝ) : ℂ) x :=
      hlogR.ofReal_comp
    have hmulC : HasDerivAt (fun t : ℝ => -((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log t : ℂ))
        (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * ((1 / x : ℝ) : ℂ)) x :=
      hlogC.const_mul (-((sigma : ℂ) + Complex.I * (tau : ℂ)))
    have hexpC : HasDerivAt
        (fun t : ℝ => Complex.exp (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log t : ℂ)))
        (Complex.exp (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log x : ℂ)) *
          (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * ((1 / x : ℝ) : ℂ))) x :=
      hmulC.cexp
    refine ⟨?_, ?_, ?_⟩
    · refine hexpC.congr_deriv ?_
      push_cast
      ring
    · have hI2 : Complex.I ^ 2 = -1 := Complex.I_sq
      have hsimp :
          -Complex.I * ((x : ℂ) * (-((sigma : ℂ) + Complex.I * (tau : ℂ)) / (x : ℂ)) + (1 / 2 : ℂ)) =
            -(tau : ℂ) + Complex.I * ((sigma : ℂ) - 1 / 2) := by
        rw [mul_div_cancel₀ _ hx_ne]
        ring_nf
        rw [hI2]
        ring
      push_cast
      calc
        -Complex.I *
            ((x : ℂ) * (-((sigma : ℂ) + Complex.I * (tau : ℂ)) / (x : ℂ) *
                Complex.exp (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log x : ℂ))) +
              1 / 2 * Complex.exp (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log x : ℂ)))
            = (-Complex.I *
                ((x : ℂ) * (-((sigma : ℂ) + Complex.I * (tau : ℂ)) / (x : ℂ)) + (1 / 2 : ℂ))) *
                Complex.exp (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log x : ℂ)) := by ring
        _ = (-(tau : ℂ) + Complex.I * ((sigma : ℂ) - 1 / 2)) *
              Complex.exp (-((sigma : ℂ) + Complex.I * (tau : ℂ)) * (Real.log x : ℂ)) := by
            rw [hsimp]
    · constructor <;> intro h <;> linarith
  · intro beta
    constructor <;> intro h <;> linarith

#print axioms gl2_f2_mulEquiv_perm_p1
#print axioms division_free_prime_counting_identity
#print axioms koide_positive_cone_quarter_circle
#print axioms prime_gauge_electroweak_and_freezeout_bounds
#print axioms symmetron_screening_and_orbital_jump_invariance
#print axioms lax_phillips_scattering_operator_identities
