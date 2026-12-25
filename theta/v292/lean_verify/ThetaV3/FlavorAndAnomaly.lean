module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Basic.Complex.Basic
public import Mathlib.Analysis.Real.Pi.Bounds
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
public import Mathlib.LinearAlgebra.Matrix.Notation
public import Mathlib.LinearAlgebra.Matrix.Trace
public import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
public import ThetaV3.MasterBridge
import all ThetaV3.MasterBridge
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

@[expose] public def anomaly_su3_sq_u1 (YQ Yu Yd : ℝ) : ℝ :=
  2 * YQ - Yu - Yd

@[expose] public def anomaly_su2_sq_u1 (YQ YL : ℝ) : ℝ :=
  3 * YQ + YL

@[expose] public def anomaly_grav_sq_u1 (YQ Yu Yd YL Ye Ynu : ℝ) : ℝ :=
  6 * YQ - 3 * Yu - 3 * Yd + 2 * YL - Ye - Ynu

@[expose] public def anomaly_u1_cubed (YQ Yu Yd YL Ye Ynu : ℝ) : ℝ :=
  6 * YQ ^ 3 - 3 * Yu ^ 3 - 3 * Yd ^ 3 + 2 * YL ^ 3 - Ye ^ 3 - Ynu ^ 3

@[expose] public noncomputable def P_dem : Matrix (Fin 3) (Fin 3) ℝ :=
  fun _ _ => (1 / 3 : ℝ)

@[expose] public noncomputable def U_TBM : Matrix (Fin 3) (Fin 3) ℝ :=
  !![Real.sqrt 2 / Real.sqrt 3, 1 / Real.sqrt 3, 0;
     -(1 / (Real.sqrt 2 * Real.sqrt 3)), 1 / Real.sqrt 3, 1 / Real.sqrt 2;
     -(1 / (Real.sqrt 2 * Real.sqrt 3)), 1 / Real.sqrt 3, -(1 / Real.sqrt 2)]

@[expose] public noncomputable def M_nni (m1 m2 : ℝ) : Matrix (Fin 2) (Fin 2) ℝ :=
  !![0, Real.sqrt (m1 * m2); Real.sqrt (m1 * m2), m2 - m1]

@[expose] public noncomputable def O_nni (m1 m2 : ℝ) : Matrix (Fin 2) (Fin 2) ℝ :=
  !![Real.sqrt m2 / Real.sqrt (m1 + m2), Real.sqrt m1 / Real.sqrt (m1 + m2);
     -(Real.sqrt m1 / Real.sqrt (m1 + m2)), Real.sqrt m2 / Real.sqrt (m1 + m2)]

@[expose] public noncomputable def cobi_re (psi : ℝ) : Matrix (Fin 3) (Fin 3) ℝ :=
  !![Real.sqrt 2 / Real.sqrt 3, Real.cos psi / Real.sqrt 3, 0;
     -(1 / (Real.sqrt 2 * Real.sqrt 3)), Real.cos psi / Real.sqrt 3, Real.cos psi / Real.sqrt 2;
     -(1 / (Real.sqrt 2 * Real.sqrt 3)), Real.cos psi / Real.sqrt 3, -(Real.cos psi / Real.sqrt 2)]

@[expose] public noncomputable def cobi_im (psi : ℝ) : Matrix (Fin 3) (Fin 3) ℝ :=
  !![0, 0, -(Real.sin psi / Real.sqrt 3);
     0, -(Real.sin psi / Real.sqrt 2), -(Real.sin psi / Real.sqrt 3);
     0, Real.sin psi / Real.sqrt 2, -(Real.sin psi / Real.sqrt 3)]

@[expose] public noncomputable def cobi_mod_sq (psi : ℝ) (i j : Fin 3) : ℝ :=
  (cobi_re psi i j) ^ 2 + (cobi_im psi i j) ^ 2

@[expose] public noncomputable def U_cobi (psi : ℝ) : Matrix (Fin 3) (Fin 3) ℂ :=
  fun i j => ((cobi_re psi i j : ℝ) : ℂ) + Complex.I * ((cobi_im psi i j : ℝ) : ℂ)

