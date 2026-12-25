module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public noncomputable def model_v_f_theta (xi0 o_th o_r : ℝ) : ℝ :=
  o_th * (3 * (1 - (1 + xi0) * o_th) + o_r)

@[expose] public noncomputable def model_v_f_r (o_th o_r : ℝ) : ℝ :=
  o_r * (o_r - 1 - 3 * o_th)

public theorem model_v_simplex_invariance_and_fixed_points (xi0 : ℝ) (hxi : 0 < xi0) :
    (∀ o_r : ℝ, model_v_f_theta xi0 0 o_r = 0) ∧
    (∀ o_th : ℝ, model_v_f_r o_th 0 = 0) ∧
    (∀ o_th : ℝ, 0 < o_th →
      model_v_f_theta xi0 o_th (1 - o_th) + model_v_f_r o_th (1 - o_th) = -3 * xi0 * o_th ^ 2 ∧
      -3 * xi0 * o_th ^ 2 < 0) ∧
    (∀ o_th o_r : ℝ, 0 ≤ o_th → 0 ≤ o_r → o_th + o_r ≤ 1 →
      ((model_v_f_theta xi0 o_th o_r = 0 ∧ model_v_f_r o_th o_r = 0) ↔
        (o_th = 0 ∧ o_r = 1) ∨ (o_th = 0 ∧ o_r = 0) ∨ (o_th = 1 / (1 + xi0) ∧ o_r = 0))) ∧
    (1 - 1 / (1 + xi0) = xi0 / (1 + xi0) ∧ 0 < xi0 / (1 + xi0)) := by
  have h1xi : 0 < 1 + xi0 := by linarith
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · intro o_r
    unfold model_v_f_theta
    ring
  · intro o_th
    unfold model_v_f_r
    ring
  · intro o_th hoth
    constructor
    · unfold model_v_f_theta model_v_f_r
      ring
    · have hpos : 0 < 3 * xi0 * o_th ^ 2 := by positivity
      linarith
  · intro o_th o_r hoth hor hsimp
    constructor
    · intro ⟨hft, hfr⟩
      unfold model_v_f_theta at hft
      unfold model_v_f_r at hfr
      rcases mul_eq_zero.mp hfr with hr0 | hr1
      · rcases mul_eq_zero.mp hft with ht0 | ht1
        · exact Or.inr (Or.inl ⟨ht0, hr0⟩)
        · rw [hr0] at ht1
          have hsol : o_th = 1 / (1 + xi0) := by
            have hlin : (1 + xi0) * o_th = 1 := by linarith
            field_simp [h1xi.ne']
            linarith
          exact Or.inr (Or.inr ⟨hsol, hr0⟩)
      · rcases mul_eq_zero.mp hft with ht0 | ht1
        · rw [ht0] at hr1
          exact Or.inl ⟨ht0, by linarith⟩
        · by_cases h0 : o_th = 0
          · rw [h0] at hr1 ht1
            linarith
          · have hpos : 0 < o_th := lt_of_le_of_ne hoth (Ne.symm h0)
            linarith
    · intro hcases
      rcases hcases with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩
      · unfold model_v_f_theta model_v_f_r; constructor <;> ring
      · unfold model_v_f_theta model_v_f_r; constructor <;> ring
      · unfold model_v_f_theta model_v_f_r
        constructor
        · field_simp [h1xi.ne']
          ring
        · ring
  · constructor
    · field_simp [h1xi.ne']
      ring
    · positivity

public theorem model_v_jacobian_eigenvalues_and_lyapunov (xi0 : ℝ) (hxi : 0 < xi0) :
    (∀ o_th o_r : ℝ,
      HasDerivAt (fun x : ℝ => model_v_f_theta xi0 x o_r) (3 - 6 * (1 + xi0) * o_th + o_r) o_th ∧
      HasDerivAt (fun y : ℝ => model_v_f_theta xi0 o_th y) o_th o_r ∧
      HasDerivAt (fun x : ℝ => model_v_f_r x o_r) (-3 * o_r) o_th ∧
      HasDerivAt (fun y : ℝ => model_v_f_r o_th y) (2 * o_r - 1 - 3 * o_th) o_r) ∧
    ((3 - 6 * (1 + xi0) * 0 + 1 = 4 ∧ 2 * (1 : ℝ) - 1 - 3 * 0 = 1) ∧
      (3 - 6 * (1 + xi0) * 0 + 0 = 3 ∧ 2 * (0 : ℝ) - 1 - 3 * 0 = -1) ∧
      (3 - 6 * (1 + xi0) * (1 / (1 + xi0)) + 0 = -3 ∧
        2 * (0 : ℝ) - 1 - 3 * (1 / (1 + xi0)) = -(4 + xi0) / (1 + xi0) ∧
        -(4 + xi0) / (1 + xi0) < 0)) ∧
    (∀ (o_th : ℝ → ℝ) (N : ℝ),
      0 < o_th N →
      o_th N ≠ 1 / (1 + xi0) →
      HasDerivAt o_th (model_v_f_theta xi0 (o_th N) 0) N →
      HasDerivAt (fun s : ℝ => (o_th s - 1 / (1 + xi0)) ^ 2)
        (-6 * (1 + xi0) * o_th N * (o_th N - 1 / (1 + xi0)) ^ 2) N ∧
      -6 * (1 + xi0) * o_th N * (o_th N - 1 / (1 + xi0)) ^ 2 < 0) := by
  have h1xi : 0 < 1 + xi0 := by linarith
  refine ⟨?_, ?_, ?_⟩
  · intro o_th o_r
    refine ⟨?_, ?_, ?_, ?_⟩
    · unfold model_v_f_theta
      have h1 : HasDerivAt (fun x : ℝ => 3 * (1 - (1 + xi0) * x) + o_r)
          (3 * (0 - (1 + xi0) * 1)) o_th :=
        (((hasDerivAt_const o_th (1 : ℝ)).sub ((hasDerivAt_id o_th).const_mul (1 + xi0))).const_mul 3).add_const o_r
      refine ((hasDerivAt_id o_th).mul h1).congr_deriv ?_
      simp only [id_eq]
      ring
    · unfold model_v_f_theta
      have h1 : HasDerivAt (fun y : ℝ => 3 * (1 - (1 + xi0) * o_th) + y) 1 o_r :=
        (hasDerivAt_id o_r).const_add _
      refine (h1.const_mul o_th).congr_deriv ?_
      ring
    · unfold model_v_f_r
      have h1 : HasDerivAt (fun x : ℝ => o_r - 1 - 3 * x) (0 - 3 * 1) o_th :=
        (hasDerivAt_const o_th (o_r - 1)).sub ((hasDerivAt_id o_th).const_mul 3)
      refine (h1.const_mul o_r).congr_deriv ?_
      ring
    · unfold model_v_f_r
      have h1 : HasDerivAt (fun y : ℝ => y - 1 - 3 * o_th) 1 o_r :=
        ((hasDerivAt_id o_r).sub_const 1).sub_const (3 * o_th)
      refine ((hasDerivAt_id o_r).mul h1).congr_deriv ?_
      simp only [id_eq]
      ring
  · refine ⟨⟨by ring, by norm_num⟩, ⟨by ring, by norm_num⟩, ⟨?_, ?_, ?_⟩⟩
    · field_simp [h1xi.ne']
      ring
    · field_simp [h1xi.ne']
      ring
    · have hnum : 0 < 4 + xi0 := by linarith
      have hdiv : 0 < (4 + xi0) / (1 + xi0) := div_pos hnum h1xi
      linarith [neg_div (1 + xi0) (4 + xi0)]
  · intro o_th N hpos hne hderiv
    have hV : HasDerivAt (fun s : ℝ => (o_th s - 1 / (1 + xi0)) ^ 2)
        (2 * (o_th N - 1 / (1 + xi0)) ^ (2 - 1) * model_v_f_theta xi0 (o_th N) 0) N :=
      (hderiv.sub_const (1 / (1 + xi0))).pow 2
    have hV' : HasDerivAt (fun s : ℝ => (o_th s - 1 / (1 + xi0)) ^ 2)
        (-6 * (1 + xi0) * o_th N * (o_th N - 1 / (1 + xi0)) ^ 2) N := by
      refine hV.congr_deriv ?_
      unfold model_v_f_theta
      norm_num
      field_simp [h1xi.ne']
      ring
    refine ⟨hV', ?_⟩
    have hdiff_ne : o_th N - 1 / (1 + xi0) ≠ 0 := sub_ne_zero.mpr hne
    have hsq_pos : 0 < (o_th N - 1 / (1 + xi0)) ^ 2 := sq_pos_of_ne_zero hdiff_ne
    have hprod_pos : 0 < 6 * (1 + xi0) * o_th N * (o_th N - 1 / (1 + xi0)) ^ 2 := by positivity
    linarith

public theorem observer_apparent_eos_derivative_and_cmb_crossing
    (S_bg : ℝ → ℝ) (z E2_z omega_theta_z f_m_z omega_m_ref : ℝ)
    (hE2 : 0 < E2_z) (hoth : 0 < omega_theta_z) (hz : 0 < 1 + z)
    (hS_val : S_bg z = f_m_z * (1 + z) ^ 3 + E2_z * omega_theta_z)
    (hS_deriv : HasDerivAt S_bg (3 * f_m_z * (1 + z) ^ 2) z)
    (hrho_ne : S_bg z - omega_m_ref * (1 + z) ^ 3 ≠ 0) :
    let delta_m := (omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z
    let rho_obs := fun x : ℝ => S_bg x - omega_m_ref * (1 + x) ^ 3
    HasDerivAt rho_obs (3 * (f_m_z - omega_m_ref) * (1 + z) ^ 2) z ∧
    (-1 + ((1 + z) / (3 * rho_obs z)) * (3 * (f_m_z - omega_m_ref) * (1 + z) ^ 2) =
      -1 / (1 - delta_m / omega_theta_z)) ∧
    (f_m_z < omega_m_ref → delta_m < omega_theta_z → -1 / (1 - delta_m / omega_theta_z) < -1) ∧
    (f_m_z = omega_m_ref → -1 / (1 - delta_m / omega_theta_z) = -1) ∧
    (omega_m_ref < f_m_z → -1 < -1 / (1 - delta_m / omega_theta_z)) := by
  dsimp only
  have hpow : HasDerivAt (fun x : ℝ => (1 + x) ^ 3) (3 * (1 + z) ^ (3 - 1) * 1) z :=
    ((hasDerivAt_id z).const_add 1).pow 3
  have hrho_deriv :
      HasDerivAt (fun x : ℝ => S_bg x - omega_m_ref * (1 + x) ^ 3)
        (3 * (f_m_z - omega_m_ref) * (1 + z) ^ 2) z := by
    refine (hS_deriv.sub (hpow.const_mul omega_m_ref)).congr_deriv ?_
    ring
  have hden_eq :
      1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z =
        (S_bg z - omega_m_ref * (1 + z) ^ 3) / (E2_z * omega_theta_z) := by
    rw [hS_val]
    field_simp [hE2.ne', hoth.ne']
    ring
  have hden_ne : 1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z ≠ 0 := by
    rw [hden_eq]
    exact div_ne_zero hrho_ne (mul_ne_zero hE2.ne' hoth.ne')
  refine ⟨hrho_deriv, ?_, ?_, ?_, ?_⟩
  · have h1 :
        -1 + ((1 + z) / (3 * (S_bg z - omega_m_ref * (1 + z) ^ 3))) *
          (3 * (f_m_z - omega_m_ref) * (1 + z) ^ 2) =
        -(E2_z * omega_theta_z) / (S_bg z - omega_m_ref * (1 + z) ^ 3) := by
      rw [eq_div_iff hrho_ne]
      have h3rho : 3 * (S_bg z - omega_m_ref * (1 + z) ^ 3) ≠ 0 :=
        mul_ne_zero (by norm_num) hrho_ne
      have hmul :
          ((1 + z) / (3 * (S_bg z - omega_m_ref * (1 + z) ^ 3))) *
            (3 * (f_m_z - omega_m_ref) * (1 + z) ^ 2) * (S_bg z - omega_m_ref * (1 + z) ^ 3) =
          (f_m_z - omega_m_ref) * (1 + z) ^ 3 := by
        rw [div_mul_eq_mul_div, div_mul_eq_mul_div, div_eq_iff h3rho]
        ring
      rw [add_mul, hmul, hS_val]
      ring
    rw [h1, hden_eq, div_div_eq_mul_div]
    ring
  · intro hlt hdm_lt
    have hdm_pos : 0 < (omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z := by
      have h1 : 0 < omega_m_ref - f_m_z := sub_pos.mpr hlt
      positivity
    have hfrac_pos : 0 < ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z :=
      div_pos hdm_pos hoth
    have hfrac_lt1 : ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z < 1 :=
      (div_lt_one hoth).mpr hdm_lt
    have hden_pos : 0 < 1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z := by linarith
    have hdiv_gt1 : 1 < 1 / (1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z) := by
      rw [lt_div_iff₀ hden_pos]
      linarith
    have hneg : -1 / (1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z) =
        -(1 / (1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z)) := by
      ring
    linarith
  · intro heq
    rw [heq]
    norm_num
  · intro hgt
    have hdm_neg : (omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z < 0 := by
      have h1 : 0 < f_m_z - omega_m_ref := sub_pos.mpr hgt
      have h2 : 0 < (f_m_z - omega_m_ref) * (1 + z) ^ 3 / E2_z := by positivity
      have h3 : (omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z =
          -((f_m_z - omega_m_ref) * (1 + z) ^ 3 / E2_z) := by ring
      linarith
    have hfrac_neg : ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z < 0 :=
      div_neg_of_neg_of_pos hdm_neg hoth
    have hden_gt1 : 1 < 1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z := by linarith
    have hden_pos : 0 < 1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z := by linarith
    have hdiv_lt1 : 1 / (1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z) < 1 := by
      rw [div_lt_one hden_pos]
      exact hden_gt1
    have hneg : -1 / (1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z) =
        -(1 / (1 - ((omega_m_ref - f_m_z) * (1 + z) ^ 3 / E2_z) / omega_theta_z)) := by
      ring
    linarith

public theorem continuity_consistent_rsd_velocity_identity
    (f_m d_dm d_b : ℝ → ℝ) (omega_b q_rate dp_dm dp_b N : ℝ)
    (hfm_ne : f_m N ≠ 0)
    (hfm : HasDerivAt f_m ((f_m N - omega_b) * q_rate) N)
    (hddm : HasDerivAt d_dm dp_dm N)
    (hdb : HasDerivAt d_b dp_b N) :
    HasDerivAt (fun s : ℝ => (f_m s - omega_b) * d_dm s + omega_b * d_b s)
      ((f_m N - omega_b) * (dp_dm + q_rate * d_dm N) + omega_b * dp_b) N ∧
    (∀ d_m_N : ℝ,
      d_m_N = ((f_m N - omega_b) * d_dm N + omega_b * d_b N) / f_m N →
      d_m_N ≠ 0 →
      (((f_m N - omega_b) * (dp_dm + q_rate * d_dm N) + omega_b * dp_b) / f_m N) / d_m_N =
        ((f_m N - omega_b) * (dp_dm + q_rate * d_dm N) + omega_b * dp_b) /
          ((f_m N - omega_b) * d_dm N + omega_b * d_b N)) := by
  constructor
  · have h1 : HasDerivAt (fun s : ℝ => (f_m s - omega_b) * d_dm s)
        (((f_m N - omega_b) * q_rate) * d_dm N + (f_m N - omega_b) * dp_dm) N :=
      (hfm.sub_const omega_b).mul hddm
    have h2 : HasDerivAt (fun s : ℝ => omega_b * d_b s) (omega_b * dp_b) N :=
      hdb.const_mul omega_b
    refine (h1.add h2).congr_deriv ?_
    ring
  · intro d_m_N hdm hdm_ne
    rw [hdm]
    have hnum_ne : (f_m N - omega_b) * d_dm N + omega_b * d_b N ≠ 0 := by
      intro h0
      rw [h0, zero_div] at hdm
      exact hdm_ne hdm
    field_simp [hfm_ne, hnum_ne]

#print axioms model_v_simplex_invariance_and_fixed_points
#print axioms model_v_jacobian_eigenvalues_and_lyapunov
#print axioms observer_apparent_eos_derivative_and_cmb_crossing
#print axioms continuity_consistent_rsd_velocity_identity
