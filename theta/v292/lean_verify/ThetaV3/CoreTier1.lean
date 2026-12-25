module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.SpecialFunctions.Log.Basic
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public theorem doran_donut_buffer_inequalities
    (G c a r_minus r_plus m_val m_d1 m_d2 M_tot : ℝ)
    (hG : 0 < G) (hc : 0 < c) (ha : 0 < a)
    (har : a < r_minus) (hrr : r_minus < r_plus)
    (h1 : r_minus ^ 2 - (2 * G / c ^ 2) * m_val * r_minus + a ^ 2 = 0)
    (h2 : 2 * r_minus - (2 * G / c ^ 2) * (m_d1 * r_minus + m_val) = 0)
    (h3 : 2 - (2 * G / c ^ 2) * (m_d2 * r_minus + 2 * m_d1) = 0)
    (h4 : r_plus ^ 2 - (2 * G / c ^ 2) * M_tot * r_plus + a ^ 2 = 0) :
    (m_d1 = (c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2) ∧ 0 < m_d1) ∧
    (m_d2 = (c ^ 2 / G) * (a ^ 2 / r_minus ^ 3) ∧ 0 < m_d2) ∧
    (M_tot - m_val =
      (c ^ 2 / (2 * G * r_plus * r_minus)) * (r_plus - r_minus) * (r_plus * r_minus - a ^ 2)) ∧
    (0 < M_tot - m_val) := by
  have hr_minus : 0 < r_minus := lt_trans ha har
  have hr_plus : 0 < r_plus := lt_trans hr_minus hrr
  have h1' : c ^ 2 * (r_minus ^ 2 + a ^ 2) = 2 * G * m_val * r_minus := by
    have h := h1
    field_simp at h
    linarith
  have h2' : 2 * c ^ 2 * r_minus = 2 * G * (m_d1 * r_minus + m_val) := by
    have h := h2
    field_simp at h
    linarith
  have h3' : 2 * c ^ 2 = 2 * G * (m_d2 * r_minus + 2 * m_d1) := by
    have h := h3
    field_simp at h
    linarith
  have h4' : c ^ 2 * (r_plus ^ 2 + a ^ 2) = 2 * G * M_tot * r_plus := by
    have h := h4
    field_simp at h
    linarith
  have h_md1_poly : 2 * G * r_minus ^ 2 * m_d1 = c ^ 2 * (r_minus ^ 2 - a ^ 2) := by
    linear_combination -r_minus * h2' + h1'
  have h_md1_eq : m_d1 = (c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2) := by
    field_simp
    linear_combination h_md1_poly
  have h_md1_pos : 0 < m_d1 := by
    have h_sq : 0 < r_minus ^ 2 - a ^ 2 := by nlinarith
    have h_rhs : 0 < c ^ 2 * (r_minus ^ 2 - a ^ 2) := mul_pos (sq_pos_of_pos hc) h_sq
    have h_coef : 0 < 2 * G * r_minus ^ 2 := by positivity
    nlinarith
  have h_md2_poly : G * r_minus ^ 3 * m_d2 = c ^ 2 * a ^ 2 := by
    linear_combination -(r_minus ^ 2 / 2) * h3' - h_md1_poly
  have h_md2_eq : m_d2 = (c ^ 2 / G) * (a ^ 2 / r_minus ^ 3) := by
    field_simp
    linear_combination h_md2_poly
  have h_md2_pos : 0 < m_d2 := by
    rw [h_md2_eq]
    positivity
  have h_diff_poly :
      (2 * G * r_plus * r_minus) * (M_tot - m_val) =
        c ^ 2 * (r_plus - r_minus) * (r_plus * r_minus - a ^ 2) := by
    linear_combination -r_minus * h4' + r_plus * h1'
  have h_diff_eq :
      M_tot - m_val =
        (c ^ 2 / (2 * G * r_plus * r_minus)) * (r_plus - r_minus) * (r_plus * r_minus - a ^ 2) := by
    field_simp
    linear_combination h_diff_poly
  have h_diff_pos : 0 < M_tot - m_val := by
    have h_sub : 0 < r_plus - r_minus := sub_pos.mpr hrr
    have h_prod : 0 < r_plus * r_minus - a ^ 2 := by nlinarith
    rw [h_diff_eq]
    positivity
  exact ⟨⟨h_md1_eq, h_md1_pos⟩, ⟨h_md2_eq, h_md2_pos⟩, h_diff_eq, h_diff_pos⟩

public theorem clock_duality_and_curvature_cancellation :
    (∀ (c v w_plus w_minus : ℝ),
      0 < c → |v| ≤ c →
      w_plus = (1 - v / c) / 2 →
      w_minus = (1 + v / c) / 2 →
      w_plus + w_minus = 1 ∧
        2 * Real.sqrt (w_plus * w_minus) = Real.sqrt (1 - (v / c) ^ 2)) ∧
    (∀ (c r v v_prime : ℝ),
      c ≠ 0 → r ≠ 0 →
      (1 / c ^ 2) * ((v_prime + 2 * v / r) ^ 2 - (v_prime ^ 2 + 2 * (v / r) ^ 2)) =
        (2 / (c ^ 2 * r ^ 2)) * (2 * r * v * v_prime + v ^ 2)) := by
  constructor
  · intro c v w_plus w_minus hc hv hw_plus hw_minus
    subst hw_plus hw_minus
    constructor
    · ring
    · have ⟨hv_lo, hv_hi⟩ := abs_le.mp hv
      have hw_plus_nonneg : 0 ≤ (1 - v / c) / 2 := by
        have h1 : v / c ≤ 1 := (div_le_one hc).mpr hv_hi
        linarith
      have hw_minus_nonneg : 0 ≤ (1 + v / c) / 2 := by
        have h1 : -1 ≤ v / c := (le_div_iff₀ hc).mpr (by linarith)
        linarith
      have hprod_nonneg : 0 ≤ ((1 - v / c) / 2) * ((1 + v / c) / 2) :=
        mul_nonneg hw_plus_nonneg hw_minus_nonneg
      have halg : 1 - (v / c) ^ 2 = (2 : ℝ) ^ 2 * (((1 - v / c) / 2) * ((1 + v / c) / 2)) := by
        ring
      rw [halg, Real.sqrt_mul' ((2 : ℝ) ^ 2) hprod_nonneg, Real.sqrt_sq (by linarith : (0 : ℝ) ≤ 2)]
  · intro c r v v_prime hc hr
    have hc2 : c ^ 2 ≠ 0 := pow_ne_zero 2 hc
    have hr2 : r ^ 2 ≠ 0 := pow_ne_zero 2 hr
    field_simp [hc2, hr2]
    ring

public theorem boltzmann_echo_invariant
    (c kappa_plus S_BH dt_echo f_thermal : ℝ)
    (hc : 0 < c) (hkappa : 0 < kappa_plus) (hS : 1 < S_BH)
    (hdt : dt_echo = Real.log S_BH / (c * kappa_plus))
    (hf : f_thermal = (c * kappa_plus) / (4 * Real.pi ^ 2)) :
    dt_echo * f_thermal = Real.log S_BH / (4 * Real.pi ^ 2) := by
  have _ : 0 < Real.log S_BH := Real.log_pos hS
  have hck : c * kappa_plus ≠ 0 := mul_ne_zero (ne_of_gt hc) (ne_of_gt hkappa)
  rw [hdt, hf]
  exact div_mul_div_cancel₀ hck

#print axioms doran_donut_buffer_inequalities
#print axioms clock_duality_and_curvature_cancellation
#print axioms boltzmann_echo_invariant