public theorem sm_chiral_hypercharge_anomaly_uniqueness :
    (∀ YQ Yu Yd YL Ye : ℝ,
      anomaly_su3_sq_u1 YQ Yu Yd = 0 →
      anomaly_su2_sq_u1 YQ YL = 0 →
      anomaly_grav_sq_u1 YQ Yu Yd YL Ye 0 = 0 →
      YL = -3 * YQ ∧ Ye = -6 * YQ ∧ Yd = 2 * YQ - Yu ∧
      anomaly_u1_cubed YQ Yu Yd YL Ye 0 = 18 * YQ * (2 * YQ + Yu) * (4 * YQ - Yu)) ∧
    (∀ YQ Yu Yd YL Ye : ℝ,
      (anomaly_su3_sq_u1 YQ Yu Yd = 0 ∧
        anomaly_su2_sq_u1 YQ YL = 0 ∧
        anomaly_grav_sq_u1 YQ Yu Yd YL Ye 0 = 0 ∧
        anomaly_u1_cubed YQ Yu Yd YL Ye 0 = 0 ∧
        Ye = -1 ∧ Yd < Yu) ↔
      (YQ = 1 / 6 ∧ Yu = 2 / 3 ∧ Yd = -(1 / 3) ∧ YL = -(1 / 2) ∧ Ye = -1)) := by
  have hlin : ∀ YQ Yu Yd YL Ye : ℝ,
      anomaly_su3_sq_u1 YQ Yu Yd = 0 →
      anomaly_su2_sq_u1 YQ YL = 0 →
      anomaly_grav_sq_u1 YQ Yu Yd YL Ye 0 = 0 →
      YL = -3 * YQ ∧ Ye = -6 * YQ ∧ Yd = 2 * YQ - Yu ∧
      anomaly_u1_cubed YQ Yu Yd YL Ye 0 = 18 * YQ * (2 * YQ + Yu) * (4 * YQ - Yu) := by
    intro YQ Yu Yd YL Ye h3 h2 hg
    unfold anomaly_su3_sq_u1 at h3
    unfold anomaly_su2_sq_u1 at h2
    unfold anomaly_grav_sq_u1 at hg
    have hYL : YL = -3 * YQ := by linarith
    have hYd : Yd = 2 * YQ - Yu := by linarith
    have hYe : Ye = -6 * YQ := by linarith
    refine ⟨hYL, hYe, hYd, ?_⟩
    unfold anomaly_u1_cubed
    rw [hYL, hYd, hYe]
    ring
  refine ⟨hlin, ?_⟩
  intro YQ Yu Yd YL Ye
  constructor
  · rintro ⟨h3, h2, hg, h1, hYe_eq, hord⟩
    rcases hlin YQ Yu Yd YL Ye h3 h2 hg with ⟨hYL, hYe, hYd, hfac⟩
    have hYQ : YQ = 1 / 6 := by linarith
    have hprod : 18 * YQ * (2 * YQ + Yu) * (4 * YQ - Yu) = 0 := by linarith
    rw [hYQ] at hprod
    have hzero : (2 * (1 / 6 : ℝ) + Yu) * (4 * (1 / 6 : ℝ) - Yu) = 0 := by linarith
    rcases mul_eq_zero.mp hzero with hneg | hpos
    · exfalso
      linarith
    · have hYu : Yu = 2 / 3 := by linarith
      refine ⟨hYQ, hYu, by linarith, by linarith, hYe_eq⟩
  · rintro ⟨rfl, rfl, rfl, rfl, rfl⟩
    unfold anomaly_su3_sq_u1 anomaly_su2_sq_u1 anomaly_grav_sq_u1 anomaly_u1_cubed
    norm_num

