"""The claim checker: wrong answers are caught, honest ones survive, growth is fitted."""
import pytest

from nplab import cdcl, dpll, walksat
from nplab.research.attack import (
    attack,
    cdcl_candidate,
    counting_candidate,
    reproduce,
    run_instance,
)
from nplab.research.barriers import BARRIERS, COMMON_ERRORS, questions, review
from nplab.research.hard import generate
from nplab.research.scaling import extrapolate, fit_scaling


def always_sat(clauses):
    return {1: True}


def always_unsat(clauses):
    return None


def crashes(clauses):
    raise ZeroDivisionError("boom")


def wrong_type(clauses):
    return "not a model"


def test_a_candidate_that_always_claims_sat_is_refuted_on_the_first_instance():
    report = attack(always_sat, families=["pigeonhole"], seeds=(0,), stop_on_failure=True)
    assert report.verdict == "refuted"
    worst = report.smallest_failure
    assert worst is not None
    assert "does not satisfy" in worst.error
    assert "reproduce with" in report.summary()


def test_a_candidate_that_always_claims_unsat_is_caught_by_the_planted_family():
    report = attack(always_unsat, families=["planted-3sat"], seeds=(0,), stop_on_failure=True)
    assert report.verdict == "refuted"
    assert "satisfiable by construction" in report.smallest_failure.error


def test_a_crashing_candidate_is_reported_rather_than_propagated():
    trial = run_instance(crashes, generate("pigeonhole", 2, 0))
    assert not trial.ok and "ZeroDivisionError" in trial.error


def test_a_candidate_returning_the_wrong_type_is_rejected():
    trial = run_instance(wrong_type, generate("planted-3sat", 10, 0))
    assert not trial.ok and "expected a dict model" in trial.error


def test_cross_checking_catches_a_wrong_unsat_on_an_unknown_instance():
    instance = generate("random-3sat", 20, 0)  # satisfiable, but not by construction
    assert cdcl(instance.clauses) is not None
    trial = run_instance(always_unsat, instance)
    assert not trial.ok and "CDCL found" in trial.error
    assert run_instance(always_unsat, instance, cross_check=False).ok


def test_a_complete_solver_survives_every_answer_check():
    report = attack(cdcl, name="cdcl", families=["pigeonhole", "planted-3sat", "ordering"],
                    seeds=(0,), max_size=6)
    assert report.failures == []
    assert report.verdict in {"exponential", "survives"}
    assert "cdcl" in report.summary()


def test_the_fit_calls_pigeonhole_exponential_and_two_sat_polynomial():
    report = attack(dpll, families=["pigeonhole"], seeds=(0,), max_size=7)
    php = report.families[0]
    assert php.fit is not None and php.fit.verdict == "exponential"
    control = attack(cdcl_candidate, families=["random-2sat"], seeds=(0, 1), max_size=160)
    assert control.families[0].fit is not None
    assert control.families[0].fit.verdict in {"polynomial", "inconclusive"}
    assert control.families[0].failures == []


def test_cdcl_reports_deterministic_work_and_php_still_looks_exponential():
    report = attack(cdcl_candidate, name="cdcl", families=["pigeonhole"], seeds=(0,),
                    max_size=7)
    assert report.work_unit == "steps"
    assert report.failures == []
    assert report.families[0].fit is not None
    assert report.families[0].fit.verdict == "exponential"
    again = attack(cdcl_candidate, name="cdcl", families=["pigeonhole"], seeds=(0,),
                   max_size=7)
    assert [t.work for t in report.families[0].trials] == \
           [t.work for t in again.families[0].trials]


def test_deterministic_work_counting_replaces_timings():
    counted = counting_candidate(dpll)
    report = attack(counted, families=["pigeonhole"], seeds=(0,), max_size=6)
    assert report.work_unit == "steps"
    assert all(t.work >= 1 for fam in report.families for t in fam.trials)


