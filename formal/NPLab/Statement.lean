/-
SAT in Lean, and the statements this project does not prove.

The point of this file is to write the open question down precisely, next to
the things that *are* settled, so that a claimed proof has a target to hit.
-/
import NPLab.Classes

namespace NPLab

/-- A literal, DIMACS style: `3` is x₃, `-3` is ¬x₃, and `0` is not a literal.
This is the same convention the Python package uses. -/
abbrev Lit := Int

/-- A clause is a disjunction of literals. -/
abbrev Clause := List Lit

/-- A formula in conjunctive normal form. -/
abbrev CNF := List Clause

/-- Value of one literal under an assignment. -/
def litTrue (a : Nat → Bool) (l : Lit) : Bool :=
  if l > 0 then a l.toNat else !(a (-l).toNat)

/-- A clause holds when one of its literals does. -/
def clauseTrue (a : Nat → Bool) (c : Clause) : Bool := c.any (litTrue a)

/-- A formula holds when all of its clauses do. This mirrors `check_sat` in the
Python package. -/
def satisfies (a : Nat → Bool) (f : CNF) : Bool := f.all (clauseTrue a)

/-- A formula is satisfiable when some assignment satisfies it. -/
def Satisfiable (f : CNF) : Prop := ∃ a : Nat → Bool, satisfies a f = true

/-- The empty formula is satisfied by everything. -/
@[simp] theorem satisfies_nil (a : Nat → Bool) : satisfies a [] = true := by
  simp [satisfies]

/-- No assignment satisfies the empty clause. -/
@[simp] theorem clauseTrue_nil (a : Nat → Bool) : clauseTrue a [] = false := by
  simp [clauseTrue]

/-- A formula containing the empty clause is unsatisfiable: this is the base
case every resolution refutation drives towards. -/
theorem not_satisfiable_of_empty_clause (f : CNF) : ¬ Satisfiable ([] :: f) := by
  intro h
  obtain ⟨a, ha⟩ := h
  simp [satisfies] at ha

/-- Satisfiability is witnessed: exhibiting an assignment settles the "yes"
case, and checking it costs one pass over the formula. That asymmetry between
finding and checking is the whole of NP. -/
theorem satisfiable_of_witness {f : CNF} (a : Nat → Bool) (h : satisfies a f = true) :
    Satisfiable f := ⟨a, h⟩

/-- `sat` is the language of satisfiable formulas under the encoding `enc`. -/
def EncodesSAT (enc : CNF → Word) (sat : Language) : Prop :=
  ∀ f : CNF, sat (enc f) = true ↔ Satisfiable f

/-- **Cook–Levin** (Cook 1971, Levin 1973): SAT is NP-complete.

Stated, not proved. Proving it in Lean means building a polynomial-time
reduction from an arbitrary verifier's computation to a formula, which is a
substantial development; `nplab.research.circuits.to_cnf` is the executable
version of its central step, turning a circuit into an equisatisfiable CNF. -/
def CookLevin (M : Model) (PolyComputable : (Word → Word) → Prop)
    (enc : CNF → Word) (sat : Language) : Prop :=
  EncodesSAT enc sat ∧ NPComplete M PolyComputable sat

/-- **The open question.** One of these two holds, and nobody knows which.
`PEqNP` and `PNeNP` are defined in `NPLab.Classes`; `not_both` proves they
cannot both hold, which is as far as this development goes.

A proof of `PEqNP` would be a polynomial-time algorithm for one NP-complete
language, with a proof of its bound. A proof of `PNeNP` would be a
super-polynomial lower bound for one such language, and it would have to dodge
all three known barriers at once (see `docs/barriers.md`). This file contains
neither, and no part of this repository claims otherwise. -/
def TheQuestion (M : Model) : Prop := PEqNP M ∨ PNeNP M

/-- What is actually proved here: P is contained in NP, and the two answers are
exclusive. Anything beyond this is open. -/
theorem settled_part (M : Model) :
    (∀ L : Language, InP M L → InNP M L) ∧ (PEqNP M → ¬ PNeNP M) :=
  ⟨fun _ h => inP_imp_inNP M h, fun h => not_both M h⟩

end NPLab
