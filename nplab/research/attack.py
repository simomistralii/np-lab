"""The claim checker: put a candidate SAT algorithm through the hard families.

Someone with an idea for a polynomial-time algorithm for an NP-complete
problem needs two things to be true at once: the algorithm has to be *correct*
on every instance, and its work has to grow *polynomially*. Almost every
claimed proof dies on one of the two, usually quietly and on a small instance.

This module makes that failure loud. Hand :func:`attack` a function that takes
a CNF and returns a satisfying assignment or ``None``, and it will:

* run it on every family in :mod:`nplab.research.hard`, at growing sizes;
* check every "SAT" answer against the formula, so a wrong model is caught
  without trusting anything;
* check every "UNSAT" answer against the families whose answer is known by
  construction, and against np-lab's complete CDCL where that is affordable;
* measure the work at each size and fit polynomial against exponential growth
  (:mod:`nplab.research.scaling`).

A clean run does not prove P = NP, and the report says so. A failed run is
much more informative: it hands back the smallest instance that broke the
claim, in DIMACS, so it can be reproduced in one line.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from ..cdcl import cdcl
from ..dimacs import dumps_dimacs_cnf
from ..sat import Assignment, Clauses, check_sat
from .hard import FAMILIES, Instance, generate
from .scaling import ScalingFit, fit_scaling

#: a candidate returns a model or None, and may also return (model, work)
Candidate = Callable[[Clauses], object]

CROSS_CHECK_VARS = 120  # above this, CDCL cross-checking is skipped as too slow


@dataclass
class Trial:
    """One run of the candidate on one instance."""

    instance: Instance
    answered_sat: bool
    work: float
    seconds: float
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


@dataclass
class FamilyReport:
    family: str
    trials: list[Trial]
    fit: ScalingFit | None
    fit_error: str | None = None

    @property
    def failures(self) -> list[Trial]:
        return [t for t in self.trials if not t.ok]

    @property
    def verdict(self) -> str:
        if self.failures:
            return "incorrect"
        return self.fit.verdict if self.fit else "inconclusive"


@dataclass
class AttackReport:
    """What the candidate did, family by family."""

    name: str
    families: list[FamilyReport] = field(default_factory=list)
    work_unit: str = "seconds"

    @property
    def failures(self) -> list[Trial]:
        return [t for fam in self.families for t in fam.failures]

    @property
    def smallest_failure(self) -> Trial | None:
        fails = self.failures
        if not fails:
            return None
        return min(fails, key=lambda t: (t.instance.n_vars, len(t.instance.clauses)))

    @property
    def verdict(self) -> str:
        """``"refuted"`` if any answer was wrong, ``"exponential"`` if every
        answer held up but some family grows exponentially, ``"survives"`` if
        every answer held up and no family looks exponential."""
        if self.failures:
            return "refuted"
        verdicts = {f.verdict for f in self.families}
        if "exponential" in verdicts:
            return "exponential"
        return "survives"

    def summary(self) -> str:
        head = f"candidate: {self.name}\nverdict: {self.verdict}"
        lines = [head, ""]
        for fam in self.families:
            sizes = f"{fam.trials[0].instance.size}-{fam.trials[-1].instance.size}" if fam.trials else "-"
            lines.append(f"  {fam.family:<14} sizes {sizes:<9} {fam.verdict}")
            if fam.fit and fam.fit.verdict == "polynomial":
                lines.append(f"{'':<18}work ~ n^{fam.fit.poly_exponent:.2f} in {self.work_unit}")
            elif fam.fit and fam.fit.verdict == "exponential":
                lines.append(f"{'':<18}work ~ 2^({fam.fit.exp_rate:.3f} n) in {self.work_unit}")
            elif fam.fit_error:
                lines.append(f"{'':<18}no fit: {fam.fit_error}")
        worst = self.smallest_failure
        if worst is not None:
            how = (f"  reproduce with: nplab research reproduce {worst.instance.family} "
                   f"{worst.instance.size} --seed {worst.instance.seed}")
            what = (f"  {worst.instance.family} size {worst.instance.size} "
                    f"seed {worst.instance.seed}: {worst.error}")
            lines += ["", "smallest counterexample:", what, how]
        if not self.failures:
            lines += ["", "Every answer checked out. That is not a proof of anything: the families",
                      "are finite, and a fit over a handful of sizes cannot tell n^20 from 2^n.",
                      "See docs/barriers.md for what a real proof would have to do."]
        return "\n".join(lines)


def _call(candidate: Candidate, clauses: Clauses) -> tuple[Assignment | None, float | None]:
    """Run the candidate and split off a reported work count if it gives one."""
    out = candidate(clauses)
    if isinstance(out, tuple):
        if len(out) != 2:
            raise TypeError("a candidate returning a tuple must return (model, work)")
        model, work = out
        return model, float(work)
    return out, None  # type: ignore[return-value]


def run_instance(candidate: Candidate, instance: Instance, *, cross_check: bool = True,
                 timeout: float | None = None) -> Trial:
    """Run the candidate on one instance and check its answer.

    The answer is wrong if a claimed model does not satisfy the formula, if it
    contradicts a known answer, or if it contradicts a complete solver on an
    instance small enough to settle (set ``cross_check=False`` to skip that)."""
    start = time.perf_counter()
    try:
        model, work = _call(candidate, instance.clauses)
    except Exception as exc:  # a crash is a result too, not a reason to stop the run
        return Trial(instance, False, 0.0, time.perf_counter() - start, f"the candidate raised {exc!r}")
    seconds = time.perf_counter() - start
    measured = seconds if work is None else work
    answered = model is not None

    if answered:
        if not isinstance(model, dict):
            return Trial(instance, True, measured, seconds,
                         f"expected a dict model or None, got {type(model).__name__}")
        if not check_sat(instance.clauses, model):
            return Trial(instance, True, measured, seconds,
                         "returned an assignment that does not satisfy the formula")
    if instance.expected is not None and answered != instance.expected:
        want = "satisfiable" if instance.expected else "unsatisfiable"
        return Trial(instance, answered, measured, seconds,
                     f"answered {'SAT' if answered else 'UNSAT'} but the instance is {want} by construction")
    if (not answered) and cross_check and instance.expected is None \
            and instance.n_vars <= CROSS_CHECK_VARS:
        truth = cdcl(instance.clauses)
        if truth is not None:
            return Trial(instance, False, measured, seconds,
                         "answered UNSAT, but CDCL found a satisfying assignment")
    if timeout is not None and seconds > timeout:
        return Trial(instance, answered, measured, seconds, f"took {seconds:.1f}s, over the {timeout:.1f}s limit")
    return Trial(instance, answered, measured, seconds)


def attack(candidate: Candidate, *, name: str | None = None,
           families: Sequence[str] | None = None, seeds: Sequence[int] = (0, 1, 2),
           max_seconds: float = 2.0, max_size: int | None = None,
           cross_check: bool = True, stop_on_failure: bool = False) -> AttackReport:
    """Run a candidate over the hard families and report.

    Sizes grow until one size takes longer than ``max_seconds`` in total, or past
    ``max_size`` when that is given, so a slow candidate is measured over a
    smaller range rather than hanging.
    Work is the candidate's own count when it returns ``(model, work)``, and
    wall-clock seconds otherwise; a deterministic count makes the fit far less
    noisy than timings do."""
    chosen = list(families or FAMILIES)
    for fam in chosen:
        if fam not in FAMILIES:
            raise ValueError(f"unknown family {fam!r}; choose from {', '.join(FAMILIES)}")
    label = name or str(getattr(candidate, "__name__", "candidate"))
    report = AttackReport(label)
    counts_own_work = False
    for fam_name in chosen:
        family = FAMILIES[fam_name]
        trials: list[Trial] = []
        for size in family.sizes:
            if max_size is not None and size > max_size:
                break
            spent = 0.0
            for seed in seeds:
                instance = generate(fam_name, size, seed)
                trial = run_instance(candidate, instance, cross_check=cross_check)
                trials.append(trial)
                spent += trial.seconds
                if trial.work != trial.seconds:
                    counts_own_work = True
                if not trial.ok and stop_on_failure:
                    break
            if (not trials[-1].ok and stop_on_failure) or spent > max_seconds:
                break
        sizes = sorted({t.instance.size for t in trials})
        work = [
            sum(t.work for t in trials if t.instance.size == s) / max(1, sum(1 for t in trials if t.instance.size == s))
            for s in sizes
        ]
        fit: ScalingFit | None = None
        fit_error: str | None = None
        try:
            fit = fit_scaling(sizes, work)
        except ValueError as exc:
            fit_error = str(exc)
        report.families.append(FamilyReport(fam_name, trials, fit, fit_error))
    report.work_unit = "steps" if counts_own_work else "seconds"
    return report


def reproduce(family: str, size: int, seed: int = 0) -> str:
    """The DIMACS text of one instance, so a failure can be replayed anywhere."""
    return dumps_dimacs_cnf(generate(family, size, seed).clauses)


def cdcl_candidate(clauses: Clauses) -> tuple[Assignment | None, float]:
    """np-lab's own CDCL as a candidate, reporting deterministic work.

    The work is the number of decisions plus conflicts, which is the standard
    way to count search effort: it is the same on every machine and on every
    run, so the scaling fit measures the search rather than the hardware."""
    result = cdcl(clauses, return_stats=True)
    assert isinstance(result, tuple)
    model, stats = result
    return model, float(stats["decisions"] + stats["conflicts"] + 1)


def counting_candidate(solver: Callable[[Clauses], Assignment | None]) -> Candidate:
    """Wrap a plain solver so its work is counted in traversals of the clause
    list rather than in seconds. This suits a solver that re-scans the formula
    as it searches, such as :func:`nplab.dpll`; a solver that copies the clauses
    into its own structures once, such as :func:`nplab.cdcl`, will report a
    constant, so use :func:`cdcl_candidate` for that one."""

    def wrapped(clauses: Clauses):
        visits = 0

        class Counting(list):
            def __iter__(self):
                nonlocal visits
                visits += 1
                return list.__iter__(self)

        model = solver(Counting(clauses))
        return model, max(1, visits)

    wrapped.__name__ = getattr(solver, "__name__", "solver")
    return wrapped
