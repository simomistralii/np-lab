"""A research bench for attacking P vs NP.

Four tools, each answering a different part of "is this claim any good?":

* :mod:`~nplab.research.hard` generates instance families with known answers or
  known hardness, so a wrong answer is caught without trusting a solver.
* :mod:`~nplab.research.attack` runs a candidate algorithm over those families,
  checks every answer and fits its growth.
* :mod:`~nplab.research.scaling` does the fitting: polynomial against
  exponential, with the residuals shown.
* :mod:`~nplab.research.barriers` is the checklist a proof sketch has to answer:
  relativization, natural proofs, algebrization, and the errors that sink most
  attempts.
* :mod:`~nplab.research.circuits` computes exact circuit complexity of small
  functions, which is the quantity a P != NP proof would have to bound.
* :mod:`~nplab.research.proof_complexity` checks resolution proofs and searches
  for narrow refutations, the other road to the same question.

None of it proves anything about P vs NP. It is a bench: it refutes claims
quickly, and it shows exactly where a surviving claim would have to do its work.
"""
from .attack import (
    AttackReport,
    FamilyReport,
    Trial,
    attack,
    cdcl_candidate,
    counting_candidate,
    reproduce,
    run_instance,
)
from .barriers import BARRIERS, COMMON_ERRORS, Barrier, Question, Review, questions, review
from .circuits import (
    Circuit,
    MinimizationResult,
    all_complexities,
    and_tt,
    find_circuit,
    input_tts,
    majority_tt,
    minimize,
    parity_tt,
    shannon_lower_bound,
    to_cnf,
    truth_table,
)
from .hard import FAMILIES, Family, Instance, generate
from .proof_complexity import (
    TreeRefutation,
    check_refutation,
    min_refutation_width,
    proof_width,
    refute_bounded_width,
    treelike_refutation,
)
from .scaling import ScalingFit, extrapolate, fit_scaling

__all__ = [
    "BARRIERS",
    "COMMON_ERRORS",
    "FAMILIES",
    "AttackReport",
    "Barrier",
    "Circuit",
    "Family",
    "FamilyReport",
    "Instance",
    "MinimizationResult",
    "Question",
    "Review",
    "ScalingFit",
    "TreeRefutation",
    "Trial",
    "all_complexities",
    "and_tt",
    "attack",
    "cdcl_candidate",
    "check_refutation",
    "counting_candidate",
    "extrapolate",
    "find_circuit",
    "fit_scaling",
    "generate",
    "input_tts",
    "majority_tt",
    "min_refutation_width",
    "minimize",
    "parity_tt",
    "proof_width",
    "questions",
    "refute_bounded_width",
    "reproduce",
    "review",
    "run_instance",
    "shannon_lower_bound",
    "to_cnf",
    "treelike_refutation",
    "truth_table",
]
