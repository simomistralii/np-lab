# P vs NP, precisely

This page is the short, careful version. np-lab is a laboratory for this
question; it does not answer it.

## The classes

- **P** is the set of decision problems a deterministic computer can *solve*
  in polynomial time: the running time grows like n^k in the input size n, for
  some fixed k. Sorting, shortest paths, linear programming.
- **NP** is the set of decision problems where a "yes" answer comes with a
  *certificate* that can be *checked* in polynomial time. SAT: the certificate
  is an assignment; checking it means evaluating the formula once. TSP (as a
  decision problem: "is there a tour cheaper than K?"): the certificate is the
  tour.

Every problem in P is also in NP: if you can solve it fast, you can check a
certificate fast (just solve it). The open question is the converse: **does
every problem whose answers are easy to check also admit a fast solver?**
That is P =? NP, one of the Clay Millennium Problems (1M USD), open since 1971.

## NP-complete and NP-hard

- A problem is **NP-hard** if every problem in NP reduces to it in polynomial
  time: a fast solver for it would give a fast solver for all of NP.
- **NP-complete** = NP-hard and itself in NP. SAT was the first one
  (Cook-Levin theorem, 1971): any NP computation can be encoded as a formula.
  Karp then showed 21 more, including vertex cover, clique, Hamiltonian cycle,
  set cover and subset sum.

All NP-complete problems stand or fall together: a polynomial algorithm for
one implies P = NP. The `nplab.reductions` module implements the standard
directions (vertex cover <-> independent set, 3-SAT -> independent set) so you
can watch a reduction preserve the answer on real instances.

## Why none of the code here settles anything

- **Exponential solvers that work.** DPLL, Held-Karp, branch and bound solve
  real instances, sometimes big ones. Worst-case complexity is about *all*
  instances, so "fast in practice" says nothing about P vs NP.
- **Heuristics and approximations.** WalkSAT, 2-opt, greedy set cover, the
  2-approximation for vertex cover: these trade exactness for speed. An
  approximate or usually-right answer is not a polynomial *exact* algorithm.
- **Pseudo-polynomial DP.** The subset-sum and knapsack DPs run in O(n * T)
  where T is a *numeric value* in the input. The input length is log T bits,
  so O(n * T) is exponential in the input size. Subset sum stays NP-complete.
- **Learned models (`nplab.ml`).** A model that picks a solver or ranks edges
  is a heuristic. It does not change worst-case complexity, and a heuristic
  that is right 99% of the time is still not an algorithm in the
  complexity-theory sense.
- **Small instances.** Everything here is tiny on purpose. n = 20 cities is
  nothing; the question is what happens as n grows without bound.

## What a resolution would look like

- P = NP: a polynomial-time algorithm for one NP-complete problem (with a
  proof of the bound), which then applies to all of NP via reductions.
- P != NP: a proof that no polynomial algorithm can solve some NP-complete
  problem. This is the widely believed answer, and proving lower bounds like
  this is known to be extremely hard (see the relativization, natural proofs
  and algebrization barriers).

Until someone does one of those, the honest label on this repo stays:
**np-lab does not solve P vs NP.**

## Attacking it anyway

Three pages carry on from here:

- [research.md](research.md): the bench. Hard instance families with known
  answers, a claim checker that runs a candidate algorithm over them and fits
  its growth, exact circuit complexity, and checked resolution proofs.
- [barriers.md](barriers.md): relativization, natural proofs and algebrization,
  what each one rules out, and what escaping it would take.
- [known-results.md](known-results.md): what is settled, what is partial
  progress, and where each result stops.

The statement itself is written down in Lean 4 in [`formal/`](../formal), with
the provable part proved and the open part labelled as open.
