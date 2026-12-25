module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
public import Mathlib.Analysis.SpecialFunctions.Pow.Real
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public noncomputable def doran_mass_profile (G c a r_minus r_plus lam r : ℝ) : ℝ :=
  (c ^ 2 / (2 * G)) * (r + a ^ 2 / r) + lam * (r - r_minus) ^ 3 * (r_plus - r)

public noncomputable def doran_delta (G c a r_minus r_plus lam r : ℝ) : ℝ :=
  r ^ 2 - (2 * G / c ^ 2) * (doran_mass_profile G c a r_minus r_plus lam r) * r + a ^ 2

public noncomputable def doran_delta_deriv (G c r_minus r_plus lam r : ℝ) : ℝ :=
  -(2 * G / c ^ 2) * lam *
    ((r - r_minus) ^ 3 * (r_plus - r) + 3 * r * (r - r_minus) ^ 2 * (r_plus - r) -
      r * (r - r_minus) ^ 3)

public theorem doran_smooth_horizon_calculus
    (G c a r_minus r_plus lam : ℝ)
    (hG : 0 < G) (hc : 0 < c) (ha : 0 < a)
    (har : a < r_minus) (hrr : r_minus < r_plus) (hlam : 0 < lam) :
    (doran_delta G c a r_minus r_plus lam r_minus = 0 ∧
      doran_delta G c a r_minus r_plus lam r_plus = 0) ∧
    HasDerivAt (doran_mass_profile G c a r_minus r_plus lam)
      ((c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2)) r_minus ∧
    ((∀ r > 0, HasDerivAt (doran_delta G c a r_minus r_plus lam)
        (doran_delta_deriv G c r_minus r_plus lam r) r) ∧
      doran_delta_deriv G c r_minus r_plus lam r_minus = 0 ∧
      HasDerivAt (doran_delta_deriv G c r_minus r_plus lam) 0 r_minus) ∧
    (HasDerivAt (doran_delta G c a r_minus r_plus lam)
        ((2 * G / c ^ 2) * lam * r_plus * (r_plus - r_minus) ^ 3) r_plus ∧
      0 < (2 * G / c ^ 2) * lam * r_plus * (r_plus - r_minus) ^ 3) ∧
    (∀ r, r_minus < r → r < r_plus → doran_delta G c a r_minus r_plus lam r < 0) := by
  have hr_minus : 0 < r_minus := lt_trans ha har
  have hr_plus : 0 < r_plus := lt_trans hr_minus hrr
  have hdelta_eq : ∀ r : ℝ, r ≠ 0 →
      doran_delta G c a r_minus r_plus lam r =
        -(2 * G / c ^ 2) * lam * r * (r - r_minus) ^ 3 * (r_plus - r) := by
    intro r hr
    unfold doran_delta doran_mass_profile
    field_simp
    ring
  have h_roots :
      doran_delta G c a r_minus r_plus lam r_minus = 0 ∧
        doran_delta G c a r_minus r_plus lam r_plus = 0 := by
    constructor
    · rw [hdelta_eq r_minus hr_minus.ne']
      ring
    · rw [hdelta_eq r_plus hr_plus.ne']
      ring
  have h_mass_deriv :
      HasDerivAt (doran_mass_profile G c a r_minus r_plus lam)
        ((c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2)) r_minus := by
    have h1 : HasDerivAt (fun r : ℝ => r + a ^ 2 / r)
        (1 + (0 * r_minus - a ^ 2 * 1) / r_minus ^ 2) r_minus :=
      (hasDerivAt_id r_minus).add
        ((hasDerivAt_const r_minus (a ^ 2)).div (hasDerivAt_id r_minus) hr_minus.ne')
    have h2 : HasDerivAt (fun r : ℝ => (c ^ 2 / (2 * G)) * (r + a ^ 2 / r))
        ((c ^ 2 / (2 * G)) * (1 + (0 * r_minus - a ^ 2 * 1) / r_minus ^ 2)) r_minus :=
      h1.const_mul (c ^ 2 / (2 * G))
    have h3 : HasDerivAt (fun r : ℝ => lam * (r - r_minus) ^ 3)
        (lam * (3 * (r_minus - r_minus) ^ (3 - 1) * 1)) r_minus :=
      (((hasDerivAt_id r_minus).sub_const r_minus).pow 3).const_mul lam
    have h4 : HasDerivAt (fun r : ℝ => r_plus - r) (0 - 1) r_minus :=
      (hasDerivAt_const r_minus r_plus).sub (hasDerivAt_id r_minus)
    have h5 := h2.add (h3.mul h4)
    refine h5.congr_deriv ?_
    field_simp
    ring
  have h_delta_hasDeriv :
      ∀ r > 0, HasDerivAt (doran_delta G c a r_minus r_plus lam)
        (doran_delta_deriv G c r_minus r_plus lam r) r := by
    intro r hr
    have h1 : HasDerivAt (fun x : ℝ => -(2 * G / c ^ 2) * lam * x)
        (-(2 * G / c ^ 2) * lam * 1) r :=
      (hasDerivAt_id r).const_mul (-(2 * G / c ^ 2) * lam)
    have h2 : HasDerivAt (fun x : ℝ => (x - r_minus) ^ 3)
        (3 * (r - r_minus) ^ (3 - 1) * 1) r :=
      ((hasDerivAt_id r).sub_const r_minus).pow 3
    have h3 : HasDerivAt (fun x : ℝ => r_plus - x) (0 - 1) r :=
      (hasDerivAt_const r r_plus).sub (hasDerivAt_id r)
    have hpoly : HasDerivAt
        (fun x : ℝ => -(2 * G / c ^ 2) * lam * x * (x - r_minus) ^ 3 * (r_plus - x))
        (doran_delta_deriv G c r_minus r_plus lam r) r := by
      refine ((h1.mul h2).mul h3).congr_deriv ?_
      unfold doran_delta_deriv
      simp only [Pi.mul_apply]
      ring
    have heq : doran_delta G c a r_minus r_plus lam =ᶠ[nhds r]
        fun x : ℝ => -(2 * G / c ^ 2) * lam * x * (x - r_minus) ^ 3 * (r_plus - x) :=
      Filter.eventuallyEq_of_mem (Ioi_mem_nhds hr) (fun x hx => hdelta_eq x (ne_of_gt hx))
    exact hpoly.congr_of_eventuallyEq heq
  have h_deriv_zero : doran_delta_deriv G c r_minus r_plus lam r_minus = 0 := by
    unfold doran_delta_deriv
    ring
  have h_second_deriv : HasDerivAt (doran_delta_deriv G c r_minus r_plus lam) 0 r_minus := by
    have hp3 : HasDerivAt (fun x : ℝ => (x - r_minus) ^ 3)
        (3 * (r_minus - r_minus) ^ (3 - 1) * 1) r_minus :=
      ((hasDerivAt_id r_minus).sub_const r_minus).pow 3
    have hp2 : HasDerivAt (fun x : ℝ => (x - r_minus) ^ 2)
        (2 * (r_minus - r_minus) ^ (2 - 1) * 1) r_minus :=
      ((hasDerivAt_id r_minus).sub_const r_minus).pow 2
    have hsub : HasDerivAt (fun x : ℝ => r_plus - x) (0 - 1) r_minus :=
      (hasDerivAt_const r_minus r_plus).sub (hasDerivAt_id r_minus)
    have ht1 := hp3.mul hsub
    have ht2 := (((hasDerivAt_id r_minus).const_mul 3).mul hp2).mul hsub
    have ht3 := (hasDerivAt_id r_minus).mul hp3
    have hall := ((ht1.add ht2).sub ht3).const_mul (-(2 * G / c ^ 2) * lam)
    refine hall.congr_deriv ?_
    simp only [Pi.mul_apply, id_eq]
    ring
  have h_rplus_deriv :
      HasDerivAt (doran_delta G c a r_minus r_plus lam)
        ((2 * G / c ^ 2) * lam * r_plus * (r_plus - r_minus) ^ 3) r_plus ∧
        0 < (2 * G / c ^ 2) * lam * r_plus * (r_plus - r_minus) ^ 3 := by
    constructor
    · refine (h_delta_hasDeriv r_plus hr_plus).congr_deriv ?_
      unfold doran_delta_deriv
      ring
    · have hsub : 0 < r_plus - r_minus := sub_pos.mpr hrr
      positivity
  have h_neg :
      ∀ r, r_minus < r → r < r_plus → doran_delta G c a r_minus r_plus lam r < 0 := by
    intro r hr1 hr2
    have hr0 : 0 < r := lt_trans hr_minus hr1
    rw [hdelta_eq r hr0.ne']
    have h1 : 0 < r - r_minus := sub_pos.mpr hr1
    have h2 : 0 < r_plus - r := sub_pos.mpr hr2
    have hpos : 0 < (2 * G / c ^ 2) * lam * r * (r - r_minus) ^ 3 * (r_plus - r) := by
      positivity
    linarith
  exact ⟨h_roots, h_mass_deriv, ⟨h_delta_hasDeriv, h_deriv_zero, h_second_deriv⟩,
    h_rplus_deriv, h_neg⟩

public theorem type_ii1_entropy_elasticity_and_telescoping :
    (∀ Omega : ℝ, 1 < Omega →
      HasDerivAt Real.log (1 / Omega) Omega ∧
      Omega * (1 / Omega) / Real.log Omega = 1 / Real.log Omega ∧
      0 < 1 / Real.log Omega) ∧
    (∀ Omega1 k1 k2 : ℝ, 0 < Omega1 → 0 < k1 → 0 < k2 →
      (Real.log (Omega1 * k1 * k2) - Real.log (Omega1 * k1)) +
        (Real.log (Omega1 * k1) - Real.log Omega1) = Real.log (k1 * k2)) := by
  constructor
  · intro Omega hOmega
    have hO_pos : 0 < Omega := by linarith
    have hlog_pos : 0 < Real.log Omega := Real.log_pos hOmega
    refine ⟨?_, ?_, ?_⟩
    · refine (Real.hasDerivAt_log hO_pos.ne').congr_deriv ?_
      field_simp
    · have hmul : Omega * (1 / Omega) = 1 := by field_simp
      rw [hmul]
    · positivity
  · intro Omega1 k1 k2 hO1 hk1 hk2
    have hk12 : 0 < k1 * k2 := mul_pos hk1 hk2
    have hmul : Omega1 * k1 * k2 = Omega1 * (k1 * k2) := by ring
    rw [hmul, Real.log_mul hO1.ne' hk12.ne']
    ring

public theorem maxwell_4d_conformal_uniqueness :
    ∀ (A D : ℝ), 0 < A → A ≠ 1 →
      (Real.rpow A D * Real.rpow A (-2 : ℝ) * Real.rpow A (-2 : ℝ) = 1 ↔ D = 4) := by
  intro A D hA hA1
  change A ^ D * A ^ (-2 : ℝ) * A ^ (-2 : ℝ) = 1 ↔ D = 4
  have hcomb : A ^ D * A ^ (-2 : ℝ) * A ^ (-2 : ℝ) = A ^ (D - 4) := by
    rw [← Real.rpow_add hA, ← Real.rpow_add hA]
    congr 1
    ring
  rw [hcomb]
  constructor
  · intro h
    rw [Real.rpow_def_of_pos hA] at h
    have h_exp : Real.log A * (D - 4) = 0 := Real.exp_injective (by simpa using h)
    have hlog_ne : Real.log A ≠ 0 := by
      intro hlog
      have : A = 1 := by
        calc A = Real.exp (Real.log A) := (Real.exp_log hA).symm
          _ = Real.exp 0 := by rw [hlog]
          _ = 1 := Real.exp_zero
      exact hA1 this
    have hD4 : D - 4 = 0 := (mul_eq_zero.mp h_exp).resolve_left hlog_ne
    linarith
  · intro hD
    rw [hD]
    norm_num

#print axioms doran_smooth_horizon_calculus
#print axioms type_ii1_entropy_elasticity_and_telescoping
#print axioms maxwell_4d_conformal_uniqueness
