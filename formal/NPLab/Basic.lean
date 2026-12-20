/-
Words, languages and polynomial bounds.

Everything here is plain Lean 4 with no dependencies, so the whole development
compiles in seconds and cannot drift when Mathlib changes.
-/

namespace NPLab

/-- An input is a finite string of bits. -/
abbrev Word := List Bool

/-- A language is a decidable set of words, given by its indicator function. -/
abbrev Language := Word → Bool

/-- A polynomial bound `coeff * (n + 1) ^ deg`.

`n + 1` rather than `n` so that the bound is positive at `n = 0`, which saves a
side condition in every statement below. Every polynomial with natural
coefficients is dominated by one of this shape, so nothing is lost. -/
structure PolyBound where
  coeff : Nat
  deg : Nat
  deriving Repr, DecidableEq

namespace PolyBound

/-- The value of the bound at input length `n`. -/
def eval (p : PolyBound) (n : Nat) : Nat := p.coeff * (n + 1) ^ p.deg

/-- The constant bound `0`. -/
def zero : PolyBound := ⟨0, 0⟩

@[simp] theorem eval_zero (n : Nat) : zero.eval n = 0 := by
  simp [eval, zero]

/-- Polynomial bounds are monotone in the input length. -/
theorem eval_mono (p : PolyBound) {m n : Nat} (h : m ≤ n) : p.eval m ≤ p.eval n :=
  Nat.mul_le_mul (Nat.le_refl p.coeff)
    (Nat.pow_le_pow_left (Nat.succ_le_succ h) p.deg)

end PolyBound

end NPLab
