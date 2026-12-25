module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.SpecialFunctions.Log.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
import Mathlib.Analysis.SpecialFunctions.Log.Deriv
import Mathlib.Analysis.Calculus.Deriv.Comp
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

public noncomputable def phi_k (kappa x : ℝ) : ℝ :=
  Real.log (1 + kappa * x) / kappa

public noncomputable def phi_k_inv (kappa u : ℝ) : ℝ :=
  (Real.exp (kappa * u) - 1) / kappa

public noncomputable def oplus_k (kappa x y : ℝ) : ℝ :=
  x + y + kappa * x * y

public noncomputable def otimes_k (kappa x y : ℝ) : ℝ :=
  phi_k_inv kappa (phi_k kappa x * phi_k kappa y)

public noncomputable def one_k (kappa : ℝ) : ℝ :=
  (Real.exp kappa - 1) / kappa

public noncomputable def sym_portal (kappa x : ℝ) : ℝ :=
  (otimes_k kappa x x + otimes_k kappa (-x) (-x)) / 2

public theorem phi_k_bijection (kappa : ℝ) (hk : 0 < kappa) :
    (∀ u : ℝ, 0 < 1 + kappa * phi_k_inv kappa u ∧ phi_k kappa (phi_k_inv kappa u) = u) ∧
    (∀ x : ℝ, 0 < 1 + kappa * x → phi_k_inv kappa (phi_k kappa x) = x) := by
  have hk0 : kappa ≠ 0 := ne_of_gt hk
  constructor
  · intro u
    have hlin : 1 + kappa * phi_k_inv kappa u = Real.exp (kappa * u) := by
      unfold phi_k_inv
      field_simp [hk0]
      ring
    constructor
    · rw [hlin]
      exact Real.exp_pos (kappa * u)
    · unfold phi_k
      rw [hlin, Real.log_exp]
      exact mul_div_cancel_left₀ u hk0
  · intro x hx
    unfold phi_k_inv phi_k
    rw [mul_div_cancel₀ _ hk0, Real.exp_log hx]
    field_simp [hk0]
    ring

public theorem deformed_commutative_ring_laws (kappa x y z : ℝ)
    (hk : 0 < kappa) (hx : 0 < 1 + kappa * x) (hy : 0 < 1 + kappa * y) (hz : 0 < 1 + kappa * z) :
    (0 < 1 + kappa * oplus_k kappa x y ∧ 0 < 1 + kappa * otimes_k kappa x y) ∧
    (phi_k kappa (oplus_k kappa x y) = phi_k kappa x + phi_k kappa y ∧
      phi_k kappa (otimes_k kappa x y) = phi_k kappa x * phi_k kappa y) ∧
    (oplus_k kappa x y = oplus_k kappa y x ∧
      oplus_k kappa (oplus_k kappa x y) z = oplus_k kappa x (oplus_k kappa y z) ∧
      oplus_k kappa x 0 = x ∧
      oplus_k kappa x (-x / (1 + kappa * x)) = 0) ∧
    (otimes_k kappa x y = otimes_k kappa y x ∧
      otimes_k kappa (otimes_k kappa x y) z = otimes_k kappa x (otimes_k kappa y z) ∧
      otimes_k kappa x (one_k kappa) = x) ∧
    otimes_k kappa x (oplus_k kappa y z) =
      oplus_k kappa (otimes_k kappa x y) (otimes_k kappa x z) := by
  have hbij := phi_k_bijection kappa hk
  have hpos_inv : ∀ u : ℝ, 0 < 1 + kappa * phi_k_inv kappa u := fun u => (hbij.1 u).1
  have hleft : ∀ u : ℝ, phi_k kappa (phi_k_inv kappa u) = u := fun u => (hbij.1 u).2
  have hright : ∀ a : ℝ, 0 < 1 + kappa * a → phi_k_inv kappa (phi_k kappa a) = a := hbij.2
  have hoplus_lin : ∀ a b : ℝ, 1 + kappa * oplus_k kappa a b = (1 + kappa * a) * (1 + kappa * b) := by
    intro a b
    unfold oplus_k
    ring
  have hoplus_pos : ∀ {a b : ℝ}, 0 < 1 + kappa * a → 0 < 1 + kappa * b →
      0 < 1 + kappa * oplus_k kappa a b := by
    intro a b ha hb
    rw [hoplus_lin]
    exact mul_pos ha hb
  have hoplus_phi : ∀ {a b : ℝ}, 0 < 1 + kappa * a → 0 < 1 + kappa * b →
      phi_k kappa (oplus_k kappa a b) = phi_k kappa a + phi_k kappa b := by
    intro a b ha hb
    unfold phi_k
    rw [hoplus_lin, Real.log_mul (ne_of_gt ha) (ne_of_gt hb), add_div]
  have hotimes_pos : ∀ a b : ℝ, 0 < 1 + kappa * otimes_k kappa a b := fun a b =>
    hpos_inv (phi_k kappa a * phi_k kappa b)
  have hotimes_phi : ∀ a b : ℝ, phi_k kappa (otimes_k kappa a b) = phi_k kappa a * phi_k kappa b :=
    fun a b => hleft (phi_k kappa a * phi_k kappa b)
  refine ⟨⟨hoplus_pos hx hy, hotimes_pos x y⟩,
    ⟨hoplus_phi hx hy, hotimes_phi x y⟩,
    ⟨?_, ?_, ?_, ?_⟩,
    ⟨?_, ?_, ?_⟩,
    ?_⟩
  · unfold oplus_k
    ring
  · unfold oplus_k
    ring
  · unfold oplus_k
    ring
  · have hx0 : 1 + kappa * x ≠ 0 := ne_of_gt hx
    unfold oplus_k
    have hmul : (x + -x / (1 + kappa * x) + kappa * x * (-x / (1 + kappa * x))) *
        (1 + kappa * x) = 0 := by
      rw [add_mul, add_mul, div_mul_cancel₀ _ hx0, mul_assoc, div_mul_cancel₀ _ hx0]
      ring
    exact (mul_eq_zero.mp hmul).resolve_right hx0
  · unfold otimes_k
    rw [mul_comm]
  · unfold otimes_k
    rw [hleft, hleft, mul_assoc]
  · have hone : one_k kappa = phi_k_inv kappa 1 := by
      unfold one_k phi_k_inv
      rw [mul_one]
    unfold otimes_k
    rw [hone, hleft, mul_one]
    exact hright x hx
  · have hrhs_pos : 0 < 1 + kappa * oplus_k kappa (otimes_k kappa x y) (otimes_k kappa x z) :=
      hoplus_pos (hotimes_pos x y) (hotimes_pos x z)
    rw [← hright _ hrhs_pos, hoplus_phi (hotimes_pos x y) (hotimes_pos x z),
      hotimes_phi x y, hotimes_phi x z]
    unfold otimes_k
    rw [hoplus_phi hy hz, mul_add]

