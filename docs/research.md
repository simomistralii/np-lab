# The research bench

`nplab.research` is for attacking P vs NP rather than illustrating it. It does
four things: it generates instances whose answers are known, it checks a
candidate algorithm's answers and growth against them, it computes quantities a
lower-bound proof would have to bound, and it holds a proof sketch up against
the barriers that have killed every attempt so far.

It proves nothing about P vs NP, and it cannot: the question is about all
instances and every experiment is finite. What it does is make a wrong claim
fail fast and in a reproducible way, which is the part most attempts skip.

```bash
nplab research families      # what is on the bench
nplab research barriers      # the checklist a proof sketch has to answer
nplab research attack --solver cdcl --family pigeonhole --max-size 7
nplab research minimize --function majority --n 3
nplab research reproduce tseitin 12 --seed 1 > hard.cnf
nplab research refute hard.cnf
```

## 1. Hard instances with known answers

`nplab.research.hard` generates seven families. Four have answers that follow
from the construction, so a wrong answer is caught without trusting any solver;
the other three are there as controls or because they are standard hard cases.

| Family | Answer | Why it is on the bench |
|---|---|---|
| `random-3sat` | unknown | uniform random 3-SAT at the threshold ratio 4.26, where instances are hardest for every known algorithm |
| `planted-3sat` | SAT | satisfiable by construction: catches an algorithm that answers UNSAT too readily |
| `pigeonhole` | UNSAT | n+1 pigeons in n holes. Resolution proofs are exponentially long (Haken, 1985), so DPLL and CDCL are too |
| `tseitin` | UNSAT | parity constraints on a random 3-regular graph with odd total charge. Exponential for resolution (Urquhart, 1987), easy for Gaussian elimination: a good test of whether a candidate is doing algebra or search |
| `ordering` | UNSAT | every finite order has a least element. Polynomial-size resolution proofs, but wide ones, so width-bounded methods struggle |
| `factoring` | SAT or UNSAT | a multiplier circuit for p * q = N, satisfiable exactly when N has a non-trivial factorisation. The answer comes from primality testing, not from a SAT solver |
| `random-2sat` | unknown | the control: 2-SAT is in P, so an honest algorithm has to look polynomial here |

```python
from nplab.research import generate
instance = generate("tseitin", 12, seed=1)
instance.expected      # False: unsatisfiable by a parity argument
instance.n_vars        # 18
```

Everything is deterministic in the seed, so an instance that breaks something
can be regenerated anywhere with `nplab research reproduce`.

## 2. Checking a candidate

Hand `attack` a function from a CNF to a model or `None`:

```python
from nplab.research import attack

def my_algorithm(clauses):
    ...  # return {var: bool} or None

report = attack(my_algorithm, name="my algorithm")
print(report.summary())
```

Every answer is checked three ways: a claimed model is evaluated against the
formula, an answer that contradicts a family's known answer is a failure, and an
UNSAT answer on an instance with no known answer is cross-checked against
np-lab's complete CDCL. A candidate that crashes gets a failed trial rather
than taking the run down with it.

The work at each size is fitted against both growth models
(`nplab.research.scaling`), and the report names the smallest instance that
broke the claim, with the command to reproduce it:

```console
$ nplab research attack --solver cdcl --family pigeonhole --max-size 7 --seeds 1
candidate: cdcl
verdict: exponential

  pigeonhole     sizes 2-7       exponential
                  work ~ 2^(2.277 n) in steps
```

Timings are noisy, so a candidate can report its own deterministic work by
returning `(model, work)`. `cdcl_candidate` does that for np-lab's own solver,
counting decisions and conflicts, which makes repeated runs identical.

Three verdicts are possible. **refuted**: some answer was wrong, and the report
has the instance. **exponential**: every answer held up, but the work grows
exponentially on at least one family. **survives**: every answer held up and no
family looks exponential, which is where a real candidate would be interesting
and is still not a proof.

## 3. Quantities a proof would have to bound

**Circuit complexity.** P != NP follows from showing that some problem in NP
needs super-polynomial circuits. `nplab.research.circuits` computes the *exact*
circuit complexity of small functions over the full binary basis, by asking a
SAT solver for a circuit of size 0, 1, 2, ... in turn; each "no" is an UNSAT
verdict from a complete solver, so it is a proof that no smaller circuit exists.

```console
$ nplab research minimize --function majority --n 3
function: majority on 3 inputs (truth table 0xe8)
exact circuit complexity over the full binary basis: 4 gates
  gate 3: nor(node 0, node 2)
  gate 4: op1101(node 1, node 3)
  gate 5: nand(node 0, node 2)
  gate 6: nand(node 4, node 5)
counting says some 3-input function needs at least 2 gates
```

The search is cross-checked against an independent breadth-first search over
sets of computed signals, and the two agree on every function of two and three
inputs (`benchmarks/research_benchmark.py`). The gap this exposes is the whole
problem: counting shows that almost every function needs about 2^n / n gates,
and the best lower bound known for an explicit function in NP is around 3.1n
(Li and Yang, 2022).

**Proof complexity.** NP = coNP would mean short proofs of unsatisfiability in
some proof system, and P = NP implies NP = coNP, so lower bounds on proof size
are the other road to the same question.
`nplab.research.proof_complexity` checks resolution proofs step by step,
searches for refutations of bounded width, and builds tree-like refutations
from a DPLL search tree:

```console
$ nplab research reproduce pigeonhole 4 > php.cnf
$ nplab research refute php.cnf
tree-like resolution refutation: 269 steps, 309 leaves
checked: every step resolves two earlier clauses and the last clause is empty
$ nplab research refute php.cnf --width 6
smallest refutation width: 4
```

Width matters because of Ben-Sasson and Wigderson (2001): short refutations can
be made narrow, so a formula with no narrow refutation has no short one. The
width search is a saturation, so it has a clause and work budget and says when
it gives up rather than hanging.

## 4. The barriers

`nplab research barriers` prints the questions a proof sketch has to answer,
and `nplab.research.barriers.review` takes the answers and reports which
barriers the sketch is still behind. [docs/barriers.md](barriers.md) explains
each one and what escaping it would take.

```python
from nplab.research import review
report = review({"simulation_only": True, "property_constructive": True, ...})
report.verdict    # "blocked"
report.blocked_by # ["relativization", "natural proofs"]
```

## 5. The statement, in Lean

[`formal/`](../formal) writes P and NP down in Lean 4 with no dependencies, and
proves the part that is provable: P is contained in NP, the two answers are
exclusive, and one polynomial-time algorithm for an NP-complete language would
collapse the classes. Cook-Levin, `PEqNP` and `PNeNP` are stated and not
proved, which is the honest state of the art.

## What would actually count

A claim of P = NP needs a polynomial-time algorithm for one NP-complete problem
*with a proof of its bound*. Running clean on this bench is necessary, not
sufficient: it rules out the usual errors, nothing more.

A claim of P != NP needs a super-polynomial lower bound that is at once
non-relativizing, non-naturalizing and non-algebrizing. One argument is known
to thread all three (Williams, NEXP not in ACC^0, 2011), which is the measure of
how narrow the opening is. [docs/known-results.md](known-results.md) maps what
is actually known.
