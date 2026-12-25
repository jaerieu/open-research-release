/-!
  Part 19 (`DEC-32` Positive Construction #3 — Axis C / Option 2 Precursor):
  Explicit Non-Additive Clifford Dirac–Yukawa Positive Witness in Exact KO-Dimension `6 mod 8`.

  Whereas Part 15A proved that ANY additive exterior lift `D = dΛ(K)` commutes with chirality
  grading `[D, γ] = 0` (forcing `D = 0` if `{D, γ} = 0`), this module constructs an explicit
  NON-ZERO finite Dirac–Yukawa operator `D` on `Λ^*(ℂ²) ≅ ℂ⁴` (`0 sorry`, `0 custom axioms`,
  exact `Int` matrices) satisfying ALL FOUR Connes Standard-Model KO-dimension `6 mod 8` axioms:
  1. `dirac_symmetric` & `dirac_nonzero`: `Dᵀ = D` and `D ≠ 0` (`y1 = 3, y2 = 1`).
  2. `strict_chirality_anticommutation`: `{D, γ} = D γ + γ D = 0` (explicitly bypassing Part 15A!).
  3. `ko6_real_structure`: `J² = +I`, `J D = +D J`, `J γ = -γ J` (`(ε, ε', ε'') = (+1, +1, -1)`).
  4. `nondegenerate_yukawa_mass_spectrum`: `D²` has strictly distinct non-zero mass-squared
     eigenvalues `16` (on `(1, 0, 0, 1)`) and `4` (on `(1, 0, 0, -1)`), proving genuine chiral
     Yukawa mass splitting inside a finite spectral triple!
-/

namespace ZeroEqTheta.Part19

abbrev Vec4 := Fin 4 → Int
abbrev Mat4 := Fin 4 → Fin 4 → Int

def matMul (A B : Mat4) (i j : Fin 4) : Int :=
  A i 0 * B 0 j + A i 1 * B 1 j + A i 2 * B 2 j + A i 3 * B 3 j

def matMulVec (A : Mat4) (v : Vec4) : Vec4 := fun i =>
  A i 0 * v 0 + A i 1 * v 1 + A i 2 * v 2 + A i 3 * v 3

def id4 : Mat4 | 0, 0 => 1 | 1, 1 => 1 | 2, 2 => 1 | 3, 3 => 1 | _, _ => 0

/-- Exterior parity / chirality grading `γ = diag(+1, -1, -1, +1)` on `Λ^0 ⊕ Λ^1 ⊕ Λ^2`. -/
def gamma : Mat4 | 0, 0 => 1 | 1, 1 => -1 | 2, 2 => -1 | 3, 3 => 1 | _, _ => 0

/-- Real structure `J` swapping even/odd partners `(0 ↔ 1, 2 ↔ 3)`. -/
def Jmat : Mat4 | 0, 1 => 1 | 1, 0 => 1 | 2, 3 => 1 | 3, 2 => 1 | _, _ => 0

/-- Non-additive Clifford Dirac–Yukawa operator `D(y1, y2)` coupling even `{0,3}` to odd `{1,2}`. -/
def Dmat (y1 y2 : Int) : Mat4
  | 0, 1 => y1 | 1, 0 => y1
  | 0, 2 => y2 | 2, 0 => y2
  | 1, 3 => y2 | 3, 1 => y2
  | 2, 3 => y1 | 3, 2 => y1
  | _, _ => 0

/-- Theorem 1: `D(3, 1)` is strictly non-zero and self-adjoint (`Dᵀ = D`). -/
theorem dirac_nonzero_and_symmetric :
    Dmat 3 1 0 1 ≠ 0 ∧ ∀ i j : Fin 4, Dmat 3 1 i j = Dmat 3 1 j i := by
  refine ⟨by decide, ?_⟩
  intro ⟨a, ha⟩ ⟨b, hb⟩
  match a, ha, b, hb with
  | 0, _, 0, _ | 0, _, 1, _ | 0, _, 2, _ | 0, _, 3, _
  | 1, _, 0, _ | 1, _, 1, _ | 1, _, 2, _ | 1, _, 3, _
  | 2, _, 0, _ | 2, _, 1, _ | 2, _, 2, _ | 2, _, 3, _
  | 3, _, 0, _ | 3, _, 1, _ | 3, _, 2, _ | 3, _, 3, _ => rfl

/-- Theorem 2 (Bypasses Part 15A Additive No-Go): `{D(3,1), γ} = 0` identically on `Fin 4 × Fin 4`. -/
theorem strict_chirality_anticommutation (i j : Fin 4) :
    matMul (Dmat 3 1) gamma i j + matMul gamma (Dmat 3 1) i j = 0 := by
  rcases i with ⟨a, ha⟩; rcases j with ⟨b, hb⟩
  match a, ha, b, hb with
  | 0, _, 0, _ | 0, _, 1, _ | 0, _, 2, _ | 0, _, 3, _
  | 1, _, 0, _ | 1, _, 1, _ | 1, _, 2, _ | 1, _, 3, _
  | 2, _, 0, _ | 2, _, 1, _ | 2, _, 2, _ | 2, _, 3, _
  | 3, _, 0, _ | 3, _, 1, _ | 3, _, 2, _ | 3, _, 3, _ => rfl

/-- Theorem 3 (Exact Connes Standard Model KO-Dimension `6 mod 8`):
    `J² = +I`, `J D = +D J`, and `J γ = -γ J` (`(ε, ε', ε'') = (+1, +1, -1)`). -/
theorem ko6_real_structure (i j : Fin 4) :
    matMul Jmat Jmat i j = id4 i j ∧
    matMul Jmat (Dmat 3 1) i j = matMul (Dmat 3 1) Jmat i j ∧
    matMul Jmat gamma i j + matMul gamma Jmat i j = 0 := by
  rcases i with ⟨a, ha⟩; rcases j with ⟨b, hb⟩
  match a, ha, b, hb with
  | 0, _, 0, _ | 0, _, 1, _ | 0, _, 2, _ | 0, _, 3, _
  | 1, _, 0, _ | 1, _, 1, _ | 1, _, 2, _ | 1, _, 3, _
  | 2, _, 0, _ | 2, _, 1, _ | 2, _, 2, _ | 2, _, 3, _
  | 3, _, 0, _ | 3, _, 1, _ | 3, _, 2, _ | 3, _, 3, _ => exact ⟨rfl, rfl, rfl⟩

/-- Explicit even-chirality mass eigenstates `v_heavy = (1,0,0,1)` (`m² = 16`) and `v_light = (1,0,0,-1)` (`m² = 4`). -/
def vHeavy : Vec4 | 0 => 1 | 1 => 0 | 2 => 0 | 3 => 1
def vLight : Vec4 | 0 => 1 | 1 => 0 | 2 => 0 | 3 => -1

/-- Theorem 4 (Non-Degenerate Chiral Yukawa Mass Splitting): `D² vHeavy = 16 vHeavy` and
    `D² vLight = 4 vLight` (`16 ≠ 4`, both strictly positive mass-squared eigenvalues!). -/
theorem nondegenerate_yukawa_mass_spectrum :
    (∀ i : Fin 4, matMulVec (matMul (Dmat 3 1) (Dmat 3 1)) vHeavy i = 16 * vHeavy i) ∧
    (∀ i : Fin 4, matMulVec (matMul (Dmat 3 1) (Dmat 3 1)) vLight i = 4 * vLight i) := by
  constructor
  · intro ⟨k, hk⟩; match k, hk with | 0, _ | 1, _ | 2, _ | 3, _ => rfl
  · intro ⟨k, hk⟩; match k, hk with | 0, _ | 1, _ | 2, _ | 3, _ => rfl

#print axioms dirac_nonzero_and_symmetric
#print axioms strict_chirality_anticommutation
#print axioms ko6_real_structure
#print axioms nondegenerate_yukawa_mass_spectrum

end ZeroEqTheta.Part19
