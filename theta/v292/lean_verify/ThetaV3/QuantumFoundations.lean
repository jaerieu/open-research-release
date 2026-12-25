module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Basic.Complex.Basic
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv
public import Mathlib.Analysis.SpecialFunctions.Log.Basic
public import Mathlib.Analysis.SpecialFunctions.Pow.Real
public import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.Data.Fintype.BigOperators
public import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public noncomputable def tr_ii1 {Omega : ℕ}
    (A : Matrix (Fin Omega) (Fin Omega) ℂ) : ℂ :=
  Matrix.trace A / (Omega : ℂ)

@[expose] public def pure_rho {Omega : ℕ} (psi : Fin Omega → ℂ) :
    Matrix (Fin Omega) (Fin Omega) ℂ :=
  fun j k => psi j * starRingEnd ℂ (psi k)

@[expose] public def quantum_expect {n : ℕ}
    (H : Matrix (Fin n) (Fin n) ℂ) (psi : Fin n → ℂ) : ℂ :=
  ∑ j : Fin n, starRingEnd ℂ (psi j) * Matrix.mulVec H psi j

private lemma sum_fin_succ_cast (N : ℕ) :
    (∑ k : Fin N, ((k : ℝ) + 1) / 2) = (N : ℝ) * ((N : ℝ) + 1) / 4 := by
  induction N with
  | zero => simp
  | succ m ih =>
    rw [Fin.sum_univ_castSucc]
    simp only [Fin.val_castSucc, Fin.val_last]
    rw [ih]
    push_cast
    ring

public theorem type_ii1_trace_and_uv_zeropoint_invariance :
    (∀ (Omega : ℕ), 0 < Omega → ∀ (A B : Matrix (Fin Omega) (Fin Omega) ℂ),
      tr_ii1 (1 : Matrix (Fin Omega) (Fin Omega) ℂ) = 1 ∧
      tr_ii1 (A * B) = tr_ii1 (B * A)) ∧
    (∀ (Omega : ℕ) (psi : Fin Omega → ℂ) (E0 t : ℝ),
      pure_rho (fun j => Complex.exp (-(Complex.I * ((E0 * t : ℝ) : ℂ))) * psi j) = pure_rho psi) ∧
    (∀ N_uv : ℕ,
      (∑ k : Fin N_uv, ((k : ℝ) + 1) / 2) = (N_uv : ℝ) * ((N_uv : ℝ) + 1) / 4 ∧
      (N_uv : ℝ) ^ 2 / 4 ≤ (N_uv : ℝ) * ((N_uv : ℝ) + 1) / 4) := by
  refine ⟨?_, ?_, ?_⟩
  · intro Omega hO A B
    have hO_ne : (Omega : ℂ) ≠ 0 := Nat.cast_ne_zero.mpr hO.ne'
    constructor
    · unfold tr_ii1
      simp [Matrix.trace_one, hO_ne]
    · unfold tr_ii1
      rw [Matrix.trace_mul_comm]
  · intro Omega psi E0 t
    ext j k
    unfold pure_rho
    have hconj :
        starRingEnd ℂ (Complex.exp (-(Complex.I * ((E0 * t : ℝ) : ℂ)))) =
          Complex.exp (Complex.I * ((E0 * t : ℝ) : ℂ)) := by
      rw [← Complex.exp_conj]
      simp [Complex.conj_I, Complex.conj_ofReal]
    have hcancel :
        Complex.exp (-(Complex.I * ((E0 * t : ℝ) : ℂ))) *
          Complex.exp (Complex.I * ((E0 * t : ℝ) : ℂ)) = 1 := by
      rw [← Complex.exp_add]
      simp
    simp only [map_mul, hconj]
    calc
      Complex.exp (-(Complex.I * ((E0 * t : ℝ) : ℂ))) * psi j *
          (Complex.exp (Complex.I * ((E0 * t : ℝ) : ℂ)) * starRingEnd ℂ (psi k))
          = (Complex.exp (-(Complex.I * ((E0 * t : ℝ) : ℂ))) *
              Complex.exp (Complex.I * ((E0 * t : ℝ) : ℂ))) *
              (psi j * starRingEnd ℂ (psi k)) := by ring
      _ = 1 * (psi j * starRingEnd ℂ (psi k)) := by rw [hcancel]
      _ = psi j * starRingEnd ℂ (psi k) := one_mul _
  · intro N_uv
    refine ⟨sum_fin_succ_cast N_uv, ?_⟩
    have hN : (0 : ℝ) ≤ (N_uv : ℝ) := Nat.cast_nonneg N_uv
    nlinarith

