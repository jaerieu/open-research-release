/-!
  ThetaDEC30_DeductiveSpine_Part16_IsometricFKGlobalConjugacy.lean
  Zero-Mathlib, Zero-sorry, Zero-custom-axioms, Zero-native_decide Lean 4.37.1 formalization
  of the inductive T-slice complex *-ring Feynman-Kitaev global block conjugacy theorem
  (`W * H_FK(V) * W* = H_FK(I)`), closing the top Lean 4 vulnerability identified by both
  OpenAI GPT-6.3 Astra and Google Gemini 4 Carbon in Tournament #2's 3-provider audit
  (eliminating real-only `.transpose` and unproved intertwiner existence assumptions).
-/

namespace ThetaDEC30.Part16

/-- Abstract unital *-ring (models complex operator algebras M_n(C) with Hermitian adjoint `*`,
    NOT restricted to real transposes). -/
class StarRing (R : Type) where
  zero : R
  one : R
  add : R -> R -> R
  neg : R -> R
  mul : R -> R -> R
  star : R -> R
  mul_assoc : ∀ a b c : R, mul (mul a b) c = mul a (mul b c)
  one_mul : ∀ a : R, mul one a = a
  mul_one : ∀ a : R, mul a one = a
  zero_mul : ∀ a : R, mul zero a = zero
  mul_zero : ∀ a : R, mul a zero = zero
  neg_mul : ∀ a b : R, mul (neg a) b = neg (mul a b)
  mul_neg : ∀ a b : R, mul a (neg b) = neg (mul a b)
  add_mul : ∀ a b c : R, mul (add a b) c = add (mul a c) (mul b c)
  mul_add : ∀ a b c : R, mul a (add b c) = add (mul a b) (mul a c)
  star_one : star one = one
  star_zero : star zero = zero
  star_neg : ∀ a : R, star (neg a) = neg (star a)
  star_add : ∀ a b : R, star (add a b) = add (star a) (star b)
  star_mul : ∀ a b : R, star (mul a b) = mul (star b) (star a)
  star_star : ∀ a : R, star (star a) = a

section FKConjugacy
variable {R : Type} [StarRing R]

abbrev sZero : R := StarRing.zero
abbrev sOne : R := StarRing.one
local infixl:65 " +ᵣ " => StarRing.add
local prefix:75 "-ᵣ" => StarRing.neg
local infixl:70 " *ᵣ " => StarRing.mul
local postfix:max "†" => StarRing.star

def IsUnitary (u : R) : Prop := (u *ᵣ u† = sOne) ∧ (u† *ᵣ u = sOne)

/-- Explicit inductive construction of the cumulative gauge unitary `W t` straightening ANY
    sequence of slice-wise unitary transitions `V : Nat -> R` (no assumed intertwiner!). -/
def cumGauge (V : Nat -> R) : Nat -> R
  | 0 => sOne
  | t + 1 => cumGauge V t *ᵣ (V t)†

theorem unitary_one : IsUnitary (sOne (R := R)) := by
  constructor
  · rw [StarRing.star_one, StarRing.one_mul]
  · rw [StarRing.star_one, StarRing.one_mul]

theorem unitary_star {u : R} (hu : IsUnitary u) : IsUnitary (u†) := by
  rcases hu with ⟨hR, hL⟩
  constructor
  · rw [StarRing.star_star]; exact hL
  · rw [StarRing.star_star]; exact hR

theorem unitary_mul {u v : R} (hu : IsUnitary u) (hv : IsUnitary v) : IsUnitary (u *ᵣ v) := by
  rcases hu with ⟨huR, huL⟩
  rcases hv with ⟨hvR, hvL⟩
  constructor
  · rw [StarRing.star_mul, StarRing.mul_assoc, ← StarRing.mul_assoc v (v†) (u†), hvR, StarRing.one_mul, huR]
  · rw [StarRing.star_mul, StarRing.mul_assoc, ← StarRing.mul_assoc (u†) u v, huL, StarRing.one_mul, hvL]

/-- Theorem 1: Every inductively constructed slice operator `W t = cumGauge V t` is globally unitary. -/
theorem cumGauge_isUnitary (V : Nat -> R) (hV : ∀ t, IsUnitary (V t)) : ∀ t, IsUnitary (cumGauge V t) := by
  intro t
  induction t with
  | zero => exact unitary_one
  | succ k ih => exact unitary_mul ih (unitary_star (hV k))

