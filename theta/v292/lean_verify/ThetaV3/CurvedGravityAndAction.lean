module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
public import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
public import ThetaV3.DeformedSemiring
public import ThetaV3.CosmoAndScreening
import all ThetaV3.DeformedSemiring
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Comp
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Analysis.SpecialFunctions.Log.Deriv
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv
import Mathlib.Data.Fintype.BigOperators
public import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public noncomputable def cov_deriv_u {n : ℕ}
    (dphi : Fin n → ℝ) (hess : Fin n → Fin n → ℝ) (gamma : Fin n → Fin n → Fin n → ℝ)
    (μ α : Fin n) : ℝ :=
  -hess μ α + ∑ lam : Fin n, gamma lam μ α * dphi lam

@[expose] public noncomputable def L_dark (N a lam_val rho_dm phi_dot : ℝ) : ℝ :=
  N * a ^ 3 * (-lam_val - (1 / 2 : ℝ) * rho_dm * (-(phi_dot ^ 2) / N ^ 2 + 1))

@[expose] public def g_pg (v : ℝ) : Matrix (Fin 2) (Fin 2) ℝ :=
  !![-(1 - v ^ 2), v; v, 1]

@[expose] public def g_pg_inv (v : ℝ) : Matrix (Fin 2) (Fin 2) ℝ :=
  !![-1, v; v, 1 - v ^ 2]

@[expose] public noncomputable def u1d_dirichlet (L x : ℝ) : ℝ :=
  Real.sin (Real.pi * x / L)