public theorem unitary_energy_conservation_vip2_safety {n : ℕ}
    (H U : Matrix (Fin n) (Fin n) ℂ) (psi : Fin n → ℂ)
    (hU : Matrix.conjTranspose U * U = 1)
    (hcomm : U * H = H * U) :
    quantum_expect H (Matrix.mulVec U psi) = quantum_expect H psi ∧
    quantum_expect H (Matrix.mulVec U psi) - quantum_expect H psi = 0 := by
  have heq : quantum_expect H (Matrix.mulVec U psi) = quantum_expect H psi := by
    unfold quantum_expect
    have hlhs :
        ∑ j : Fin n, starRingEnd ℂ (Matrix.mulVec U psi j) * Matrix.mulVec H (Matrix.mulVec U psi) j =
          dotProduct (star (Matrix.mulVec U psi)) (Matrix.mulVec (H * U) psi) := by
      rw [Matrix.mulVec_mulVec]
      rfl
    rw [hlhs, ← hcomm, Matrix.star_mulVec, Matrix.dotProduct_mulVec]
    rw [Matrix.vecMul_vecMul, ← Matrix.mul_assoc, hU, Matrix.one_mul, ← Matrix.dotProduct_mulVec]
    rfl
  exact ⟨heq, sub_eq_zero.mpr heq⟩

public theorem quantum_darwinism_redundancy_and_purification :
    (∀ (d : ℕ) (psi : Fin d → ℂ),
      (∑ j : Fin d, psi j * starRingEnd ℂ (psi j)) = 1 →
      Matrix.trace (pure_rho psi) = 1 ∧
      pure_rho psi * pure_rho psi = pure_rho psi ∧
      Matrix.trace (pure_rho psi * pure_rho psi) = 1) ∧
    (-((1 / 2 : ℝ) * Real.log (1 / 2) + (1 / 2 : ℝ) * Real.log (1 / 2)) = Real.log 2) ∧
    (let S_bin := -((1 / 2 : ℝ) * Real.log (1 / 2) + (1 / 2 : ℝ) * Real.log (1 / 2));
      S_bin + S_bin - S_bin = Real.log 2 ∧
      S_bin + S_bin - 0 = 2 * Real.log 2) ∧
    (let s2 : ℂ := ((Real.sqrt 2 : ℝ) : ℂ);
      let psi_bell : Fin 4 → ℂ := ![1 / s2, 0, 0, 1 / s2];
      Matrix.trace (pure_rho psi_bell) = 1 ∧
      pure_rho psi_bell * pure_rho psi_bell = pure_rho psi_bell ∧
      (pure_rho psi_bell 0 0 + pure_rho psi_bell 1 1 = (1 / 2 : ℂ)) ∧
      (pure_rho psi_bell 0 2 + pure_rho psi_bell 1 3 = 0) ∧
      (pure_rho psi_bell 2 0 + pure_rho psi_bell 3 1 = 0) ∧
      (pure_rho psi_bell 2 2 + pure_rho psi_bell 3 3 = (1 / 2 : ℂ))) := by
  have hSbin : -((1 / 2 : ℝ) * Real.log (1 / 2) + (1 / 2 : ℝ) * Real.log (1 / 2)) = Real.log 2 := by
    rw [one_div, Real.log_inv]
    ring
  have hpure : ∀ (d : ℕ) (psi : Fin d → ℂ),
      (∑ j : Fin d, psi j * starRingEnd ℂ (psi j)) = 1 →
      Matrix.trace (pure_rho psi) = 1 ∧
      pure_rho psi * pure_rho psi = pure_rho psi ∧
      Matrix.trace (pure_rho psi * pure_rho psi) = 1 := by
    intro d psi hnorm
    have htr : Matrix.trace (pure_rho psi) = 1 := by
      simpa [Matrix.trace, Matrix.diag, pure_rho] using hnorm
    have hidem : pure_rho psi * pure_rho psi = pure_rho psi := by
      ext j k
      simp only [Matrix.mul_apply, pure_rho]
      have hfac :
          ∑ l : Fin d, psi j * starRingEnd ℂ (psi l) * (psi l * starRingEnd ℂ (psi k)) =
            (psi j * starRingEnd ℂ (psi k)) * ∑ l : Fin d, psi l * starRingEnd ℂ (psi l) := by
        rw [Finset.mul_sum]
        apply Finset.sum_congr rfl
        intro l _
        ring
      rw [hfac, hnorm, mul_one]
    exact ⟨htr, hidem, by rw [hidem, htr]⟩
  refine ⟨hpure, hSbin, ⟨by linarith, by linarith⟩, ?_⟩
  dsimp only
  have hs2_sq : ((Real.sqrt 2 : ℝ) : ℂ) ^ 2 = 2 := by
    exact_mod_cast Real.sq_sqrt (by norm_num : (0 : ℝ) ≤ 2)
  have hs2_conj : starRingEnd ℂ ((Real.sqrt 2 : ℝ) : ℂ) = ((Real.sqrt 2 : ℝ) : ℂ) :=
    Complex.conj_ofReal _
  have hinv_sq : ((Real.sqrt 2 : ℝ) : ℂ)⁻¹ * ((Real.sqrt 2 : ℝ) : ℂ)⁻¹ = 2⁻¹ := by
    rw [← mul_inv, ← sq, hs2_sq]
  have hbell_norm :
      (∑ j : Fin 4, (![1 / ((Real.sqrt 2 : ℝ) : ℂ), 0, 0, 1 / ((Real.sqrt 2 : ℝ) : ℂ)] : Fin 4 → ℂ) j *
        starRingEnd ℂ ((![1 / ((Real.sqrt 2 : ℝ) : ℂ), 0, 0, 1 / ((Real.sqrt 2 : ℝ) : ℂ)] : Fin 4 → ℂ) j)) = 1 := by
    rw [Fin.sum_univ_four]
    simp [hs2_conj, hinv_sq]
    norm_num
  have hbell := hpure 4 ![1 / ((Real.sqrt 2 : ℝ) : ℂ), 0, 0, 1 / ((Real.sqrt 2 : ℝ) : ℂ)] hbell_norm
  refine ⟨hbell.1, hbell.2.1, ?_, ?_, ?_, ?_⟩
  · simp [pure_rho, hs2_conj, hinv_sq]
  · simp [pure_rho]
  · simp [pure_rho]
  · simp [pure_rho, hs2_conj, hinv_sq]