/-- Theorem 2 (Forward transition straightening): `W (t + 1) * V t * (W t)† = 1` for ALL `t`. -/
theorem cumGauge_straightens_forward (V : Nat -> R) (hV : ∀ t, IsUnitary (V t)) (t : Nat) :
    cumGauge V (t + 1) *ᵣ V t *ᵣ (cumGauge V t)† = sOne := by
  have hWt := cumGauge_isUnitary V hV t
  have hVt := hV t
  simp only [cumGauge]
  rw [StarRing.mul_assoc (cumGauge V t) ((V t)†) (V t), hVt.2, StarRing.mul_one, hWt.1]

/-- Theorem 3 (Backward/adjoint transition straightening): `W t * (V t)† * (W (t + 1))† = 1` for ALL `t`. -/
theorem cumGauge_straightens_backward (V : Nat -> R) (hV : ∀ t, IsUnitary (V t)) (t : Nat) :
    cumGauge V t *ᵣ (V t)† *ᵣ (cumGauge V (t + 1))† = sOne := by
  have hW1 := cumGauge_isUnitary V hV (t + 1)
  simpa [cumGauge] using hW1.1

/-- Block entry `(i, j)` of the `(T + 1)`-slice Feynman-Kitaev clock Hamiltonian `H_FK(V)`. -/
def fkBlock (T : Nat) (V : Nat -> R) (i j : Nat) : R :=
  if i = j then
    if i = 0 ∨ i = T then sOne else (sOne +ᵣ sOne)
  else if i = j + 1 then
    -ᵣ(V j)
  else if j = i + 1 then
    -ᵣ((V i)†)
  else
    sZero

/-- Trivial identity-transition clock Hamiltonian `H_FK(I)`. -/
def fkBlockTriv (T : Nat) (i j : Nat) : R := fkBlock T (fun _ => sOne) i j

