/-!
  ZeroEqTheta/RelationalClockInvariant.lean
  Pure Lean 4 (0 sorry, 0 custom axioms): Relational-clock reparametrization invariance,
  monotone clock gauge-equivalence, and exact ordering/ratio invariants for W3 & W4 intake.
-/
namespace ZeroEqTheta.RelationalClock

/-- A discrete relational clock gauge transformation is a strictly increasing map τ : Nat → Nat. -/
structure ClockGauge where
  reparam : Nat -> Nat
  strictMono : ∀ {a b : Nat}, a < b -> reparam a < reparam b

/-- Identity clock gauge. -/
def ClockGauge.id : ClockGauge where
  reparam := fun n => n
  strictMono := fun h => h

/-- Composition of two clock gauges preserves strict monotonicity (monoid closure). -/
def ClockGauge.comp (g f : ClockGauge) : ClockGauge where
  reparam := fun n => g.reparam (f.reparam n)
  strictMono := fun h => g.strictMono (f.strictMono h)

/-- Every clock gauge is injective (no two distinct relational ticks can collide). -/
theorem ClockGauge.injective (g : ClockGauge) {a b : Nat}
    (h : g.reparam a = g.reparam b) : a = b := by
  match Nat.lt_trichotomy a b with
  | Or.inl hlt => exact False.elim (Nat.ne_of_lt (g.strictMono hlt) h)
  | Or.inr (Or.inl heq) => exact heq
  | Or.inr (Or.inr hgt) => exact False.elim (Nat.ne_of_gt (g.strictMono hgt) h)

/-- Every clock gauge preserves AND reflects strict causal ordering: g(a) < g(b) ↔ a < b. -/
theorem ClockGauge.lt_iff (g : ClockGauge) (a b : Nat) :
    g.reparam a < g.reparam b ↔ a < b := by
  constructor
  · intro hlt
    match Nat.lt_trichotomy a b with
    | Or.inl h => exact h
    | Or.inr (Or.inl heq) =>
      rw [heq] at hlt
      exact False.elim (Nat.lt_irrefl _ hlt)
    | Or.inr (Or.inr hgt) =>
      exact False.elim (Nat.lt_asymm hlt (g.strictMono hgt))
  · exact g.strictMono

/-- Every clock gauge satisfies g(n) ≥ n (no infinite backward compression in discrete relational time). -/
theorem ClockGauge.le_self (g : ClockGauge) : ∀ n : Nat, n ≤ g.reparam n := by
  intro n
  induction n with
  | zero => exact Nat.zero_le _
  | succ k ih =>
    have hstep : g.reparam k < g.reparam (k + 1) := g.strictMono (Nat.lt_succ_self k)
    omega

/-- Gauge-transformed relational observable along a trajectory X : Nat → α: (g* X)(t) = X(g(t)). -/
def pullback {α : Type} (g : ClockGauge) (X : Nat -> α) : Nat -> α :=
  fun t => X (g.reparam t)

/-- Functoriality of clock pullback: (g ∘ f)* X = f* (g* X). -/
theorem pullback_comp {α : Type} (g f : ClockGauge) (X : Nat -> α) :
    pullback (ClockGauge.comp g f) X = pullback f (pullback g X) := rfl

/-- Gauge invariance of relational ordering along two observables (O, C): if C is strictly
    monotone and O agrees with a function Φ of C, then (g* O)(t) = Φ((g* C)(t)) for EVERY clock gauge g! -/
theorem relational_law_gauge_invariant {α β : Type}
    (C : Nat -> α) (O : Nat -> β) (Φ : α -> β)
    (hlaw : ∀ t, O t = Φ (C t)) (g : ClockGauge) (t : Nat) :
    pullback g O t = Φ (pullback g C t) :=
  hlaw (g.reparam t)

/-- Difference-ratio invariance: for any affine-invariant observable ratio ΔO/ΔC = c (written
    division-free over Int as O(b) - O(a) = c * (C(b) - C(a))), the constant rate c is
    identically preserved under EVERY relational clock gauge reparametrization g! -/
theorem relational_rate_gauge_invariant
    (C O : Nat -> Int) (c : Int)
    (hrate : ∀ a b, O b - O a = c * (C b - C a))
    (g : ClockGauge) (a b : Nat) :
    pullback g O b - pullback g O a = c * (pullback g C b - pullback g C a) :=
  hrate (g.reparam a) (g.reparam b)

/-- Converse no-hidden-external-clock theorem: any observable that is strictly invariant under
    ALL ClockGauge reparametrizations (∀ g, pullback g F = F) MUST be constant! -/
theorem gauge_invariant_state_is_constant {α : Type} (F : Nat -> α)
    (hinv : ∀ (g : ClockGauge) (t : Nat), pullback g F t = F t) (n : Nat) :
    F n = F 0 := by
  let shiftN : ClockGauge := { reparam := fun k => k + n, strictMono := fun h => Nat.add_lt_add_right h n }
  have h := hinv shiftN 0
  simpa [pullback, shiftN] using h

#print axioms ClockGauge.lt_iff
#print axioms relational_rate_gauge_invariant
#print axioms gauge_invariant_state_is_constant

end ZeroEqTheta.RelationalClock