public theorem majorana_seesaw_charge_quantization_and_bl_drift :
    (∀ eps : ℝ,
      let YQ := eps
      let Yu := eps + 1 / 2
      let Yd := eps - 1 / 2
      let YL := -3 * eps
      let Ye := -3 * eps - 1 / 2
      let Ynu := -3 * eps + 1 / 2
      anomaly_su3_sq_u1 YQ Yu Yd = 0 ∧
      anomaly_su2_sq_u1 YQ YL = 0 ∧
      anomaly_grav_sq_u1 YQ Yu Yd YL Ye Ynu = 0 ∧
      anomaly_u1_cubed YQ Yu Yd YL Ye Ynu = 0 ∧
      (eps ≠ 1 / 6 →
        ((1 / 2 + YQ) + 2 * (-(1 / 2) + YQ) ≠ 0) ∧
        (1 / 2 + YL ≠ 0))) ∧
    (∀ eps M_R : ℝ, M_R ≠ 0 →
      (M_R * (2 * (-3 * eps + 1 / 2)) = 0 ↔ eps = 1 / 6) ∧
      (eps = 1 / 6 →
        let Qu : ℝ := 1 / 2 + eps
        let Qd : ℝ := -(1 / 2) + eps
        let Qnu : ℝ := 1 / 2 + (-3 * eps)
        let Qe : ℝ := -(1 / 2) + (-3 * eps)
        Qu = 2 / 3 ∧ Qd = -(1 / 3) ∧ Qnu = 0 ∧ Qe = -1 ∧
        Qu + 2 * Qd = 0 ∧ 2 * Qu + Qd = 1 ∧ (2 * Qu + Qd) + Qe = 0)) := by
  refine ⟨?_, ?_⟩
  · intro eps
    dsimp only
    unfold anomaly_su3_sq_u1 anomaly_su2_sq_u1 anomaly_grav_sq_u1 anomaly_u1_cubed
    refine ⟨by ring, by ring, by ring, by ring, ?_⟩
    intro hne
    constructor <;> intro h <;> apply hne <;> linarith
  · intro eps M_R hMR
    constructor
    · constructor
      · intro h
        rcases mul_eq_zero.mp h with h0 | hY
        · exact absurd h0 hMR
        · linarith
      · intro heps
        rw [heps]
        ring
    · intro heps
      rw [heps]
      dsimp only
      norm_num

public theorem canonical_hypercharge_normalization_and_24_split :
    (3 * ((1 / 2 : ℝ) ^ 2 + (-(1 / 2 : ℝ)) ^ 2) + 1 * ((1 / 2 : ℝ) ^ 2 + (-(1 / 2 : ℝ)) ^ 2) = 2) ∧
    (6 * (1 / 6 : ℝ) ^ 2 + 3 * (2 / 3 : ℝ) ^ 2 + 3 * (-(1 / 3 : ℝ)) ^ 2 +
      2 * (-(1 / 2 : ℝ)) ^ 2 + 1 * (-1 : ℝ) ^ 2 = 10 / 3) ∧
    ((2 : ℝ) / (10 / 3 : ℝ) = 3 / 5) ∧
    ((3 ^ 2 - 1) + (2 ^ 2 - 1) + 1 = 12) ∧
    (5 ^ 2 - 1 = 4 * Fintype.card (Equiv.Perm P1F2)) ∧
    ((5 ^ 2 - 1) - ((3 ^ 2 - 1) + (2 ^ 2 - 1) + 1) = 2 * 3 * 2) ∧
    (6 + 3 + 3 + 2 + 1 + 1 = 2 ^ 4) := by
  have hcard : Fintype.card (Equiv.Perm P1F2) = 6 := gl2_f2_mulEquiv_perm_p1.2.1
  refine ⟨by norm_num, by norm_num, by norm_num, by decide, ?_, by decide, by decide⟩
  rw [hcard]
  decide