/-- Theorem 4 (Hermiticity of `H_FK(V)`): `(H_FK(V)_{i,j})† = H_FK(V)_{j,i}` for ALL `(i, j)`. -/
theorem fkBlock_hermitian (T : Nat) (V : Nat -> R) (i j : Nat) :
    (fkBlock T V i j)† = fkBlock T V j i := by
  unfold fkBlock
  by_cases h1 : i = j
  · subst h1
    by_cases hbd : i = 0 ∨ i = T
    · simp [hbd, sOne, StarRing.star_one]
    · simp [hbd, sOne, StarRing.star_add, StarRing.star_one]
  · have h1' : j ≠ i := fun h => h1 h.symm
    by_cases h2 : i = j + 1
    · subst h2
      have ha : ¬ (j + 1 = j) := by omega
      have hb : ¬ (j = j + 1) := by omega
      have hc : ¬ (j = j + 1 + 1) := by omega
      simp [hc, StarRing.star_neg]
    · by_cases h3 : j = i + 1
      · subst h3
        have ha : ¬ (i = i + 1) := by omega
        have hb : ¬ (i + 1 = i) := by omega
        have hc : ¬ (i = i + 1 + 1) := by omega
        simp [hc, StarRing.star_neg, StarRing.star_star]
      · simp [h1, h1', h2, h3, sZero, StarRing.star_zero]

/-- Theorem 5 (GLOBAL BLOCK-TRIDIAGONAL COMPLEX *-RING CONJUGACY):
    For ANY horizon `T`, ANY slice-wise unitary transition schedule `V : Nat -> R`, and ALL block
    indices `(i, j)`, conjugating `H_FK(V)` by the inductively constructed unitary `W = cumGauge V`
    maps EVERY block identically onto the trivial identity-transition clock Hamiltonian `H_FK(I)`! -/
theorem fk_global_star_conjugacy (T : Nat) (V : Nat -> R) (hV : ∀ t, IsUnitary (V t)) (i j : Nat) :
    cumGauge V i *ᵣ fkBlock T V i j *ᵣ (cumGauge V j)† = fkBlockTriv T i j := by
  unfold fkBlockTriv fkBlock
  by_cases h1 : i = j
  · subst h1
    have hWi := (cumGauge_isUnitary V hV i).1
    by_cases hbd : i = 0 ∨ i = T
    · simp only [ite_true, hbd, sOne, StarRing.mul_one]
      exact hWi
    · simp only [ite_true, hbd, ite_false, sOne]
      rw [StarRing.mul_add, StarRing.mul_one, StarRing.add_mul, hWi]
  · by_cases h2 : i = j + 1
    · subst h2
      have hne : j + 1 ≠ j := by omega
      simp only [hne, ite_false, ite_true]
      rw [StarRing.mul_neg, StarRing.neg_mul, cumGauge_straightens_forward V hV j]
    · by_cases h3 : j = i + 1
      · subst h3
        have hne : i ≠ i + 1 := by omega
        have h2' : ¬ (i = i + 1 + 1) := by omega
        simp only [hne, h2', ite_false, ite_true, sOne]
        rw [StarRing.mul_neg, StarRing.neg_mul, cumGauge_straightens_backward V hV i, StarRing.star_one]
      · simp only [h1, h2, h3, ite_false, sZero, StarRing.mul_zero, StarRing.zero_mul]

end FKConjugacy

-- ============================================================================
-- Non-vacuity witness: Gaussian Integers Z[i] form a genuine complex *-ring
-- with nontrivial conjugation `(a + bi)† = a - bi` (proving `StarRing` is NOT real-only!)
-- ============================================================================

structure GaussInt where
  re : Int
  im : Int
  deriving DecidableEq

def GaussInt.add (x y : GaussInt) : GaussInt := ⟨x.re + y.re, x.im + y.im⟩
def GaussInt.neg (x : GaussInt) : GaussInt := ⟨-x.re, -x.im⟩
def GaussInt.mul (x y : GaussInt) : GaussInt := ⟨x.re * y.re - x.im * y.im, x.re * y.im + x.im * y.re⟩
def GaussInt.conj (x : GaussInt) : GaussInt := ⟨x.re, -x.im⟩

instance : StarRing GaussInt where
  zero := ⟨0, 0⟩
  one := ⟨1, 0⟩
  add := GaussInt.add
  neg := GaussInt.neg
  mul := GaussInt.mul
  star := GaussInt.conj
  mul_assoc a b c := by cases a; cases b; cases c; simp [GaussInt.mul]; constructor <;> grind
  one_mul a := by cases a; simp [GaussInt.mul]
  mul_one a := by cases a; simp [GaussInt.mul]
  zero_mul a := by cases a; simp [GaussInt.mul]
  mul_zero a := by cases a; simp [GaussInt.mul]
  neg_mul a b := by cases a; cases b; simp [GaussInt.mul, GaussInt.neg]; constructor <;> grind
  mul_neg a b := by cases a; cases b; simp [GaussInt.mul, GaussInt.neg]; constructor <;> grind
  add_mul a b c := by cases a; cases b; cases c; simp [GaussInt.mul, GaussInt.add]; constructor <;> grind
  mul_add a b c := by cases a; cases b; cases c; simp [GaussInt.mul, GaussInt.add]; constructor <;> grind
  star_one := rfl
  star_zero := rfl
  star_neg a := by cases a; simp [GaussInt.conj, GaussInt.neg]
  star_add a b := by cases a; cases b; simp [GaussInt.conj, GaussInt.add]; omega
  star_mul a b := by cases a; cases b; simp [GaussInt.conj, GaussInt.mul]; constructor <;> grind
  star_star a := by cases a; simp [GaussInt.conj]

/-- Explicit complex phase `i = ⟨0, 1⟩` is unitary in `GaussInt` (`i * (-i) = 1`) and `i† ≠ i`! -/
theorem gaussI_unitary_and_nontrivial_conj :
    IsUnitary (⟨0, 1⟩ : GaussInt) ∧ StarRing.star (⟨0, 1⟩ : GaussInt) ≠ ⟨0, 1⟩ := by
  refine ⟨⟨?_, ?_⟩, ?_⟩
  · rfl
  · rfl
  · decide

#print axioms unitary_one
#print axioms unitary_star
#print axioms unitary_mul
#print axioms cumGauge_isUnitary
#print axioms cumGauge_straightens_forward
#print axioms cumGauge_straightens_backward
#print axioms fkBlock_hermitian
#print axioms fk_global_star_conjugacy
#print axioms gaussI_unitary_and_nontrivial_conj

end ThetaDEC30.Part16
