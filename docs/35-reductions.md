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