public theorem two_leg_portal_zero_linear_coupling_and_parity (kappa : ℝ) (hk : 0 < kappa) :
    otimes_k kappa 0 0 = 0 ∧
    HasDerivAt (fun x => otimes_k kappa x x) 0 0 ∧
    (∀ x : ℝ, sym_portal kappa (-x) = sym_portal kappa x) := by
  have hk0 : kappa ≠ 0 := ne_of_gt hk
  refine ⟨?_, ?_, ?_⟩
  · unfold otimes_k phi_k phi_k_inv
    simp
  · have hlin : HasDerivAt (fun x : ℝ => 1 + kappa * x) kappa 0 := by
      simpa using ((hasDerivAt_id (0 : ℝ)).const_mul kappa).const_add (1 : ℝ)
    have hlog0 : HasDerivAt Real.log (1 : ℝ)⁻¹ (1 + kappa * 0) := by
      simpa using Real.hasDerivAt_log (one_ne_zero : (1 : ℝ) ≠ 0)
    have hlog : HasDerivAt (fun x : ℝ => Real.log (1 + kappa * x)) kappa 0 := by
      simpa [Function.comp_def] using hlog0.comp (0 : ℝ) hlin
    have hphi : HasDerivAt (fun x : ℝ => phi_k kappa x) 1 0 := by
      have hdiv := hlog.div_const kappa
      simpa [phi_k, div_self hk0] using hdiv
    have hphi0 : phi_k kappa 0 = 0 := by
      unfold phi_k
      simp
    have hsq : HasDerivAt (fun x : ℝ => phi_k kappa x * phi_k kappa x) 0 0 := by
      have hmul : HasDerivAt (fun x : ℝ => phi_k kappa x * phi_k kappa x)
          (1 * phi_k kappa 0 + phi_k kappa 0 * 1) 0 := hphi.mul hphi
      rwa [hphi0, mul_zero, zero_mul, add_zero] at hmul
    have hinv : HasDerivAt (fun u : ℝ => phi_k_inv kappa u) 1 (phi_k kappa 0 * phi_k kappa 0) := by
      have hku : HasDerivAt (fun u : ℝ => kappa * u) kappa 0 := by
        simpa using (hasDerivAt_id (0 : ℝ)).const_mul kappa
      have hexp : HasDerivAt (fun u : ℝ => Real.exp (kappa * u)) kappa 0 := by
        simpa [Function.comp_def] using (Real.hasDerivAt_exp (kappa * 0)).comp (0 : ℝ) hku
      have hsub : HasDerivAt (fun u : ℝ => Real.exp (kappa * u) - 1) kappa 0 :=
        hexp.sub_const 1
      have hdiv := hsub.div_const kappa
      simpa [phi_k_inv, hphi0, div_self hk0] using hdiv
    have hcomp := hinv.comp (0 : ℝ) hsq
    simpa [otimes_k, Function.comp_def] using hcomp
  · intro x
    unfold sym_portal
    rw [neg_neg, add_comm]

#print axioms phi_k_bijection
#print axioms deformed_commutative_ring_laws
#print axioms two_leg_portal_zero_linear_coupling_and_parity