public theorem s3_quark_ckm_identity_and_weinberg_nni_rotation :
    (P_dem * P_dem = P_dem ∧ Matrix.trace P_dem = 1) ∧
    (Matrix.transpose U_TBM * U_TBM = 1 ∧ U_TBM * Matrix.transpose U_TBM = 1 ∧
      Matrix.transpose U_TBM * P_dem * U_TBM = !![(0 : ℝ), 0, 0; 0, 1, 0; 0, 0, 0]) ∧
    (∀ m1 m2 : ℝ, 0 < m1 → 0 < m2 →
      Matrix.transpose (O_nni m1 m2) * (O_nni m1 m2) = 1 ∧
      Matrix.transpose (O_nni m1 m2) * (M_nni m1 m2) * (O_nni m1 m2) = !![-m1, 0; 0, m2] ∧
      (O_nni m1 m2 0 1) ^ 2 = m1 / (m1 + m2)) := by
  have hs2_pos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
  have hs3_pos : 0 < Real.sqrt 3 := Real.sqrt_pos.mpr (by norm_num)
  have hs2 : Real.sqrt 2 ^ 2 = 2 := Real.sq_sqrt (by norm_num)
  have hs3 : Real.sqrt 3 ^ 2 = 3 := Real.sq_sqrt (by norm_num)
  have hs2_4 : Real.sqrt 2 ^ 4 = 4 := by
    calc Real.sqrt 2 ^ 4 = (Real.sqrt 2 ^ 2) ^ 2 := by ring
      _ = 4 := by rw [hs2]; norm_num
  have hs3_4 : Real.sqrt 3 ^ 4 = 9 := by
    calc Real.sqrt 3 ^ 4 = (Real.sqrt 3 ^ 2) ^ 2 := by ring
      _ = 9 := by rw [hs3]; norm_num
  have hP_idem : P_dem * P_dem = P_dem := by
    ext i j
    fin_cases i <;> fin_cases j <;> simp [P_dem, Matrix.mul_apply]
  have hP_tr : Matrix.trace P_dem = 1 := by
    change ∑ i : Fin 3, P_dem i i = 1
    rw [Fin.sum_univ_three]
    simp [P_dem]
    norm_num
  have hUtU : Matrix.transpose U_TBM * U_TBM = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [U_TBM, Matrix.mul_apply, Fin.sum_univ_three] <;>
      field_simp [hs2_pos.ne', hs3_pos.ne'] <;>
      ring_nf <;> (try rw [hs2_4]) <;> (try rw [hs2]) <;> (try rw [hs3]) <;> ring
  have hUUt : U_TBM * Matrix.transpose U_TBM = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [U_TBM, Matrix.mul_apply, Fin.sum_univ_three] <;>
      field_simp [hs2_pos.ne', hs3_pos.ne'] <;>
      ring_nf <;> rw [hs2, hs3] <;> ring
  have hDiag : Matrix.transpose U_TBM * P_dem * U_TBM = !![(0 : ℝ), 0, 0; 0, 1, 0; 0, 0, 0] := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [U_TBM, P_dem, Matrix.mul_apply, Fin.sum_univ_three] <;>
      field_simp [hs2_pos.ne', hs3_pos.ne'] <;>
      ring_nf <;> (try rw [hs2_4]) <;> (try rw [hs2]) <;> (try rw [hs3]) <;> ring
  refine ⟨⟨hP_idem, hP_tr⟩, ⟨hUtU, hUUt, hDiag⟩, ?_⟩
  intro m1 m2 hm1 hm2
  have hm12_pos : 0 < m1 + m2 := by linarith
  have hs12_pos : 0 < Real.sqrt (m1 + m2) := Real.sqrt_pos.mpr hm12_pos
  have hs1_sq : Real.sqrt m1 ^ 2 = m1 := Real.sq_sqrt (le_of_lt hm1)
  have hs2_sq : Real.sqrt m2 ^ 2 = m2 := Real.sq_sqrt (le_of_lt hm2)
  have hs12_sq : Real.sqrt (m1 + m2) ^ 2 = m1 + m2 := Real.sq_sqrt (le_of_lt hm12_pos)
  have hsmul : Real.sqrt (m1 * m2) = Real.sqrt m1 * Real.sqrt m2 :=
    Real.sqrt_mul (le_of_lt hm1) m2
  have hOtO : Matrix.transpose (O_nni m1 m2) * (O_nni m1 m2) = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [O_nni, Matrix.mul_apply, Fin.sum_univ_two] <;>
      field_simp [hs12_pos.ne'] <;>
      simp only [hs1_sq, hs2_sq, hs12_sq] <;> ring
  have hMO : (M_nni m1 m2) * (O_nni m1 m2) = (O_nni m1 m2) * !![-m1, 0; 0, m2] := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [O_nni, M_nni, hsmul, Matrix.mul_apply, Fin.sum_univ_two] <;>
      field_simp [hs12_pos.ne'] <;>
      ring_nf <;> (try rw [hs1_sq]) <;> (try rw [hs2_sq]) <;> ring
  refine ⟨hOtO, ?_, ?_⟩
  · calc
      Matrix.transpose (O_nni m1 m2) * (M_nni m1 m2) * (O_nni m1 m2)
          = Matrix.transpose (O_nni m1 m2) * ((M_nni m1 m2) * (O_nni m1 m2)) := by
              rw [Matrix.mul_assoc]
      _ = Matrix.transpose (O_nni m1 m2) * ((O_nni m1 m2) * !![-m1, 0; 0, m2]) := by
              rw [hMO]
      _ = (Matrix.transpose (O_nni m1 m2) * (O_nni m1 m2)) * !![-m1, 0; 0, m2] := by
              rw [Matrix.mul_assoc]
      _ = 1 * !![-m1, 0; 0, m2] := by rw [hOtO]
      _ = !![-m1, 0; 0, m2] := by rw [Matrix.one_mul]
  · simp [O_nni, div_pow, hs1_sq, hs12_sq]

public theorem tm1_cobimaximal_pmns_sum_rules_and_tbm_boundary :
    (∀ psi : ℝ,
      (U_cobi psi).conjTranspose * U_cobi psi = 1 ∧
      cobi_mod_sq psi 0 0 = 2 / 3 ∧
      cobi_mod_sq psi 0 2 = (1 / 3 : ℝ) * Real.sin psi ^ 2 ∧
      cobi_mod_sq psi 0 1 = 1 / 3 - cobi_mod_sq psi 0 2 ∧
      (∀ j : Fin 3, cobi_mod_sq psi 1 j = cobi_mod_sq psi 2 j) ∧
      cobi_mod_sq psi 1 2 / (1 - cobi_mod_sq psi 0 2) = 1 / 2 ∧
      ((U_cobi psi 0 0 * U_cobi psi 1 1 * star (U_cobi psi 0 1) * star (U_cobi psi 1 0)).im) ^ 2 =
        (1 / 18 : ℝ) * cobi_mod_sq psi 0 2 * (1 - 3 * cobi_mod_sq psi 0 2)) ∧
    (∀ s13_sq : ℝ, 0 < s13_sq → s13_sq < 1 / 3 →
      (1 - 3 * s13_sq) / (3 * (1 - s13_sq)) < 1 / 3 ∧
      1 / 3 < 1 / (3 * (1 - s13_sq))) ∧
    ((cobi_mod_sq 0 0 2 = 0 ∧ cobi_mod_sq 0 0 1 = 1 / 3) ∧
      ∀ s13_sq : ℝ, (0.021 : ℝ) < s13_sq → s13_sq < (0.023 : ℝ) →
        (0.317 : ℝ) < (1 - 3 * s13_sq) / (3 * (1 - s13_sq)) ∧
        (1 - 3 * s13_sq) / (3 * (1 - s13_sq)) < (0.320 : ℝ)) := by
  have hs2_pos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
  have hs3_pos : 0 < Real.sqrt 3 := Real.sqrt_pos.mpr (by norm_num)
  have hs2 : Real.sqrt 2 ^ 2 = 2 := Real.sq_sqrt (by norm_num)
  have hs3 : Real.sqrt 3 ^ 2 = 3 := Real.sq_sqrt (by norm_num)
  have hs3_4 : Real.sqrt 3 ^ 4 = 9 := by
    calc Real.sqrt 3 ^ 4 = (Real.sqrt 3 ^ 2) ^ 2 := by ring
      _ = 9 := by rw [hs3]; norm_num
  have hstar : ∀ a b : ℝ,
      star ((a : ℂ) + Complex.I * (b : ℂ)) = (a : ℂ) - Complex.I * (b : ℂ) := by
    intro a b
    simp [Complex.conj_ofReal]
    ring
  refine ⟨?_, ?_, ?_⟩
  · intro psi
    have hsin_sq : Real.sin psi ^ 2 = 1 - Real.cos psi ^ 2 := by
      linarith [Real.sin_sq_add_cos_sq psi]
    have hsin_4 : Real.sin psi ^ 4 = (1 - Real.cos psi ^ 2) ^ 2 := by
      calc Real.sin psi ^ 4 = (Real.sin psi ^ 2) ^ 2 := by ring
        _ = (1 - Real.cos psi ^ 2) ^ 2 := by rw [hsin_sq]
    have hre_sin : (Complex.sin (psi : ℂ)).re = Real.sin psi := by
      rw [← Complex.ofReal_sin, Complex.ofReal_re]
    have hre_cos : (Complex.cos (psi : ℂ)).re = Real.cos psi := by
      rw [← Complex.ofReal_cos, Complex.ofReal_re]
    have hunit : (U_cobi psi).conjTranspose * U_cobi psi = 1 := by
      ext i j
      fin_cases i <;> fin_cases j <;>
        (apply Complex.ext <;>
          simp [U_cobi, cobi_re, cobi_im, hstar, Matrix.mul_apply, Matrix.conjTranspose_apply,
            Fin.sum_univ_three, Complex.add_re, Complex.add_im, Complex.sub_re, Complex.sub_im,
            Complex.mul_re, Complex.mul_im, Complex.I_re, Complex.I_im, hre_sin, hre_cos] <;>
          field_simp [hs2_pos.ne', hs3_pos.ne'] <;>
          first | (ring; done) | (simp only [hs3_4, hs2, hs3, hsin_sq]; ring))
    have hm00 : cobi_mod_sq psi 0 0 = 2 / 3 := by
      simp [cobi_mod_sq, cobi_re, cobi_im]
      field_simp [hs2_pos.ne', hs3_pos.ne']
      ring_nf; rw [hs2, hs3]; ring
    have hm02 : cobi_mod_sq psi 0 2 = (1 / 3 : ℝ) * Real.sin psi ^ 2 := by
      simp [cobi_mod_sq, cobi_re, cobi_im, div_pow, hs3]
      ring
    have hm01 : cobi_mod_sq psi 0 1 = 1 / 3 - cobi_mod_sq psi 0 2 := by
      rw [hm02]
      simp [cobi_mod_sq, cobi_re, cobi_im, div_pow, hs3]
      linarith [hsin_sq]
    have hrefl : ∀ j : Fin 3, cobi_mod_sq psi 1 j = cobi_mod_sq psi 2 j := by
      intro j
      fin_cases j <;> simp [cobi_mod_sq, cobi_re, cobi_im]
    have hs23 : cobi_mod_sq psi 1 2 / (1 - cobi_mod_sq psi 0 2) = 1 / 2 := by
      have hden_ne : 1 - (3 : ℝ)⁻¹ * Real.sin psi ^ 2 ≠ 0 := by
        have hle : Real.sin psi ^ 2 ≤ 1 := Real.sin_sq_le_one psi
        linarith
      rw [hm02]
      simp [cobi_mod_sq, cobi_re, cobi_im, div_pow, hs2, hs3]
      rw [div_eq_iff hden_ne]
      linarith [hsin_sq]
    have hjcp :
        ((U_cobi psi 0 0 * U_cobi psi 1 1 * star (U_cobi psi 0 1) * star (U_cobi psi 1 0)).im) ^ 2 =
          (1 / 18 : ℝ) * cobi_mod_sq psi 0 2 * (1 - 3 * cobi_mod_sq psi 0 2) := by
      rw [hm02]
      simp [U_cobi, cobi_re, cobi_im, Complex.add_re, Complex.add_im,
        Complex.mul_re, Complex.mul_im, Complex.I_re, Complex.I_im, hre_sin, hre_cos]
      field_simp [hs2_pos.ne', hs3_pos.ne']
      ring_nf
      rw [hs2, hs3, hsin_4, hsin_sq]
      ring
    exact ⟨hunit, hm00, hm02, hm01, hrefl, hs23, hjcp⟩
  · intro s13_sq hpos hlt
    have hden : 0 < 3 * (1 - s13_sq) := by linarith
    constructor
    · rw [div_lt_iff₀ hden]
      linarith
    · rw [lt_div_iff₀ hden]
      linarith
  · refine ⟨⟨?_, ?_⟩, ?_⟩
    · simp [cobi_mod_sq, cobi_re, cobi_im]
    · simp [cobi_mod_sq, cobi_re, cobi_im, hs3]
    · intro s13_sq hlo hhi
      have hden : 0 < 3 * (1 - s13_sq) := by linarith
      constructor
      · rw [lt_div_iff₀ hden]
        linarith
      · rw [div_lt_iff₀ hden]
        linarith

public theorem sm_higgs_anomalous_dimension_sign_and_rg_overshoot :
    (∀ yt g2 gy : ℝ, (9 / 4 : ℝ) * g2 ^ 2 + (3 / 4 : ℝ) * gy ^ 2 < 3 * yt ^ 2 →
      0 < (3 * yt ^ 2 - (9 / 4 : ℝ) * g2 ^ 2 - (3 / 4 : ℝ) * gy ^ 2) / (16 * Real.pi ^ 2) ∧
      0 < (3 * yt ^ 2) / (16 * Real.pi ^ 2)) ∧
    (let gamma_sm :=
      (3 * (0.939 : ℝ) ^ 2 - (9 / 4 : ℝ) * (0.652 : ℝ) ^ 2 - (3 / 4 : ℝ) * (0.357 : ℝ) ^ 2) /
        (16 * Real.pi ^ 2)
     (0.01 : ℝ) < gamma_sm ∧ (0.0044 : ℝ) < 2.65 * gamma_sm ∧ (0.026 : ℝ) < 2.65 * gamma_sm) ∧
    (∀ S : ℝ, 2 ≤ S → 1 < oplus_k 1 S S ∧ 0 < 1 / S ^ 2 ∧ 1 / S ^ 2 < 1) := by
  have hpi_pos : 0 < Real.pi := Real.pi_pos
  have hpi_lt : Real.pi < 3.15 := Real.pi_lt_d2
  refine ⟨?_, ?_, ?_⟩
  · intro yt g2 gy hdom
    have hnum_pos : 0 < 3 * yt ^ 2 - (9 / 4 : ℝ) * g2 ^ 2 - (3 / 4 : ℝ) * gy ^ 2 := by linarith
    have hyt_pos : 0 < 3 * yt ^ 2 := by nlinarith [sq_nonneg g2, sq_nonneg gy]
    exact ⟨div_pos hnum_pos (by positivity), div_pos hyt_pos (by positivity)⟩
  · dsimp only
    have hden_lt : 16 * Real.pi ^ 2 < (16 * (3.15 : ℝ) ^ 2) := by nlinarith
    have hnum_pos :
        0 < 3 * (0.939 : ℝ) ^ 2 - (9 / 4 : ℝ) * (0.652 : ℝ) ^ 2 - (3 / 4 : ℝ) * (0.357 : ℝ) ^ 2 := by
      norm_num
    have hdiv :
        (3 * (0.939 : ℝ) ^ 2 - (9 / 4 : ℝ) * (0.652 : ℝ) ^ 2 - (3 / 4 : ℝ) * (0.357 : ℝ) ^ 2) /
          (16 * (3.15 : ℝ) ^ 2) <
        (3 * (0.939 : ℝ) ^ 2 - (9 / 4 : ℝ) * (0.652 : ℝ) ^ 2 - (3 / 4 : ℝ) * (0.357 : ℝ) ^ 2) /
          (16 * Real.pi ^ 2) :=
      div_lt_div_of_pos_left hnum_pos (by positivity) hden_lt
    have hnum_bound :
        (0.01 : ℝ) <
          (3 * (0.939 : ℝ) ^ 2 - (9 / 4 : ℝ) * (0.652 : ℝ) ^ 2 - (3 / 4 : ℝ) * (0.357 : ℝ) ^ 2) /
            (16 * (3.15 : ℝ) ^ 2) := by
      norm_num
    refine ⟨by linarith, by linarith, by linarith⟩
  · intro S hS
    unfold oplus_k
    have hS2_gt1 : (1 : ℝ) < S ^ 2 := by nlinarith
    refine ⟨by nlinarith, by positivity, ?_⟩
    rw [div_lt_one (by positivity)]
    exact hS2_gt1

#print axioms sm_chiral_hypercharge_anomaly_uniqueness
#print axioms majorana_seesaw_charge_quantization_and_bl_drift
#print axioms canonical_hypercharge_normalization_and_24_split
#print axioms s3_quark_ckm_identity_and_weinberg_nni_rotation
#print axioms tm1_cobimaximal_pmns_sum_rules_and_tbm_boundary
#print axioms sm_higgs_anomalous_dimension_sign_and_rg_overshoot
