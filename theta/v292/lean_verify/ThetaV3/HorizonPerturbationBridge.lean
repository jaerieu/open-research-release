module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Comp
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public noncomputable def S_dS_dyn (M_Pl rho_th : ℝ) : ℝ :=
  24 * Real.pi ^ 2 * M_Pl ^ 4 / rho_th

@[expose] public noncomputable def S_AH_dyn (M_Pl H : ℝ) : ℝ :=
  8 * Real.pi ^ 2 * M_Pl ^ 2 / H ^ 2

public theorem model_v_entropy_rate_iff_vacuum_decay
    (M_Pl H rho_th rho_tot xi0 : ℝ)
    (hM : 0 < M_Pl) (hH : 0 < H) (hrho_th : 0 < rho_th) (hrho_tot : 0 < rho_tot)
    (hxi : 0 < xi0) (hF : rho_tot = 3 * M_Pl ^ 2 * H ^ 2) :
    (S_AH_dyn M_Pl H = 24 * Real.pi ^ 2 * M_Pl ^ 4 / rho_tot ∧
      S_AH_dyn M_Pl H / S_dS_dyn M_Pl rho_th = rho_th / rho_tot) ∧
    (∀ (rho_fn : ℝ → ℝ) (t rho_dot : ℝ),
      rho_fn t = rho_th → HasDerivAt rho_fn rho_dot t →
      HasDerivAt (fun s => S_dS_dyn M_Pl (rho_fn s))
        (-(24 * Real.pi ^ 2 * M_Pl ^ 4 / rho_th ^ 2) * rho_dot) t) ∧
    (∀ rho_dot : ℝ,
      (-(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) * rho_dot =
        3 * xi0 * S_AH_dyn M_Pl H) ↔
      (rho_dot = -3 * xi0 * H * rho_th ^ 2 / rho_tot)) ∧
    (∀ rho_dot : ℝ,
      rho_dot = -3 * xi0 * H * rho_th ^ 2 / rho_tot →
      0 < -(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) * rho_dot) := by
  have hpi : 0 < Real.pi := Real.pi_pos
  have hSAH_eq : S_AH_dyn M_Pl H = 24 * Real.pi ^ 2 * M_Pl ^ 4 / rho_tot := by
    unfold S_AH_dyn
    rw [hF]
    field_simp [hM.ne', hH.ne']
    ring
  have hratio : S_AH_dyn M_Pl H / S_dS_dyn M_Pl rho_th = rho_th / rho_tot := by
    rw [hSAH_eq]
    unfold S_dS_dyn
    field_simp [hpi.ne', hM.ne', hrho_th.ne', hrho_tot.ne']
  have hiff : ∀ rho_dot : ℝ,
      (-(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) * rho_dot =
        3 * xi0 * S_AH_dyn M_Pl H) ↔
      (rho_dot = -3 * xi0 * H * rho_th ^ 2 / rho_tot) := by
    intro rho_dot
    rw [hSAH_eq]
    have hfac_ne : -(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) ≠ 0 := by
      have hpos : 0 < 24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2) := by positivity
      linarith
    have hdiff :
        -(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) * rho_dot -
            3 * xi0 * (24 * Real.pi ^ 2 * M_Pl ^ 4 / rho_tot) =
          -(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) *
            (rho_dot + 3 * xi0 * H * rho_th ^ 2 / rho_tot) := by
      field_simp [hH.ne', hrho_th.ne', hrho_tot.ne']
      ring
    constructor
    · intro h
      have h0 : -(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) *
          (rho_dot + 3 * xi0 * H * rho_th ^ 2 / rho_tot) = 0 := by
        linarith
      have hsum : rho_dot + 3 * xi0 * H * rho_th ^ 2 / rho_tot = 0 :=
        (mul_eq_zero.mp h0).resolve_left hfac_ne
      have hneg : rho_dot = -(3 * xi0 * H * rho_th ^ 2 / rho_tot) :=
        eq_neg_of_add_eq_zero_left hsum
      rw [hneg]
      ring
    · intro h
      have hsum : rho_dot + 3 * xi0 * H * rho_th ^ 2 / rho_tot = 0 := by
        rw [h]
        ring
      have h0 : -(24 * Real.pi ^ 2 * M_Pl ^ 4 / (H * rho_th ^ 2)) *
          (rho_dot + 3 * xi0 * H * rho_th ^ 2 / rho_tot) = 0 := by
        rw [hsum, mul_zero]
      linarith
  refine ⟨⟨hSAH_eq, hratio⟩, ?_, hiff, ?_⟩
  · intro rho_fn t rho_dot hval hderiv
    unfold S_dS_dyn
    have hne : rho_fn t ≠ 0 := by
      rw [hval]
      exact hrho_th.ne'
    have hq := (hasDerivAt_const t (24 * Real.pi ^ 2 * M_Pl ^ 4)).div hderiv hne
    refine hq.congr_deriv ?_
    rw [hval]
    ring
  · intro rho_dot hdot
    rw [(hiff rho_dot).mpr hdot]
    unfold S_AH_dyn
    positivity

public theorem cai_kim_apparent_horizon_attractor_iff
    (xi0 omega_th : ℝ) (hxi : 0 < xi0) :
    (3 * (1 - omega_th) - 3 * xi0 * omega_th = 0 ↔ omega_th = 1 / (1 + xi0)) ∧
    (omega_th = 1 / (1 + xi0) →
      1 - omega_th = xi0 / (1 + xi0) ∧ 0 < omega_th ∧ omega_th < 1) ∧
    (omega_th < 1 / (1 + xi0) → 3 * xi0 * omega_th < 3 * (1 - omega_th)) ∧
    (1 / (1 + xi0) < omega_th → 3 * (1 - omega_th) < 3 * xi0 * omega_th) := by
  have h1xi_pos : 0 < 1 + xi0 := by linarith
  have h1xi_ne : 1 + xi0 ≠ 0 := h1xi_pos.ne'
  refine ⟨?_, ?_, ?_, ?_⟩
  · constructor
    · intro h
      have hmul : (1 + xi0) * omega_th = 1 := by linarith
      field_simp [h1xi_ne]
      linarith
    · intro h
      rw [h]
      field_simp [h1xi_ne]
      ring
  · intro h
    rw [h]
    refine ⟨?_, by positivity, ?_⟩
    · field_simp [h1xi_ne]
      ring
    · exact (div_lt_one h1xi_pos).mpr (by linarith)
  · intro hlt
    have hmul : omega_th * (1 + xi0) < 1 := (lt_div_iff₀ h1xi_pos).mp hlt
    linarith
  · intro hgt
    have hmul : 1 < omega_th * (1 + xi0) := (div_lt_iff₀ h1xi_pos).mp hgt
    linarith

public theorem eq8_comoving_clock_perturbation_closure :
    (∀ Phi dphi_dot : ℝ,
      HasDerivAt (fun eps : ℝ => -((1 + eps * dphi_dot) ^ 2) / (1 + 2 * eps * Phi) + 1)
        (2 * (Phi - dphi_dot)) 0 ∧
      (2 * (Phi - dphi_dot) = 0 ↔ dphi_dot = Phi)) ∧
    (∀ (Lam : ℝ → ℝ) (t Q_bar dphi grad_dphi : ℝ),
      HasDerivAt Lam (-Q_bar) t →
      HasDerivAt (fun eps : ℝ => Lam (t + eps * dphi)) (-Q_bar * dphi) 0 ∧
      (-(-Q_bar * dphi) = Q_bar * dphi) ∧
      ((-Q_bar * grad_dphi) + Q_bar * grad_dphi = 0)) ∧
    (∀ Phi dphi dphi_dot Q_bar Q_bar_dot : ℝ,
      dphi = 0 → dphi_dot = 0 → 2 * (Phi - dphi_dot) = 0 →
      Phi = 0 ∧ -Q_bar * dphi = 0 ∧ -Q_bar * Phi - Q_bar_dot * dphi = 0) ∧
    (∀ delta_rho_dm_clock H rho_dm Q_bar dphi : ℝ,
      (delta_rho_dm_clock + (-3 * H * rho_dm + Q_bar) * dphi) +
        (-Q_bar * dphi) + 3 * H * rho_dm * dphi = delta_rho_dm_clock) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro Phi dphi_dot
    refine ⟨?_, ⟨by intro h; linarith, by intro h; linarith⟩⟩
    have hlin1 : HasDerivAt (fun eps : ℝ => 1 + eps * dphi_dot) dphi_dot 0 := by
      have h := ((hasDerivAt_id (0 : ℝ)).mul_const dphi_dot).const_add (1 : ℝ)
      refine h.congr_deriv ?_
      ring
    have hnum : HasDerivAt (fun eps : ℝ => -((1 + eps * dphi_dot) ^ 2))
        (-(2 * (1 + 0 * dphi_dot) ^ (2 - 1) * dphi_dot)) 0 :=
      (hlin1.pow 2).neg
    have hden : HasDerivAt (fun eps : ℝ => 1 + 2 * eps * Phi) (2 * Phi) 0 := by
      have h := (((hasDerivAt_id (0 : ℝ)).const_mul (2 : ℝ)).mul_const Phi).const_add (1 : ℝ)
      refine h.congr_deriv ?_
      ring
    have hden_ne : (1 : ℝ) + 2 * 0 * Phi ≠ 0 := by norm_num
    have hq := (hnum.div hden hden_ne).add_const (1 : ℝ)
    refine hq.congr_deriv ?_
    ring
  · intro Lam t Q_bar dphi grad_dphi hLam
    have hlin : HasDerivAt (fun eps : ℝ => t + eps * dphi) dphi 0 := by
      have h := ((hasDerivAt_id (0 : ℝ)).mul_const dphi).const_add t
      refine h.congr_deriv ?_
      ring
    have hLam0 : HasDerivAt Lam (-Q_bar) (t + 0 * dphi) := by
      simpa using hLam
    have hcomp : HasDerivAt (fun eps : ℝ => Lam (t + eps * dphi)) (-Q_bar * dphi) 0 :=
      hLam0.comp 0 hlin
    exact ⟨hcomp, by ring, by ring⟩
  · intro Phi dphi dphi_dot Q_bar Q_bar_dot hdphi hdphi_dot hcon
    have hPhi : Phi = 0 := by linarith
    refine ⟨hPhi, ?_, ?_⟩
    · rw [hdphi]
      ring
    · rw [hPhi, hdphi]
      ring
  · intro delta_rho_dm_clock H rho_dm Q_bar dphi
    ring

#print axioms model_v_entropy_rate_iff_vacuum_decay
#print axioms cai_kim_apparent_horizon_attractor_iff
#print axioms eq8_comoving_clock_perturbation_closure
