/-!
  ZeroEqTheta/C16ExteriorLiftScaffold.lean
  Pure Lean 4 (0 sorry, 0 custom axioms): Deductive exterior-algebra (wedge 2-form) scaffold
  for W3 (C16/C32 Exterior Lift & Relational Clock) formal intake.
-/
namespace ZeroEqTheta.C16ExteriorLift

/-- Explicit 2-blade (exterior wedge) coordinate of two vectors over Int: (u ∧ v)_{i,j} = u_i v_j - u_j v_i. -/
def wedge2 {n : Nat} (u v : Fin n -> Int) (i j : Fin n) : Int :=
  u i * v j - u j * v i

/-- Fundamental Grassmann alternating identity: u ∧ u = 0 everywhere. -/
theorem wedge2_self_zero {n : Nat} (u : Fin n -> Int) (i j : Fin n) :
    wedge2 u u i j = 0 := by
  unfold wedge2
  rw [Int.mul_comm (u j) (u i)]
  exact Int.sub_self (u i * u j)

/-- Antisymmetry: v ∧ u = -(u ∧ v). -/
theorem wedge2_antisymm {n : Nat} (u v : Fin n -> Int) (i j : Fin n) :
    wedge2 v u i j = - wedge2 u v i j := by
  unfold wedge2
  rw [Int.neg_sub, Int.mul_comm (v i) (u j), Int.mul_comm (v j) (u i)]

/-- Diagonal entries of every 2-blade vanish identically: (u ∧ v)_{i,i} = 0. -/
theorem wedge2_diag_zero {n : Nat} (u v : Fin n -> Int) (i : Fin n) :
    wedge2 u v i i = 0 := by
  unfold wedge2
  exact Int.sub_self (u i * v i)

/-- Bilinear scalar scaling on left factor: (c • u) ∧ v = c * (u ∧ v). -/
theorem wedge2_smul_left {n : Nat} (c : Int) (u v : Fin n -> Int) (i j : Fin n) :
    wedge2 (fun k => c * u k) v i j = c * wedge2 u v i j := by
  unfold wedge2
  rw [Int.mul_assoc, Int.mul_assoc, ← Int.mul_sub]

/-- Rank-1 collapse obstruction: if v = c • u (collinear / rank-1), then u ∧ v = 0 identically! -/
theorem wedge2_collinear_zero {n : Nat} (c : Int) (u : Fin n -> Int) (i j : Fin n) :
    wedge2 u (fun k => c * u k) i j = 0 := by
  rw [wedge2_antisymm, wedge2_smul_left, wedge2_self_zero, Int.mul_zero, Int.neg_zero]

/-- Exact skew-symmetric index symmetry: (u ∧ v)_{j,i} = -(u ∧ v)_{i,j}. -/
theorem wedge2_swap_idx {n : Nat} (u v : Fin n -> Int) (i j : Fin n) :
    wedge2 u v j i = - wedge2 u v i j := by
  unfold wedge2
  rw [Int.neg_sub]

/-- Pure algebraic helper: (x - y) * (z - w) = x*z - x*w - y*z + y*w over Int. -/
private theorem mul_sub_sub (x y z w : Int) :
    (x - y) * (z - w) = x * z - x * w - y * z + y * w := by
  rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
  omega

/-- Plücker 3-term Grassmann quadratic relation for every simple 2-blade u ∧ v:
    w_{ij} w_{kl} - w_{ik} w_{jl} + w_{il} w_{jk} = 0. -/
theorem plucker_identity {n : Nat} (u v : Fin n -> Int) (i j k l : Fin n) :
    wedge2 u v i j * wedge2 u v k l
    - wedge2 u v i k * wedge2 u v j l
    + wedge2 u v i l * wedge2 u v j k = 0 := by
  unfold wedge2
  let a := u i; let b := u j; let c := u k; let d := u l
  let p := v i; let q := v j; let r := v k; let s := v l
  change (a * q - b * p) * (c * s - d * r) - (a * r - c * p) * (b * s - d * q) + (a * s - d * p) * (b * r - c * q) = 0
  rw [mul_sub_sub, mul_sub_sub, mul_sub_sub]
  have c1 : (a * q) * (c * s) = (a * s) * (c * q) := by ac_rfl
  have c2 : (a * q) * (d * r) = (a * r) * (d * q) := by ac_rfl
  have c3 : (b * p) * (c * s) = (c * p) * (b * s) := by ac_rfl
  have c4 : (b * p) * (d * r) = (d * p) * (b * r) := by ac_rfl
  have c5 : (a * r) * (b * s) = (a * s) * (b * r) := by ac_rfl
  have c6 : (c * p) * (d * q) = (d * p) * (c * q) := by ac_rfl
  omega

/-- Exact binomial 2-blade counts for exterior lifts Λ²(R^n): n=4->6, n=16->120, n=32->496. -/
def ext2Dim (n : Nat) : Nat := n * (n - 1) / 2

theorem ext2Dim_4  : ext2Dim 4  = 6   := rfl
theorem ext2Dim_16 : ext2Dim 16 = 120 := rfl
theorem ext2Dim_32 : ext2Dim 32 = 496 := rfl

/-- Strict monotone exterior-lift capacity jump: 6 < 120 < 496. -/
theorem ext2Dim_chain : ext2Dim 4 < ext2Dim 16 ∧ ext2Dim 16 < ext2Dim 32 := by
  decide

#print axioms plucker_identity
#print axioms wedge2_collinear_zero

end ZeroEqTheta.C16ExteriorLift