public theorem qutrit_qubit_offset_ratio_and_van_hove_recurrence
    (N_E : ℕ) (hN : 1 ≤ N_E) (W : ℝ) :
    Real.log ((3 : ℝ) ^ N_E) ≠ 0 ∧
    Real.log ((2 : ℝ) ^ N_E) ≠ 0 ∧
    ((1 / Real.log ((3 : ℝ) ^ N_E)) / (1 / Real.log ((2 : ℝ) ^ N_E)) = Real.log 2 / Real.log 3) ∧
    (0 < Real.log 2 / Real.log 3 ∧ Real.log 2 / Real.log 3 < 1) ∧
    (2 * W / (N_E : ℝ) = (2 * W * Real.log 2) * (1 / Real.log ((2 : ℝ) ^ N_E))) := by
  have hN_pos : (0 : ℝ) < (N_E : ℝ) := Nat.cast_pos.mpr (by omega)
  have hlog2_pos : 0 < Real.log 2 := Real.log_pos (by norm_num)
  have hlog3_pos : 0 < Real.log 3 := Real.log_pos (by norm_num)
  have hlog23 : Real.log 2 < Real.log 3 := Real.log_lt_log (by norm_num) (by norm_num)
  have hpow2 : Real.log ((2 : ℝ) ^ N_E) = (N_E : ℝ) * Real.log 2 := Real.log_pow 2 N_E
  have hpow3 : Real.log ((3 : ℝ) ^ N_E) = (N_E : ℝ) * Real.log 3 := Real.log_pow 3 N_E
  have hne2 : Real.log ((2 : ℝ) ^ N_E) ≠ 0 := by
    rw [hpow2]
    positivity
  have hne3 : Real.log ((3 : ℝ) ^ N_E) ≠ 0 := by
    rw [hpow3]
    positivity
  refine ⟨hne3, hne2, ?_, ⟨div_pos hlog2_pos hlog3_pos, (div_lt_one hlog3_pos).mpr hlog23⟩, ?_⟩
  · rw [hpow2, hpow3]
    field_simp [hN_pos.ne', hlog2_pos.ne', hlog3_pos.ne']
  · rw [hpow2]
    field_simp [hN_pos.ne', hlog2_pos.ne']

public theorem holographic_desitter_and_neutrino_scale_identity
    (M_Pl H0 omega_theta0 : ℝ) (hM : 0 < M_Pl) (hH : 0 < H0) (hO : 0 < omega_theta0) :
    let rho_theta0 := 3 * omega_theta0 * H0 ^ 2 * M_Pl ^ 2
    let S_dS := 8 * Real.pi ^ 2 * M_Pl ^ 2 / (H0 ^ 2 * omega_theta0)
    0 < S_dS ∧
    24 * Real.pi ^ 2 * M_Pl ^ 4 / S_dS = rho_theta0 ∧
    (Real.rpow rho_theta0 (1 / 4 : ℝ)) ^ 4 = rho_theta0 := by
  dsimp only
  have hpi : 0 < Real.pi := Real.pi_pos
  have hS : 0 < 8 * Real.pi ^ 2 * M_Pl ^ 2 / (H0 ^ 2 * omega_theta0) := by positivity
  have hrho_pos : 0 < 3 * omega_theta0 * H0 ^ 2 * M_Pl ^ 2 := by positivity
  refine ⟨hS, ?_, ?_⟩
  · field_simp [hM.ne', hH.ne', hO.ne', hpi.ne']
    ring
  · change ((3 * omega_theta0 * H0 ^ 2 * M_Pl ^ 2) ^ (1 / 4 : ℝ)) ^ (4 : ℕ) =
      3 * omega_theta0 * H0 ^ 2 * M_Pl ^ 2
    rw [← Real.rpow_natCast, ← Real.rpow_mul (le_of_lt hrho_pos)]
    norm_num

#print axioms type_ii1_trace_and_uv_zeropoint_invariance
#print axioms unitary_energy_conservation_vip2_safety
#print axioms quantum_darwinism_redundancy_and_purification
#print axioms qutrit_qubit_offset_ratio_and_van_hove_recurrence
#print axioms holographic_desitter_and_neutrino_scale_identity