def test_an_incomplete_solver_is_not_called_wrong_for_giving_up():
    """WalkSAT answering None is honest: it never claims UNSAT. The checker only
    catches wrong answers, so it passes the unsatisfiable families."""
    report = attack(walksat, families=["pigeonhole"], seeds=(0,), max_size=4)
    assert report.failures == []


def test_a_timeout_is_reported_as_a_failure():
    slow = generate("pigeonhole", 2, 0)
    trial = run_instance(cdcl, slow, timeout=0.0)
    assert not trial.ok and "over the" in trial.error


def test_attack_rejects_unknown_families():
    with pytest.raises(ValueError, match="unknown family"):
        attack(cdcl, families=["nope"])


def test_reproduce_round_trips_through_dimacs():
    from nplab import loads_dimacs_cnf
    text = reproduce("pigeonhole", 3, 0)
    assert loads_dimacs_cnf(text) == generate("pigeonhole", 3, 0).clauses


def test_a_candidate_may_report_its_own_work():
    def with_work(clauses):
        return cdcl(clauses), 42.0

    trial = run_instance(with_work, generate("pigeonhole", 2, 0))
    assert trial.ok and trial.work == 42.0
    bad = run_instance(lambda c: (1, 2, 3), generate("pigeonhole", 2, 0))
    assert not bad.ok and "(model, work)" in bad.error


def test_scaling_tells_a_square_from_a_doubling():
    poly = fit_scaling([10, 20, 30, 40], [100, 400, 900, 1600])
    assert poly.verdict == "polynomial"
    assert 1.9 < poly.poly_exponent < 2.1
    exp = fit_scaling([10, 20, 30, 40], [2 ** 10, 2 ** 20, 2 ** 30, 2 ** 40])
    assert exp.verdict == "exponential"
    assert 0.99 < exp.exp_rate < 1.01
    assert exp.doubling_size == pytest.approx(1.0, abs=0.05)
    assert "doubles" in exp.summary()
    predicted = extrapolate(exp, 60)
    assert predicted["exponential"] > predicted["polynomial"]


def test_scaling_needs_three_distinct_sizes():
    with pytest.raises(ValueError):
        fit_scaling([10, 10, 10], [1, 2, 3])
    with pytest.raises(ValueError):
        fit_scaling([10, 20], [1, 2])


def test_scaling_says_inconclusive_when_the_two_fits_are_close():
    fit = fit_scaling([10, 20, 30], [10, 100, 1100], margin=1000.0)
    assert fit.verdict == "inconclusive"
    assert fit.doubling_size is not None


def test_the_barrier_checklist_blocks_a_natural_relativizing_sketch():
    answers = {q.key: not q.bad_answer for _, q in questions()}
    assert review(answers).verdict == "not blocked by the known barriers"
    answers.update(simulation_only=True, property_constructive=True, property_large=True)
    blocked = review(answers)
    assert blocked.verdict == "blocked"
    assert blocked.blocked_by == ["relativization", "natural proofs"]
    assert "Razborov" not in blocked.summary()  # findings explain, they do not cite


def test_the_checklist_separates_outright_errors_from_barriers():
    answers = {q.key: not q.bad_answer for _, q in questions()}
    answers["pseudo_polynomial"] = True
    result = review(answers)
    assert result.verdict == "likely wrong"
    assert [f.question.key for f in result.errors] == ["pseudo_polynomial"]
    assert "pseudo-polynomial" in result.summary()


def test_an_unanswered_checklist_is_incomplete_and_rejects_unknown_keys():
    assert review({}).verdict == "incomplete"
    assert len(review({}).unanswered) == len(questions())
    with pytest.raises(KeyError):
        review({"no_such_question": True})


def test_every_barrier_and_error_is_documented():
    assert [b.name for b in BARRIERS] == ["relativization", "natural proofs", "algebrization"]
    for barrier in BARRIERS:
        assert barrier.statement and barrier.escape and barrier.questions
        assert 1970 < barrier.year < 2030
    for question in COMMON_ERRORS:
        assert question.question.endswith("?") and question.finding
