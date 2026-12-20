"""Run the research bench end to end and fail if any claim in it breaks.

This is the backtest for `nplab.research`, and it runs in CI:

* every hard family with a known answer is checked against the complete solver;
* np-lab's own solvers are run through the claim checker, which has to find no
  wrong answers and has to call the pigeonhole family exponential;
* exact circuit complexities are cross-checked between the SAT encoding and an
  independent breadth-first search;
* every resolution refutation it builds is checked step by step.

Exits non-zero on the first failure, with the instance that caused it.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nplab import cdcl, check_sat
from nplab.families import pigeonhole
from nplab.research import (
    FAMILIES,
    all_complexities,
    attack,
    cdcl_candidate,
    check_refutation,
    generate,
    majority_tt,
    min_refutation_width,
    minimize,
    parity_tt,
    shannon_lower_bound,
    treelike_refutation,
)

FAILURES: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        FAILURES.append(message)
        print(f"  FAIL {message}")


def known_answers(quick: bool) -> None:
    print("known answers, against the complete solver")
    sizes = 2 if quick else 3
    for name, family in FAMILIES.items():
        for size in family.sizes[:sizes]:
            instance = generate(name, size, 0)
            if instance.expected is None:
                continue
            model = cdcl(instance.clauses)
            check((model is not None) is instance.expected,
                  f"{name} size {size}: solver disagrees with the known answer")
            if model is not None:
                check(check_sat(instance.clauses, model),
                      f"{name} size {size}: returned model does not satisfy the formula")
        print(f"  {name:<14} ok")


def claim_checking(quick: bool) -> None:
    print("claim checking, np-lab's own solvers")
    families = ["pigeonhole", "ordering", "planted-3sat"]
    report = attack(cdcl_candidate, name="cdcl", families=families, seeds=(0,),
                    max_size=6 if quick else 7)
    check(report.failures == [], f"cdcl was refuted: {[t.error for t in report.failures]}")
    php = next(f for f in report.families if f.family == "pigeonhole")
    check(php.fit is not None and php.fit.verdict == "exponential",
          "the pigeonhole fit no longer looks exponential")
    print(f"  verdict {report.verdict}, work in {report.work_unit}")
    for fam in report.families:
        if fam.fit:
            print(f"  {fam.family:<14} {fam.verdict:<12} "
                  f"n^{fam.fit.poly_exponent:.2f} or 2^({fam.fit.exp_rate:.3f} n)")


def circuit_complexity(quick: bool) -> None:
    print("exact circuit complexity, two independent searches")
    n, max_size = (2, 3) if quick else (3, 3)
    bfs = all_complexities(n, max_size)
    for tt in range(1 << (1 << n)):
        result = minimize(tt, n, max_size)
        check(result.size == bfs.get(tt),
              f"n={n} truth table {tt:#x}: SAT says {result.size}, search says {bfs.get(tt)}")
        if result.circuit is not None:
            check(result.circuit.truth_table() == tt,
                  f"n={n} truth table {tt:#x}: the returned circuit computes something else")
    print(f"  all {1 << (1 << n)} functions of {n} inputs agree")
    check(minimize(parity_tt(3), 3).size == 2, "parity on 3 inputs should need 2 gates")
    check(minimize(majority_tt(3), 3).size == 4, "majority on 3 inputs should need 4 gates")
    bounds = [shannon_lower_bound(k) for k in range(2, 11)]
    check(bounds == sorted(bounds), "the counting bound should not decrease")
    print(f"  counting bound at n=10: some function needs at least {bounds[-1]} gates")


def resolution(quick: bool) -> None:
    print("resolution refutations, every step checked")
    top = 4 if quick else 5
    sizes = []
    for holes in range(1, top + 1):
        formula = pigeonhole(holes)
        proof = treelike_refutation(formula)
        check(proof is not None, f"pigeonhole {holes}: no refutation found")
        if proof is not None:
            check_refutation(formula, proof.proof)
            sizes.append(proof.size)
        if holes <= 3:  # the width-w closure outgrows the search budget past this
            width = min_refutation_width(formula, 6)
            check(width == holes, f"pigeonhole {holes}: width is {width}, expected {holes}")
    check(sizes == sorted(sizes), "tree-like proof sizes should grow with the instance")
    print(f"  tree sizes {sizes}")
    check(treelike_refutation([[1, 2], [-1, 2]]) is None,
          "a satisfiable formula must not get a refutation")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="smaller sizes, for CI")
    args = ap.parse_args(argv)
    started = time.perf_counter()
    for step in (known_answers, claim_checking, circuit_complexity, resolution):
        step(args.quick)
        print()
    elapsed = time.perf_counter() - started
    if FAILURES:
        print(f"{len(FAILURES)} failure(s) in {elapsed:.1f}s")
        return 1
    print(f"every check passed in {elapsed:.1f}s. None of this proves anything about P vs NP.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
