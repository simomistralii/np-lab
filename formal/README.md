# The statement, in Lean 4

`P` and `NP` written down precisely, with the little that is provable about
them proved, and the open part left open and labelled.

```bash
cd formal
lake build          # a few seconds, no dependencies
```

| File | Holds |
|---|---|
| [`NPLab/Basic.lean`](NPLab/Basic.lean) | words, languages, polynomial bounds and their monotonicity |
| [`NPLab/Classes.lean`](NPLab/Classes.lean) | an abstract machine model, `InP`, `InNP`, NP-hardness, `PEqNP`, `PNeNP` |
| [`NPLab/Statement.lean`](NPLab/Statement.lean) | CNF and `Satisfiable` in Lean, Cook–Levin as a statement, `TheQuestion` |

Three things are proved:

- `inP_imp_inNP`: everything decidable in polynomial time is verifiable in
  polynomial time. This is the easy half, and the only half anyone can prove.
- `not_both`: `PEqNP` and `PNeNP` are exclusive.
- `pEqNP_of_complete_inP`: one polynomial-time algorithm for an NP-complete
  language collapses the classes, given closure of P under the reductions used.
  The closure is an explicit hypothesis, not an axiom hidden in a definition.

Three things are stated and **not** proved: `CookLevin`, `PEqNP` and `PNeNP`.
The build uses no `sorry`, so nothing here pretends to more than that: run
`#print axioms NPLab.inP_imp_inNP` to see that the proved part rests on
Lean's own axioms alone.

The machine model is a parameter rather than a fixed Turing machine, so every
assumption a statement rests on is written in the `Model` structure where you
can read it: a step-bounded run, answers that survive extra steps, a pairing of
input with certificate, and a way to ignore a certificate. Mathlib's
`Turing.TM2ComputableInPolyTime` is the concrete alternative; it brings a large
dependency and, for the statements here, the same content.