public theorem lie_invariant_one_form_ode_uniqueness (kappa : ℝ) (hk : 0 < kappa) :
    (∀ x : ℝ, HasDerivAt (fun y : ℝ => oplus_k kappa x y) (1 + kappa * x) 0) ∧
    (phi_k kappa 0 = 0 ∧
      ∀ x ∈ Set.Ioi (-1 / kappa), HasDerivAt (phi_k kappa) (1 / (1 + kappa * x)) x) ∧
    (∀ f : ℝ → ℝ,
      DifferentiableOn ℝ f (Set.Ioi (-1 / kappa)) →
      f 0 = 0 →
      (∀ x ∈ Set.Ioi (-1 / kappa), deriv f x = 1 / (1 + kappa * x)) →
      ∀ x ∈ Set.Ioi (-1 / kappa), f x = phi_k kappa x) ∧
    (∀ m : ℝ → ℝ → ℝ,
      (∀ x ∈ Set.Ioi (-1 / kappa), ∀ y ∈ Set.Ioi (-1 / kappa),
        0 < 1 + kappa * m x y ∧ phi_k kappa (m x y) = phi_k kappa x * phi_k kappa y) →
      ∀ x ∈ Set.Ioi (-1 / kappa), ∀ y ∈ Set.Ioi (-1 / kappa), m x y = otimes_k kappa x y) := by
  have hk0 : kappa ≠ 0 := ne_of_gt hk
  have hmem_pos : ∀ x ∈ Set.Ioi (-1 / kappa), 0 < 1 + kappa * x := by
    intro x hx
    have hlt : -1 / kappa < x := hx
    have hmul : -1 < kappa * x := by
      have := mul_lt_mul_of_pos_left hlt hk
      field_simp [hk0] at this
      linarith
    linarith
  have hphi_deriv : ∀ x ∈ Set.Ioi (-1 / kappa), HasDerivAt (phi_k kappa) (1 / (1 + kappa * x)) x := by
    intro x hx
    have hpos : 0 < 1 + kappa * x := hmem_pos x hx
    have hlin : HasDerivAt (fun t : ℝ => 1 + kappa * t) kappa x := by
      simpa using ((hasDerivAt_id x).const_mul kappa).const_add (1 : ℝ)
    have hlog : HasDerivAt (fun t : ℝ => Real.log (1 + kappa * t)) (kappa / (1 + kappa * x)) x := by
      have h := (Real.hasDerivAt_log hpos.ne').comp x hlin
      refine h.congr_deriv ?_
      field_simp [hpos.ne']
    have hdiv := hlog.div_const kappa
    refine hdiv.congr_deriv ?_
    field_simp [hk0, hpos.ne']
  have hphi0 : phi_k kappa 0 = 0 := by
    unfold phi_k
    simp
  have h0_mem : (0 : ℝ) ∈ Set.Ioi (-1 / kappa) := by
    change -1 / kappa < 0
    have : 0 < 1 / kappa := by positivity
    linarith [neg_div kappa (1 : ℝ)]
  refine ⟨?_, ⟨hphi0, hphi_deriv⟩, ?_, ?_⟩
  · intro x
    have h1 : HasDerivAt (fun y : ℝ => x + y + kappa * x * y) (0 + 1 + kappa * x * 1) 0 := by
      exact ((hasDerivAt_const 0 x).add (hasDerivAt_id 0)).add ((hasDerivAt_id 0).const_mul (kappa * x))
    refine h1.congr_deriv ?_
    ring
  · intro f hf hf0 hfd
    have hphi_diff : DifferentiableOn ℝ (phi_k kappa) (Set.Ioi (-1 / kappa)) :=
      fun x hx => (hphi_deriv x hx).differentiableAt.differentiableWithinAt
    have heq_deriv : Set.EqOn (deriv f) (deriv (phi_k kappa)) (Set.Ioi (-1 / kappa)) := by
      intro x hx
      rw [hfd x hx, (hphi_deriv x hx).deriv]
    exact IsOpen.eqOn_of_deriv_eq isOpen_Ioi isPreconnected_Ioi hf hphi_diff heq_deriv h0_mem (by rw [hf0, hphi0])
  · intro m hm x hx y hy
    have hbij := phi_k_bijection kappa hk
    have hpos : 0 < 1 + kappa * m x y := (hm x hx y hy).1
    have hphi_eq : phi_k kappa (m x y) = phi_k kappa x * phi_k kappa y := (hm x hx y hy).2
    calc
      m x y = phi_k_inv kappa (phi_k kappa (m x y)) := (hbij.2 (m x y) hpos).symm
      _ = phi_k_inv kappa (phi_k kappa x * phi_k kappa y) := by rw [hphi_eq]
      _ = otimes_k kappa x y := rfl

public theorem torsion_free_unit_gradient_geodesic {n : ℕ}
    (dphi : Fin n → ℝ) (hess : Fin n → Fin n → ℝ) (gamma : Fin n → Fin n → Fin n → ℝ)
    (h_hess : ∀ μ α : Fin n, hess μ α = hess α μ)
    (h_torsion : ∀ lam μ α : Fin n, gamma lam μ α = gamma lam α μ) :
    (∀ μ α : Fin n, cov_deriv_u dphi hess gamma μ α = cov_deriv_u dphi hess gamma α μ) ∧
    (∀ u_up : Fin n → ℝ,
      (∀ α : Fin n, ∑ μ : Fin n, u_up μ * cov_deriv_u dphi hess gamma α μ = 0) →
      ∀ α : Fin n, ∑ μ : Fin n, u_up μ * cov_deriv_u dphi hess gamma μ α = 0) := by
  have hsym : ∀ μ α : Fin n, cov_deriv_u dphi hess gamma μ α = cov_deriv_u dphi hess gamma α μ := by
    intro μ α
    unfold cov_deriv_u
    rw [h_hess μ α]
    congr 1
    apply Finset.sum_congr rfl
    intro lam _
    rw [h_torsion lam μ α]
  refine ⟨hsym, ?_⟩
  intro u_up hnorm α
  have hrewrite :
      ∑ μ : Fin n, u_up μ * cov_deriv_u dphi hess gamma μ α =
        ∑ μ : Fin n, u_up μ * cov_deriv_u dphi hess gamma α μ := by
    apply Finset.sum_congr rfl
    intro μ _
    rw [hsym μ α]
  rw [hrewrite]
  exact hnorm α

public theorem master_action_euler_lagrange_dark_sector :
    (∀ N a lam_val rho_dm phi_dot : ℝ, 0 < N → 0 < a →
      HasDerivAt (fun r : ℝ => L_dark N a lam_val r phi_dot)
        (-(1 / 2 : ℝ) * N * a ^ 3 * (-(phi_dot ^ 2) / N ^ 2 + 1)) rho_dm ∧
      ((-(1 / 2 : ℝ) * N * a ^ 3 * (-(phi_dot ^ 2) / N ^ 2 + 1) = 0) ↔ phi_dot ^ 2 = N ^ 2)) ∧
    (∀ a lam_val rho_dm : ℝ, 0 < a →
      HasDerivAt (fun N : ℝ => L_dark N a lam_val rho_dm 1) (-(a ^ 3 * (lam_val + rho_dm))) 1 ∧
      HasDerivAt (fun s : ℝ => L_dark 1 s lam_val rho_dm 1) (3 * a ^ 2 * (-lam_val)) a ∧
      (lam_val ≠ 0 → (-lam_val) / lam_val = -1)) ∧
    (∀ (a rho_dm phi Lam : ℝ → ℝ) (a_dot rho_dot dLam t : ℝ),
      0 < a t →
      HasDerivAt a a_dot t →
      HasDerivAt rho_dm rho_dot t →
      HasDerivAt phi 1 t →
      HasDerivAt Lam dLam (phi t) →
      HasDerivAt (fun s : ℝ => a s ^ 3 * rho_dm s)
        (a t ^ 3 * (rho_dot + 3 * (a_dot / a t) * rho_dm t)) t ∧
      (a t ^ 3 * (rho_dot + 3 * (a_dot / a t) * rho_dm t) = -(a t ^ 3 * dLam) ↔
        rho_dot + 3 * (a_dot / a t) * rho_dm t = -dLam)) := by
  refine ⟨?_, ?_, ?_⟩
  · intro N a lam_val rho_dm phi_dot hN ha
    have hderiv :
        HasDerivAt (fun r : ℝ => L_dark N a lam_val r phi_dot)
          (-(1 / 2 : ℝ) * N * a ^ 3 * (-(phi_dot ^ 2) / N ^ 2 + 1)) rho_dm := by
      unfold L_dark
      have h1 : HasDerivAt (fun r : ℝ => -lam_val - (1 / 2 : ℝ) * r * (-(phi_dot ^ 2) / N ^ 2 + 1))
          (0 - ((1 / 2 : ℝ) * 1) * (-(phi_dot ^ 2) / N ^ 2 + 1)) rho_dm :=
        (hasDerivAt_const rho_dm (-lam_val)).sub
          (((hasDerivAt_id rho_dm).const_mul (1 / 2 : ℝ)).mul_const (-(phi_dot ^ 2) / N ^ 2 + 1))
      have h2 := h1.const_mul (N * a ^ 3)
      refine h2.congr_deriv ?_
      ring
    refine ⟨hderiv, ?_⟩
    have hpref : -(1 / 2 : ℝ) * N * a ^ 3 ≠ 0 := by
      have : 0 < (1 / 2 : ℝ) * N * a ^ 3 := by positivity
      linarith
    have hN2 : N ^ 2 ≠ 0 := by positivity
    constructor
    · intro h0
      have hfac : -(phi_dot ^ 2) / N ^ 2 + 1 = 0 := (mul_eq_zero.mp h0).resolve_left hpref
      field_simp [hN2] at hfac
      linarith
    · intro hsq
      rw [hsq, neg_div, div_self hN2]
      ring
  · intro a lam_val rho_dm ha
    refine ⟨?_, ?_, ?_⟩
    · have hN1 : (1 : ℝ) ≠ 0 := one_ne_zero
      have hpow : HasDerivAt (fun N : ℝ => N ^ 2) ((2 : ℕ) * (1 : ℝ) ^ (2 - 1)) 1 :=
        hasDerivAt_pow 2 1
      have hdiv : HasDerivAt (fun N : ℝ => -((1 : ℝ) ^ 2) / N ^ 2)
          ((0 * (1 : ℝ) ^ 2 - (-((1 : ℝ) ^ 2)) * ((2 : ℕ) * (1 : ℝ) ^ (2 - 1))) / ((1 : ℝ) ^ 2) ^ 2) 1 :=
        (hasDerivAt_const (1 : ℝ) (-((1 : ℝ) ^ 2))).div hpow (by norm_num)
      have hinner : HasDerivAt (fun N : ℝ => -lam_val - (1 / 2 : ℝ) * rho_dm * (-((1 : ℝ) ^ 2) / N ^ 2 + 1))
          (0 - (1 / 2 : ℝ) * rho_dm *
            ((0 * (1 : ℝ) ^ 2 - (-((1 : ℝ) ^ 2)) * ((2 : ℕ) * (1 : ℝ) ^ (2 - 1))) / ((1 : ℝ) ^ 2) ^ 2)) 1 :=
        (hasDerivAt_const (1 : ℝ) (-lam_val)).sub
          ((hdiv.add_const 1).const_mul ((1 / 2 : ℝ) * rho_dm))
      have hprod := ((hasDerivAt_id (1 : ℝ)).mul_const (a ^ 3)).mul hinner
      refine hprod.congr_deriv ?_
      simp only [id_eq]
      ring
    · have ha3 : HasDerivAt (fun s : ℝ => s ^ 3) ((3 : ℕ) * a ^ (3 - 1)) a := hasDerivAt_pow 3 a
      have hL : HasDerivAt (fun s : ℝ => L_dark 1 s lam_val rho_dm 1)
          (1 * ((3 : ℕ) * a ^ (3 - 1)) * (-lam_val - (1 / 2 : ℝ) * rho_dm * (-(1 ^ 2) / 1 ^ 2 + 1))) a := by
        unfold L_dark
        exact (ha3.const_mul (1 : ℝ)).mul_const _
      refine hL.congr_deriv ?_
      ring
    · intro hlam
      rw [neg_div, div_self hlam]
  · intro a rho_dm phi Lam a_dot rho_dot dLam t ha h_a h_rho _ _
    have ha3 : HasDerivAt (fun s : ℝ => a s ^ 3) (3 * a t ^ (3 - 1) * a_dot) t := h_a.pow 3
    have hp : HasDerivAt (fun s : ℝ => a s ^ 3 * rho_dm s)
        (a t ^ 3 * (rho_dot + 3 * (a_dot / a t) * rho_dm t)) t := by
      refine (ha3.mul h_rho).congr_deriv ?_
      field_simp [ha.ne']
      ring
    refine ⟨hp, ?_⟩
    have ha3_ne : a t ^ 3 ≠ 0 := by positivity
    constructor
    · intro h
      have h' : a t ^ 3 * (rho_dot + 3 * (a_dot / a t) * rho_dm t + dLam) = 0 := by linarith
      have h0 : rho_dot + 3 * (a_dot / a t) * rho_dm t + dLam = 0 :=
        (mul_eq_zero.mp h').resolve_left ha3_ne
      linarith
    · intro h
      rw [h]
      ring

public theorem painleve_gullstrand_metric_and_kretschmann :
    (∀ v : ℝ,
      Matrix.det (g_pg v) = -1 ∧
      g_pg v * g_pg_inv v = 1 ∧
      g_pg_inv v * g_pg v = 1 ∧
      Matrix.mulVec (g_pg_inv v) ![-1, 0] = ![1, -v] ∧
      dotProduct ![-1, 0] (Matrix.mulVec (g_pg_inv v) ![-1, 0]) = -1) ∧
    (∀ G M c r : ℝ, 0 < c → 0 < r →
      HasDerivAt (fun x : ℝ => G * M / (c ^ 2 * x)) (-(G * M / (c ^ 2 * r ^ 2))) r ∧
      HasDerivAt (fun x : ℝ => -(G * M / (c ^ 2 * x ^ 2))) (2 * G * M / (c ^ 2 * r ^ 3)) r ∧
      4 * (-(2 * G * M / (c ^ 2 * r ^ 3))) ^ 2 +
        4 * (G * M / (c ^ 2 * r ^ 3)) ^ 2 +
        4 * (G * M / (c ^ 2 * r ^ 3)) ^ 2 +
        4 * (-(G * M / (c ^ 2 * r ^ 3))) ^ 2 +
        4 * (-(G * M / (c ^ 2 * r ^ 3))) ^ 2 +
        4 * (2 * G * M / (c ^ 2 * r ^ 3)) ^ 2 =
      48 * G ^ 2 * M ^ 2 / (c ^ 4 * r ^ 6)) := by
  constructor
  · intro v
    refine ⟨?_, ?_, ?_, ?_, ?_⟩
    · unfold g_pg
      rw [Matrix.det_fin_two_of]
      ring
    · ext i j
      fin_cases i <;> fin_cases j <;> simp [g_pg, g_pg_inv, Matrix.mul_apply, Fin.sum_univ_two] <;> ring
    · ext i j
      fin_cases i <;> fin_cases j <;> simp [g_pg, g_pg_inv, Matrix.mul_apply, Fin.sum_univ_two] <;> ring
    · ext i
      fin_cases i <;> simp [g_pg_inv, Matrix.mulVec, dotProduct, Fin.sum_univ_two]
    · simp [g_pg_inv, Matrix.mulVec, dotProduct, Fin.sum_univ_two]
  · intro G M c r hc hr
    have hc2 : c ^ 2 ≠ 0 := by positivity
    have hr0 : r ≠ 0 := hr.ne'
    refine ⟨?_, ?_, ?_⟩
    · have h1 : HasDerivAt (fun x : ℝ => G * M / (c ^ 2 * x))
          ((0 * (c ^ 2 * r) - G * M * (c ^ 2 * 1)) / (c ^ 2 * r) ^ 2) r :=
        (hasDerivAt_const r (G * M)).div ((hasDerivAt_id r).const_mul (c ^ 2)) (mul_ne_zero hc2 hr0)
      refine h1.congr_deriv ?_
      field_simp [hc2, hr0]
      ring
    · have hpow : HasDerivAt (fun x : ℝ => c ^ 2 * x ^ 2) (c ^ 2 * ((2 : ℕ) * r ^ (2 - 1))) r :=
        (hasDerivAt_pow 2 r).const_mul (c ^ 2)
      have hdiv : HasDerivAt (fun x : ℝ => G * M / (c ^ 2 * x ^ 2))
          ((0 * (c ^ 2 * r ^ 2) - G * M * (c ^ 2 * ((2 : ℕ) * r ^ (2 - 1)))) / (c ^ 2 * r ^ 2) ^ 2) r :=
        (hasDerivAt_const r (G * M)).div hpow (by positivity)
      refine hdiv.neg.congr_deriv ?_
      field_simp [hc2, hr0]
      ring
    · field_simp [hc2, hr0]
      ring

public theorem dirichlet_3d_cavity_helmholtz_eigenmode :
    (∀ L : ℝ, 0 < L →
      u1d_dirichlet L 0 = 0 ∧
      u1d_dirichlet L L = 0 ∧
      ∀ x : ℝ,
        HasDerivAt (u1d_dirichlet L) ((Real.pi / L) * Real.cos (Real.pi * x / L)) x ∧
        HasDerivAt (fun t : ℝ => (Real.pi / L) * Real.cos (Real.pi * t / L))
          (-((Real.pi / L) ^ 2) * u1d_dirichlet L x) x) ∧
    (∀ Lx Ly Lz mu : ℝ, 0 < Lx → 0 < Ly → 0 < Lz → 0 < mu →
      Lx < Real.pi / mu →
      mu ^ 2 < (Real.pi / Lx) ^ 2 + (Real.pi / Ly) ^ 2 + (Real.pi / Lz) ^ 2) := by
  constructor
  · intro L hL
    refine ⟨?_, ?_, ?_⟩
    · unfold u1d_dirichlet
      simp
    · unfold u1d_dirichlet
      rw [mul_div_cancel_right₀ Real.pi hL.ne', Real.sin_pi]
    · intro x
      have harg : HasDerivAt (fun t : ℝ => Real.pi * t / L) (Real.pi / L) x := by
        have h := ((hasDerivAt_id x).const_mul Real.pi).div_const L
        refine h.congr_deriv ?_
        ring
      constructor
      · have hsin := (Real.hasDerivAt_sin (Real.pi * x / L)).comp x harg
        refine hsin.congr_deriv ?_
        ring
      · have hcos := ((Real.hasDerivAt_cos (Real.pi * x / L)).comp x harg).const_mul (Real.pi / L)
        refine hcos.congr_deriv ?_
        unfold u1d_dirichlet
        ring
  · intro Lx Ly Lz mu hLx hLy hLz hmu hlt
    have hmul : mu * Lx < Real.pi := by
      have h := mul_lt_mul_of_pos_left hlt hmu
      field_simp [hmu.ne'] at h
      linarith
    have hdiv : mu < Real.pi / Lx := (lt_div_iff₀ hLx).mpr hmul
    have hsq : mu ^ 2 < (Real.pi / Lx) ^ 2 := by nlinarith
    have hy : 0 < (Real.pi / Ly) ^ 2 := by positivity
    have hz : 0 < (Real.pi / Lz) ^ 2 := by positivity
    linarith

#print axioms lie_invariant_one_form_ode_uniqueness
#print axioms torsion_free_unit_gradient_geodesic
#print axioms master_action_euler_lagrange_dark_sector
#print axioms painleve_gullstrand_metric_and_kretschmann
#print axioms dirichlet_3d_cavity_helmholtz_eigenmode
