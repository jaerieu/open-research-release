module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.Pow.Real
public import Mathlib.Data.Nat.Prime.Basic
public import ThetaV3.CoreTier2Calculus
public import ThetaV3.DeformedSemiring
public import ThetaV3.PrimeGaugeKoide
import all ThetaV3.CoreTier2Calculus
import all ThetaV3.DeformedSemiring
import all ThetaV3.PrimeGaugeKoide
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

public noncomputable def doran_mass_deriv (G c a r_minus r_plus lam r : ℝ) : ℝ :=
  (c ^ 2 / (2 * G)) * (1 - (a / r) ^ 2) +
    lam * (3 * (r - r_minus) ^ 2 * (r_plus - r) - (r - r_minus) ^ 3)

public theorem doran_overextremal_and_overpumped_failure :
    (∀ (G c a r_minus m_val m_d1 : ℝ),
      0 < G → 0 < c → 0 < a → 0 < r_minus →
      r_minus ^ 2 - (2 * G / c ^ 2) * m_val * r_minus + a ^ 2 = 0 →
      2 * r_minus - (2 * G / c ^ 2) * (m_d1 * r_minus + m_val) = 0 →
      (0 < m_d1 ↔ a < r_minus) ∧ (r_minus < a → m_d1 < 0) ∧ (r_minus = a → m_d1 = 0)) ∧
    (∀ (G c a r_minus r_plus lam : ℝ),
      0 < G → 0 < c → 0 < a → a < r_minus → r_minus < r_plus →
      (∀ r > 0, HasDerivAt (doran_mass_profile G c a r_minus r_plus lam)
        (doran_mass_deriv G c a r_minus r_plus lam r) r) ∧
      (0 < lam → lam < (c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2) / (r_plus - r_minus) ^ 3 →
        ∀ r, r_minus ≤ r → r ≤ r_plus → 0 < doran_mass_deriv G c a r_minus r_plus lam r) ∧
      ((c ^ 2 / (2 * G)) * (1 - (a / r_plus) ^ 2) / (r_plus - r_minus) ^ 3 < lam →
        doran_mass_deriv G c a r_minus r_plus lam r_plus < 0)) := by
  constructor
  · intro G c a r_minus m_val m_d1 hG hc ha hr h1 h2
    have h1' : c ^ 2 * (r_minus ^ 2 + a ^ 2) = 2 * G * m_val * r_minus := by
      have h := h1
      field_simp at h
      linarith
    have h2' : 2 * c ^ 2 * r_minus = 2 * G * (m_d1 * r_minus + m_val) := by
      have h := h2
      field_simp at h
      linarith
    have hpoly : 2 * G * r_minus ^ 2 * m_d1 = c ^ 2 * (r_minus ^ 2 - a ^ 2) := by
      linear_combination -r_minus * h2' + h1'
    have hcoef : 0 < 2 * G * r_minus ^ 2 := by positivity
    have hc2 : 0 < c ^ 2 := sq_pos_of_pos hc
    refine ⟨?_, ?_, ?_⟩
    · constructor
      · intro hmd1
        have hpos : 0 < c ^ 2 * (r_minus ^ 2 - a ^ 2) := by nlinarith
        have hsq : 0 < r_minus ^ 2 - a ^ 2 := by nlinarith
        nlinarith
      · intro har
        have hsq : 0 < r_minus ^ 2 - a ^ 2 := by nlinarith
        have hpos : 0 < c ^ 2 * (r_minus ^ 2 - a ^ 2) := mul_pos hc2 hsq
        nlinarith
    · intro hra
      have hsq : r_minus ^ 2 - a ^ 2 < 0 := by nlinarith
      have hneg : c ^ 2 * (r_minus ^ 2 - a ^ 2) < 0 := by nlinarith
      nlinarith
    · intro heq
      rw [heq] at hpoly
      have hzero : 2 * G * a ^ 2 * m_d1 = 0 := by linarith
      have hcoef_a : 2 * G * a ^ 2 ≠ 0 := by positivity
      exact (mul_eq_zero.mp hzero).resolve_left hcoef_a
  · intro G c a r_minus r_plus lam hG hc ha har hrr
    have hr_minus : 0 < r_minus := lt_trans ha har
    have hr_plus : 0 < r_plus := lt_trans hr_minus hrr
    have hL_pos : 0 < r_plus - r_minus := sub_pos.mpr hrr
    refine ⟨?_, ?_, ?_⟩
    · intro r hr
      have h1 : HasDerivAt (fun x : ℝ => x + a ^ 2 / x)
          (1 + (0 * r - a ^ 2 * 1) / r ^ 2) r :=
        (hasDerivAt_id r).add ((hasDerivAt_const r (a ^ 2)).div (hasDerivAt_id r) hr.ne')
      have h2 := h1.const_mul (c ^ 2 / (2 * G))
      have h3 : HasDerivAt (fun x : ℝ => lam * (x - r_minus) ^ 3)
          (lam * (3 * (r - r_minus) ^ (3 - 1) * 1)) r :=
        (((hasDerivAt_id r).sub_const r_minus).pow 3).const_mul lam
      have h4 : HasDerivAt (fun x : ℝ => r_plus - x) (0 - 1) r :=
        (hasDerivAt_const r r_plus).sub (hasDerivAt_id r)
      have h5 := h2.add (h3.mul h4)
      refine h5.congr_deriv ?_
      unfold doran_mass_deriv
      field_simp
      ring
    · intro hlam hlam_hi r hr1 hr2
      have hr : 0 < r := lt_of_lt_of_le hr_minus hr1
      have h_ratio_le : (a / r) ^ 2 ≤ (a / r_minus) ^ 2 := by
        have h1 : a / r ≤ a / r_minus := div_le_div_of_nonneg_left (le_of_lt ha) hr_minus hr1
        have h0 : 0 ≤ a / r := by positivity
        nlinarith
      have hbase_le :
          (c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2) ≤ (c ^ 2 / (2 * G)) * (1 - (a / r) ^ 2) := by
        have hcG : 0 < c ^ 2 / (2 * G) := by positivity
        nlinarith
      have hpoly_bound :
          -(r_plus - r_minus) ^ 3 ≤
            3 * (r - r_minus) ^ 2 * (r_plus - r) - (r - r_minus) ^ 3 := by
        have hfac :
            3 * (r - r_minus) ^ 2 * (r_plus - r) - (r - r_minus) ^ 3 + (r_plus - r_minus) ^ 3 =
              (r_plus - r) *
                ((r_plus - r_minus) ^ 2 + (r_plus - r_minus) * (r - r_minus) +
                  4 * (r - r_minus) ^ 2) := by
          ring
        have hu : 0 ≤ r - r_minus := sub_nonneg.mpr hr1
        have hv : 0 ≤ r_plus - r := sub_nonneg.mpr hr2
        have hnonneg :
            0 ≤ (r_plus - r) *
              ((r_plus - r_minus) ^ 2 + (r_plus - r_minus) * (r - r_minus) +
                4 * (r - r_minus) ^ 2) := by
          positivity
        linarith
      have hlam_mul :
          lam * (r_plus - r_minus) ^ 3 < (c ^ 2 / (2 * G)) * (1 - (a / r_minus) ^ 2) :=
        (lt_div_iff₀ (pow_pos hL_pos 3)).mp hlam_hi
      have hpert_ge :
          -(lam * (r_plus - r_minus) ^ 3) ≤
            lam * (3 * (r - r_minus) ^ 2 * (r_plus - r) - (r - r_minus) ^ 3) := by
        nlinarith
      unfold doran_mass_deriv
      linarith
    · intro hlam_gt
      have hlam_mul :
          (c ^ 2 / (2 * G)) * (1 - (a / r_plus) ^ 2) < lam * (r_plus - r_minus) ^ 3 :=
        (div_lt_iff₀ (pow_pos hL_pos 3)).mp hlam_gt
      unfold doran_mass_deriv
      have hzero : r_plus - r_plus = 0 := sub_self r_plus
      rw [hzero]
      linarith

public theorem clock_duality_superluminal_failure
    (c v w_plus w_minus : ℝ) (hc : 0 < c)
    (hwp : w_plus = (1 - v / c) / 2) (hwm : w_minus = (1 + v / c) / 2) :
    ((0 ≤ w_plus ∧ 0 ≤ w_minus) ↔ |v| ≤ c) ∧
    (c < |v| → w_plus * w_minus < 0 ∧ ¬ (0 ≤ w_plus ∧ 0 ≤ w_minus)) := by
  subst hwp hwm
  have hiff : (0 ≤ (1 - v / c) / 2 ∧ 0 ≤ (1 + v / c) / 2) ↔ |v| ≤ c := by
    rw [abs_le]
    constructor
    · intro ⟨h1, h2⟩
      have hv_hi : v / c ≤ 1 := by linarith
      have hv_lo : -1 ≤ v / c := by linarith
      exact ⟨by linarith [(le_div_iff₀ hc).mp hv_lo], (div_le_one hc).mp hv_hi⟩
    · intro ⟨hlo, hhi⟩
      have hv_hi : v / c ≤ 1 := (div_le_one hc).mpr hhi
      have hv_lo : -1 ≤ v / c := (le_div_iff₀ hc).mpr (by linarith)
      exact ⟨by linarith, by linarith⟩
  refine ⟨hiff, ?_⟩
  intro hsup
  have hnot : ¬ (0 ≤ (1 - v / c) / 2 ∧ 0 ≤ (1 + v / c) / 2) := by
    intro h
    linarith [hiff.mp h]
  have hprod : ((1 - v / c) / 2) * ((1 + v / c) / 2) = (c ^ 2 - v ^ 2) / (4 * c ^ 2) := by
    field_simp
    ring
  have hsq : c ^ 2 < v ^ 2 := by
    have h1 : |c| < |v| := by rwa [abs_of_pos hc]
    nlinarith [sq_abs v, sq_abs c, abs_nonneg v, abs_nonneg c]
  have hden : 0 < 4 * c ^ 2 := by positivity
  refine ⟨?_, hnot⟩
  rw [hprod]
  exact div_neg_of_neg_of_pos (by linarith) hden

public theorem maxwell_non4d_conformal_failure
    (A D : ℝ) (hA : 0 < A) (hA1 : A ≠ 1) (hD : D ≠ 4) :
    Real.rpow A D * Real.rpow A (-2 : ℝ) * Real.rpow A (-2 : ℝ) ≠ 1 := by
  intro heq
  exact hD ((maxwell_4d_conformal_uniqueness A D hA hA1).mp heq)

public theorem raw_portal_z2_parity_failure
    (kappa x : ℝ) (hk : 0 < kappa) (hdom : |kappa * x| < 1) :
    (otimes_k kappa x x = otimes_k kappa (-x) (-x) ↔ x = 0) ∧
    (x ≠ 0 → otimes_k kappa x x ≠ otimes_k kappa (-x) (-x)) := by
  have ⟨hlo, hhi⟩ := abs_lt.mp hdom
  have hp : 0 < 1 + kappa * x := by linarith
  have hm : 0 < 1 + kappa * (-x) := by linarith
  have hk0 : kappa ≠ 0 := ne_of_gt hk
  have hiff : otimes_k kappa x x = otimes_k kappa (-x) (-x) ↔ x = 0 := by
    constructor
    · intro heq
      have hphi := congrArg (phi_k kappa) heq
      unfold otimes_k at hphi
      have hleft := (phi_k_bijection kappa hk).1
      rw [(hleft _).2, (hleft _).2] at hphi
      unfold phi_k at hphi
      have hlog_sq : Real.log (1 + kappa * x) ^ 2 = Real.log (1 + kappa * (-x)) ^ 2 := by
        have h : (Real.log (1 + kappa * x) / kappa) * (Real.log (1 + kappa * x) / kappa) =
            (Real.log (1 + kappa * (-x)) / kappa) * (Real.log (1 + kappa * (-x)) / kappa) := hphi
        field_simp [hk0] at h
        simpa [mul_neg] using h
      rcases sq_eq_sq_iff_eq_or_eq_neg.mp hlog_sq with hpos | hneg
      · have hexp := congrArg Real.exp hpos
        rw [Real.exp_log hp, Real.exp_log hm] at hexp
        have hkx : kappa * x = 0 := by linarith
        exact (mul_eq_zero.mp hkx).resolve_left hk0
      · have hsum : Real.log ((1 + kappa * x) * (1 + kappa * (-x))) = 0 := by
          rw [Real.log_mul hp.ne' hm.ne']
          linarith
        have hexp := congrArg Real.exp hsum
        rw [Real.exp_log (mul_pos hp hm), Real.exp_zero] at hexp
        have hsq : (kappa * x) ^ 2 = 0 := by nlinarith
        have hkx : kappa * x = 0 := sq_eq_zero_iff.mp hsq
        exact (mul_eq_zero.mp hkx).resolve_left hk0
    · intro hx
      rw [hx, neg_zero]
  exact ⟨hiff, fun hx heq => hx (hiff.mp heq)⟩

public theorem evanescent_primes_fail_waveguide :
    ∀ p : ℕ, Nat.Prime p → ((7 ≤ p ↔ ¬ (p ^ 2 - 1 ≤ 24)) ∧ (7 ≤ p → 48 ≤ p ^ 2 - 1)) := by
  intro p hp
  have h235 := prime_waveguide_selects_2_3_5 p hp
  refine ⟨?_, ?_⟩
  · constructor
    · intro h7 hle
      rcases h235.mp hle with rfl | rfl | rfl <;> omega
    · intro hnot
      by_contra hlt
      have hp6 : p ≤ 6 := by omega
      have hp2 : 2 ≤ p := hp.two_le
      have hcases : p = 2 ∨ p = 3 ∨ p = 4 ∨ p = 5 ∨ p = 6 := by omega
      rcases hcases with rfl | rfl | rfl | rfl | rfl
      · exact hnot (h235.mpr (Or.inl rfl))
      · exact hnot (h235.mpr (Or.inr (Or.inl rfl)))
      · exact (by decide : ¬ Nat.Prime 4) hp
      · exact hnot (h235.mpr (Or.inr (Or.inr rfl)))
      · exact (by decide : ¬ Nat.Prime 6) hp
  · intro h7
    have hsq : 49 ≤ p ^ 2 := by nlinarith
    omega

public theorem koide_negative_root_branch_failure :
    (∀ (s0 s1 s2 : ℝ),
      0 < s0 + s1 + s2 →
      (s0 ^ 2 + s1 ^ 2 + s2 ^ 2) / (s0 + s1 + s2) ^ 2 = 2 / 3 →
      (((|s0| ^ 2 + |s1| ^ 2 + |s2| ^ 2) / (|s0| + |s1| + |s2|) ^ 2 = 2 / 3) ↔
        (0 ≤ s0 ∧ 0 ≤ s1 ∧ 0 ≤ s2)) ∧
      ((s0 < 0 ∨ s1 < 0 ∨ s2 < 0) →
        (|s0| ^ 2 + |s1| ^ 2 + |s2| ^ 2) / (|s0| + |s1| + |s2|) ^ 2 < 2 / 3)) ∧
    (∀ (u0 : ℝ), 0 < u0 →
      koide_root u0 (-u0) 0 0 < 0 ∧
      (|koide_root u0 (-u0) 0 0| ^ 2 + |koide_root u0 (-u0) 0 1| ^ 2 +
          |koide_root u0 (-u0) 0 2| ^ 2) /
        (|koide_root u0 (-u0) 0 0| + |koide_root u0 (-u0) 0 1| +
          |koide_root u0 (-u0) 0 2|) ^ 2 < 2 / 3) := by
  have hgen :
      ∀ (s0 s1 s2 : ℝ),
        0 < s0 + s1 + s2 →
        (s0 ^ 2 + s1 ^ 2 + s2 ^ 2) / (s0 + s1 + s2) ^ 2 = 2 / 3 →
        (((|s0| ^ 2 + |s1| ^ 2 + |s2| ^ 2) / (|s0| + |s1| + |s2|) ^ 2 = 2 / 3) ↔
          (0 ≤ s0 ∧ 0 ≤ s1 ∧ 0 ≤ s2)) ∧
        ((s0 < 0 ∨ s1 < 0 ∨ s2 < 0) →
          (|s0| ^ 2 + |s1| ^ 2 + |s2| ^ 2) / (|s0| + |s1| + |s2|) ^ 2 < 2 / 3) := by
    intro s0 s1 s2 hsum hQ
    have hnum_eq : |s0| ^ 2 + |s1| ^ 2 + |s2| ^ 2 = s0 ^ 2 + s1 ^ 2 + s2 ^ 2 := by
      simp [sq_abs]
    have hnum_pos : 0 < s0 ^ 2 + s1 ^ 2 + s2 ^ 2 := by
      have hden : 0 < (s0 + s1 + s2) ^ 2 := sq_pos_of_pos hsum
      have hmul : s0 ^ 2 + s1 ^ 2 + s2 ^ 2 = (2 / 3 : ℝ) * (s0 + s1 + s2) ^ 2 := by
        field_simp [hden.ne'] at hQ
        linarith
      nlinarith
    have hstrict :
        (s0 < 0 ∨ s1 < 0 ∨ s2 < 0) →
          (|s0| ^ 2 + |s1| ^ 2 + |s2| ^ 2) / (|s0| + |s1| + |s2|) ^ 2 < 2 / 3 := by
      intro hneg
      have h0 : s0 ≤ |s0| := le_abs_self s0
      have h1 : s1 ≤ |s1| := le_abs_self s1
      have h2 : s2 ≤ |s2| := le_abs_self s2
      have hlt_sum : s0 + s1 + s2 < |s0| + |s1| + |s2| := by
        rcases hneg with hs | hs | hs
        · have : s0 < |s0| := by rw [abs_of_neg hs]; linarith
          linarith
        · have : s1 < |s1| := by rw [abs_of_neg hs]; linarith
          linarith
        · have : s2 < |s2| := by rw [abs_of_neg hs]; linarith
          linarith
      have hsq_lt : (s0 + s1 + s2) ^ 2 < (|s0| + |s1| + |s2|) ^ 2 := by nlinarith
      rw [hnum_eq, ← hQ]
      exact div_lt_div_of_pos_left hnum_pos (sq_pos_of_pos hsum) hsq_lt
    refine ⟨?_, hstrict⟩
    constructor
    · intro hphys
      by_contra hnot
      have hneg : s0 < 0 ∨ s1 < 0 ∨ s2 < 0 := by
        by_contra hall
        push Not at hall
        exact hnot hall
      linarith [hstrict hneg]
    · intro ⟨h0, h1, h2⟩
      rw [abs_of_nonneg h0, abs_of_nonneg h1, abs_of_nonneg h2]
      exact hQ
  refine ⟨hgen, ?_⟩
  intro u0 hu0
  have hr0 : koide_root u0 (-u0) 0 0 = u0 * (1 - Real.sqrt 2) := by
    unfold koide_root
    simp
    ring
  have hsqrt2_gt : (1 : ℝ) < Real.sqrt 2 := by
    have h1 : (1 : ℝ) = Real.sqrt 1 := by simp
    rw [h1]
    exact Real.sqrt_lt_sqrt (by norm_num) (by norm_num)
  have hr0_neg : koide_root u0 (-u0) 0 0 < 0 := by
    rw [hr0]
    nlinarith
  have hk := koide_two_thirds_iff_equipartition u0 (-u0) 0
  have hsum_pos : 0 < koide_root u0 (-u0) 0 0 + koide_root u0 (-u0) 0 1 + koide_root u0 (-u0) 0 2 := by
    rw [hk.1]
    linarith
  have hQ_eq :
      (koide_root u0 (-u0) 0 0 ^ 2 + koide_root u0 (-u0) 0 1 ^ 2 + koide_root u0 (-u0) 0 2 ^ 2) /
        (koide_root u0 (-u0) 0 0 + koide_root u0 (-u0) 0 1 + koide_root u0 (-u0) 0 2) ^ 2 = 2 / 3 :=
    (hk.2.2 (ne_of_gt hu0)).mpr (by ring)
  exact ⟨hr0_neg, (hgen _ _ _ hsum_pos hQ_eq).2 (Or.inl hr0_neg)⟩

public theorem model_v_pole_and_supercritical_unscreening :
    (∀ (Lambda_z delta_rho : ℝ),
      0 < Lambda_z → Lambda_z < delta_rho → 0 < -Lambda_z / (Lambda_z - delta_rho)) ∧
    (∀ (k1_sq mu_sq lam_self : ℝ),
      k1_sq < mu_sq → 0 < lam_self →
      let chi_plus := Real.sqrt ((mu_sq - k1_sq) / lam_self)
      0 < chi_plus ∧
      chi_plus * ((k1_sq - mu_sq) + lam_self * chi_plus ^ 2) = 0 ∧
      (1 / 2 : ℝ) * (k1_sq - mu_sq) * chi_plus ^ 2 + (1 / 4 : ℝ) * lam_self * chi_plus ^ 4 < 0) ∧
    (∀ (M_Pl X : ℝ), 0 < M_Pl →
      (M_Pl ^ 2 / 2) / (M_Pl ^ 2 / 2 - 2 * X * deriv (fun _ : ℝ => M_Pl ^ 2 / 2) X) - 1 = 0) := by
  refine ⟨?_, ?_, ?_⟩
  · intro Lambda_z delta_rho hL hlt
    exact div_pos_of_neg_of_neg (by linarith) (by linarith)
  · intro k1_sq mu_sq lam_self hlt hlam
    dsimp only
    have hgap : 0 < mu_sq - k1_sq := sub_pos.mpr hlt
    have harg : 0 < (mu_sq - k1_sq) / lam_self := div_pos hgap hlam
    have hchi_pos : 0 < Real.sqrt ((mu_sq - k1_sq) / lam_self) := Real.sqrt_pos.mpr harg
    have hsq : Real.sqrt ((mu_sq - k1_sq) / lam_self) ^ 2 = (mu_sq - k1_sq) / lam_self :=
      Real.sq_sqrt (le_of_lt harg)
    refine ⟨hchi_pos, ?_, ?_⟩
    · rw [hsq]
      have h0 : (k1_sq - mu_sq) + lam_self * ((mu_sq - k1_sq) / lam_self) = 0 := by
        field_simp [hlam.ne']
        ring
      rw [h0, mul_zero]
    · have h4 :
          Real.sqrt ((mu_sq - k1_sq) / lam_self) ^ 4 = ((mu_sq - k1_sq) / lam_self) ^ 2 := by
        calc Real.sqrt ((mu_sq - k1_sq) / lam_self) ^ 4
            = (Real.sqrt ((mu_sq - k1_sq) / lam_self) ^ 2) ^ 2 := by ring
          _ = ((mu_sq - k1_sq) / lam_self) ^ 2 := by rw [hsq]
      rw [hsq, h4]
      have henergy :
          (1 / 2 : ℝ) * (k1_sq - mu_sq) * ((mu_sq - k1_sq) / lam_self) +
              (1 / 4 : ℝ) * lam_self * ((mu_sq - k1_sq) / lam_self) ^ 2 =
            -((mu_sq - k1_sq) ^ 2 / (4 * lam_self)) := by
        field_simp [hlam.ne']
        ring
      rw [henergy]
      have hpos : 0 < (mu_sq - k1_sq) ^ 2 / (4 * lam_self) := by positivity
      linarith
  · intro M_Pl X hMpl
    rw [deriv_const]
    have hMpl2 : M_Pl ^ 2 / 2 ≠ 0 := by positivity
    rw [mul_zero, sub_zero, div_self hMpl2, sub_self]

private lemma sum_fin_cast (M : ℕ) :
    (∑ k : Fin M, (k : ℝ)) * 2 = (M : ℝ) * ((M : ℝ) - 1) := by
  induction M with
  | zero => simp
  | succ m ih =>
    rw [Fin.sum_univ_castSucc]
    simp only [Fin.val_castSucc, Fin.val_last]
    push_cast
    linarith

private lemma sum_fin_sq_cast (M : ℕ) :
    (∑ k : Fin M, (k : ℝ) ^ 2) * 6 = (M : ℝ) * ((M : ℝ) - 1) * (2 * (M : ℝ) - 1) := by
  induction M with
  | zero => simp
  | succ m ih =>
    rw [Fin.sum_univ_castSucc]
    simp only [Fin.val_castSucc, Fin.val_last]
    push_cast
    linarith

public theorem van_hove_endpoint_artifact_vs_midpoint (W : ℝ) (hW : 0 < W) (n : ℕ) :
    ((2 * W / ((n : ℝ) + 2)) *
        (∑ k : Fin (n + 2), (-W + 2 * W * (k : ℝ) / ((n : ℝ) + 1)) ^ 2) - 2 * W ^ 3 / 3 =
      4 * W ^ 3 / (3 * ((n : ℝ) + 1)) ∧
      0 < 4 * W ^ 3 / (3 * ((n : ℝ) + 1))) ∧
    ((2 * W / ((n : ℝ) + 2)) *
        (∑ k : Fin (n + 2), (-W + 2 * W * ((k : ℝ) + 1 / 2) / ((n : ℝ) + 2)) ^ 2) - 2 * W ^ 3 / 3 =
      -(2 * W ^ 3) / (3 * ((n : ℝ) + 2) ^ 2)) := by
  have hs1 : ∑ k : Fin (n + 2), (k : ℝ) = ((n : ℝ) + 2) * ((n : ℝ) + 1) / 2 := by
    have h := sum_fin_cast (n + 2)
    push_cast at h
    linarith
  have hs2 :
      ∑ k : Fin (n + 2), (k : ℝ) ^ 2 =
        ((n : ℝ) + 2) * ((n : ℝ) + 1) * (2 * (n : ℝ) + 3) / 6 := by
    have h := sum_fin_sq_cast (n + 2)
    push_cast at h
    linarith
  have hn1 : (n : ℝ) + 1 ≠ 0 := by positivity
  have hn2 : (n : ℝ) + 2 ≠ 0 := by positivity
  constructor
  · constructor
    · have hexp :
          ∑ k : Fin (n + 2), (-W + 2 * W * (k : ℝ) / ((n : ℝ) + 1)) ^ 2 =
            ∑ k : Fin (n + 2),
              (W ^ 2 + (-(4 * W ^ 2 / ((n : ℝ) + 1))) * (k : ℝ) +
                (4 * W ^ 2 / ((n : ℝ) + 1) ^ 2) * (k : ℝ) ^ 2) := by
        apply Finset.sum_congr rfl
        intro k _
        field_simp [hn1]
        ring
      rw [hexp, Finset.sum_add_distrib, Finset.sum_add_distrib, Finset.sum_const,
        Finset.card_univ, Fintype.card_fin, nsmul_eq_mul, ← Finset.mul_sum, ← Finset.mul_sum,
        hs1, hs2]
      push_cast
      field_simp [hn1, hn2]
      ring
    · positivity
  · have hexp :
        ∑ k : Fin (n + 2), (-W + 2 * W * ((k : ℝ) + 1 / 2) / ((n : ℝ) + 2)) ^ 2 =
          ∑ k : Fin (n + 2),
            ((-W + W / ((n : ℝ) + 2)) ^ 2 +
              (2 * (-W + W / ((n : ℝ) + 2)) * (2 * W / ((n : ℝ) + 2))) * (k : ℝ) +
              (4 * W ^ 2 / ((n : ℝ) + 2) ^ 2) * (k : ℝ) ^ 2) := by
      apply Finset.sum_congr rfl
      intro k _
      field_simp [hn2]
      ring
    rw [hexp, Finset.sum_add_distrib, Finset.sum_add_distrib, Finset.sum_const,
      Finset.card_univ, Fintype.card_fin, nsmul_eq_mul, ← Finset.mul_sum, ← Finset.mul_sum,
      hs1, hs2]
    push_cast
    field_simp [hn2]
    ring

#print axioms doran_overextremal_and_overpumped_failure
#print axioms clock_duality_superluminal_failure
#print axioms maxwell_non4d_conformal_failure
#print axioms raw_portal_z2_parity_failure
#print axioms evanescent_primes_fail_waveguide
#print axioms koide_negative_root_branch_failure
#print axioms model_v_pole_and_supercritical_unscreening
#print axioms van_hove_endpoint_artifact_vs_midpoint
