# Reductions in np-lab

`nplab.reductions` implements the classic polynomial-time reductions between
NP-complete problems, with tests that verify the answer is preserved on real
instances. A reduction from A to B is a polynomial-time transformation of
instances such that the answer for A can be read off the answer for B. This is
the machinery behind NP-completeness: if any NP-complete problem had a
polynomial algorithm, every problem in NP would, and P would equal NP.

## Vertex cover <-> independent set

The simplest pair. For a graph G = (V, E):

> C is a vertex cover of G if and only if V \ C is an independent set of G.

A cover touches every edge; removing it leaves only vertices with no edge
between them. So G has a vertex cover of size at most k iff it has an
independent set of size at least n - k.

```python
from nplab import vertex_cover_complement, independent_set_complement, cover_iff_independent
indep = vertex_cover_complement(n, edges, cover)   # V \ C
cover = independent_set_complement(n, edges, indep)  # V \ I
assert cover_iff_independent(n, edges, cover)
```

`tests/test_reductions.py` checks the equivalence on hundreds of random
graphs, including the identity min-cover-size + max-independent-set-size = n.

## 3-SAT -> independent set

The classic reduction. Given a 3-CNF formula with m clauses, build a graph
with one vertex per literal occurrence (3m vertices):

- **triangle edges**: the three occurrences of one clause are all connected,
  so an independent set picks at most one literal per clause;
- **conflict edges**: an occurrence of x and an occurrence of NOT x are
  connected, so an independent set never picks contradictory literals.

Then: the formula is satisfiable iff the graph has an independent set of
size m. A satisfying assignment gives an independent set (pick one true
literal per clause); an independent set of size m gives a partial assignment
that satisfies every clause, and unassigned variables can be set arbitrarily.

```python
from nplab import sat3_to_independent_set, max_independent_set, brute_force_sat
gn, edges, k = sat3_to_independent_set(clauses)
assert (len(max_independent_set(gn, edges)) >= k) == (brute_force_sat(clauses) is not None)
```

The test suite checks exactly this equivalence against brute force SAT on
random 3-CNFs.

## What this does and does not show

The reductions run in polynomial time and preserve answers exactly, on every
tested instance. What they do not do is make anything faster overall: solving
the reduced independent-set instance is still exponential in the worst case.
That is the whole point of NP-completeness, and it is not a proof about
P vs NP in either direction.

## Any CNF to 3-SAT: `sat_to_3sat`

3-SAT is the form most theory is stated in, and most reductions start there, so
an arbitrary CNF has to be rewritten with exactly three literals per clause
first. Short clauses repeat a literal, which changes nothing:

```
[a]        ->  [a, a, a]
[a, b]     ->  [a, a, b]
```

Long clauses are cut with fresh variables, one per cut, each carrying "the rest
of this clause is still unsatisfied" forward:

```
[a, b, c, d]  ->  [a, b, y], [-y, c, d]
```

If `a` or `b` holds, set `y` false and the second clause is satisfied by `-y`.
If neither holds, `y` must be true, which forces `c` or `d`. So the result is
satisfiable exactly when the input is, and a model restricted to the original
variables satisfies the original formula. The blow-up is linear: a clause of
width w becomes w - 2 clauses.

```python
from nplab import dpll, sat_to_3sat

sat_to_3sat([[1, 2, 3, 4]])      # [[1, 2, 5], [-5, 3, 4]]
dpll(sat_to_3sat([[1], [-1]]))   # None: still unsatisfiable
```

The empty clause has no three-literal form, so it raises rather than being
quietly rewritten into something satisfiable.

## 3-SAT to subset sum: `sat3_to_subset_sum`

The reduction that moves the question from logic to arithmetic (Sipser,
Theorem 7.56). Numbers are written in base 10 with one digit per variable and
one per clause.

- Variable x_i contributes two numbers: t_i for true and f_i for false. Each has
  a 1 in digit i, and in each clause digit the number of times that literal
  appears in the clause.
- Each clause contributes two slack numbers with a 1 in its own digit.
- The target has 1 in every variable digit and 3 in every clause digit.

A 1 in each variable digit forces exactly one of t_i and f_i, which is the
assignment. A 3 in a clause digit needs at least one literal number, because the
two slack numbers only add 2, which is exactly the clause being satisfied. No
column can carry: at most five numbers have a non-zero digit in any column and
the base is 10.

```python
from nplab import sat3_to_subset_sum, subset_sum_meet_in_middle

numbers, target, pairs = sat3_to_subset_sum([[1, 2, 3]])
target                                   # 1113
subset_sum_meet_in_middle(numbers, target) is not None   # True: satisfiable
```

`pairs[i - 1]` gives the indices of t_i and f_i, so a subset that sums to the
target maps straight back to the satisfying assignment. `tests/test_reductions.py`
does that round trip on random formulas and checks the recovered assignment
against the original clauses.
