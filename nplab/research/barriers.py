"""The three barriers, as a checklist a proof sketch has to answer.

Fifty years of work on P vs NP produced three meta-theorems, each saying that a
whole *style* of argument cannot settle the question. They are the reason most
proof attempts can be refuted without reading the details: the technique is
known in advance not to be strong enough.

* **Relativization** (Baker, Gill and Solovay, 1975). There are oracles A and B
  with P^A = NP^A and P^B != NP^B. Any argument that stays true when every
  machine gets the same oracle therefore cannot decide P vs NP. Simulation and
  diagonalization arguments relativize, so they are out on their own.
* **Natural proofs** (Razborov and Rudich, 1994). A lower-bound argument is
  *natural* if the property of functions it uses is (a) constructive, decidable
  in time polynomial in the truth table, and (b) large, holding for a decent
  fraction of all functions. If strong pseudorandom generators exist, no natural
  property proves super-polynomial circuit lower bounds. Most combinatorial
  lower-bound techniques are natural, so they are out too.
* **Algebrization** (Aaronson and Wigderson, 2008). Arithmetization, the trick
  behind IP = PSPACE that got around relativization, has its own barrier:
  results provable with it hold relative to algebraic oracle extensions, and
  those admit both answers as well.

A proof has to be non-relativizing, non-naturalizing and non-algebrizing at the
same time. Williams' NEXP not in ACC^0 (2011) is the standard example of an
argument threading all three, which is also a measure of how narrow the opening
is.

Use :func:`review` on a sketch's own answers; it reports which barriers the
sketch has not escaped and what each one demands.
"""
from __future__ import annotations

from dataclasses import dataclass

Answers = dict[str, bool | None]


@dataclass(frozen=True)
class Question:
    key: str
    question: str
    #: the answer that keeps the sketch in trouble
    bad_answer: bool
    finding: str


@dataclass(frozen=True)
class Barrier:
    name: str
    year: int
    authors: str
    statement: str
    escape: str
    questions: tuple[Question, ...]


RELATIVIZATION = Barrier(
    name="relativization",
    year=1975,
    authors="Baker, Gill and Solovay",
    statement="There are oracles A, B with P^A = NP^A and P^B != NP^B, so no argument that "
              "survives giving every machine the same oracle can separate or collapse the classes.",
    escape="Use a step that breaks when the machines get an oracle: counting gates, the "
           "circuit's structure, a property of the formula itself.",
    questions=(
        Question("simulation_only", "Does the argument work only by simulating machines, "
                 "diagonalizing over them, or enumerating them?", True,
                 "Simulation and diagonalization relativize: the same proof would run verbatim with "
                 "any oracle, and oracles exist on both sides."),
        Question("uses_machine_internals", "Does any step inspect the circuit or the formula itself, "
                 "rather than treating the machine as a black box?", False,
                 "Nothing in the argument looks inside the computation, so it relativizes."),
    ),
)

NATURAL_PROOFS = Barrier(
    name="natural proofs",
    year=1994,
    authors="Razborov and Rudich",
    statement="If strong one-way functions exist, no property of Boolean functions that is both "
              "constructive (decidable in time polynomial in the 2^n-size truth table) and large "
              "(held by a 1/2^O(n) fraction of all functions) can prove super-polynomial circuit "
              "lower bounds.",
    escape="Make the property non-constructive or rare: use something specific to the hard "
           "function rather than something almost every function has.",
    questions=(
        Question("property_constructive", "Is the hardness property your proof uses decidable in "
                 "time polynomial in the size of the truth table?", True,
                 "The property is constructive, which is the first half of 'natural'."),
        Question("property_large", "Does a random Boolean function satisfy the property with "
                 "probability at least 1/2^O(n)?", True,
                 "The property is large, which is the second half of 'natural'. Constructive and "
                 "large together means the proof cannot give super-polynomial bounds unless strong "
                 "pseudorandom generators fail to exist."),
        Question("uses_specific_structure", "Does the proof use a property only the specific hard "
                 "function has (self-reducibility, completeness, an algebraic identity)?", False,
                 "Without something specific to the function, the property is likely to be the kind "
                 "a random function also has."),
    ),
)

ALGEBRIZATION = Barrier(
    name="algebrization",
    year=2008,
    authors="Aaronson and Wigderson",
    statement="Results proved by arithmetization hold relative to algebraic extensions of oracles, "
              "and there are such extensions on both sides of P vs NP.",
    escape="Go beyond turning the formula into a low-degree polynomial: the argument must fail "
           "when the oracle is extended to a low-degree polynomial over a large field.",
    questions=(
        Question("arithmetization_only", "Does the argument work by turning formulas or circuits "
                 "into low-degree polynomials and reasoning about those?", True,
                 "Pure arithmetization algebrizes, and algebraic oracles exist on both sides."),
    ),
)

#: barriers in the order a sketch meets them
BARRIERS: tuple[Barrier, ...] = (RELATIVIZATION, NATURAL_PROOFS, ALGEBRIZATION)

#: a few more things that sink proof attempts, which are not meta-theorems but
#: are the most common outright errors
COMMON_ERRORS: tuple[Question, ...] = (
    Question("claims_from_heuristic", "Is the polynomial claim based on an algorithm that is fast "
             "on the instances tried, rather than on a proved bound for all inputs?", True,
             "Worst-case complexity is about every instance. Measured speed on any finite set of "
             "instances is consistent with exponential worst-case behaviour; run it through "
             "nplab.research.attack to see where it breaks."),
    Question("pseudo_polynomial", "Does the running time depend on the numeric value of an input "
             "(a target, a capacity, a modulus) rather than on its bit length?", True,
             "That is pseudo-polynomial, not polynomial: a value of T takes log T bits, so O(n*T) "
             "is exponential in the input size. Subset sum's DP is the classic case."),
    Question("exponential_object", "Does the algorithm build a table, graph or formula whose size "
             "is exponential in the input, even if each step is cheap?", True,
             "Space is a lower bound on time, so an exponential-size object means exponential time."),
    Question("average_case", "Is the proof about random instances rather than all instances?", True,
             "Average-case hardness and worst-case hardness are different questions; random 3-SAT "
             "being easy or hard says nothing directly about P vs NP."),
    Question("unsat_without_completeness", "If the algorithm ever answers 'no solution', is it "
             "proved to be complete?", False,
             "An incomplete search that reports failure proves nothing. WalkSAT returning None "
             "means only that it did not find anything in its budget."),
    Question("reduction_blowup", "Does any reduction in the argument blow the instance up more than "
             "polynomially?", True,
             "A reduction that is not polynomial does not transfer the complexity claim."),
)


@dataclass
class Finding:
    barrier: str
    question: Question
    answered: bool


@dataclass
class Review:
    """What the checklist makes of a sketch."""

    findings: list[Finding]
    unanswered: list[tuple[str, Question]]

    @property
    def blocked_by(self) -> list[str]:
        """Barriers the sketch has not escaped, in order."""
        seen: list[str] = []
        for f in self.findings:
            if f.barrier not in seen and f.barrier != "common errors":
                seen.append(f.barrier)
        return seen

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.barrier == "common errors"]

    @property
    def verdict(self) -> str:
        if self.errors:
            return "likely wrong"
        if self.findings:
            return "blocked"
        if self.unanswered:
            return "incomplete"
        return "not blocked by the known barriers"

    def summary(self) -> str:
        lines = [f"verdict: {self.verdict}", ""]
        for f in self.findings:
            lines.append(f"  [{f.barrier}] {f.question.key}")
            lines.append(f"      {f.question.finding}")
        for name, q in self.unanswered:
            lines.append(f"  [{name}] {q.key}: unanswered")
            lines.append(f"      {q.question}")
        if not self.findings and not self.unanswered:
            lines.append("  Every question answered, none of the three barriers applies as asked.")
            lines.append("  That is the floor, not the ceiling: the mathematics still has to be right.")
        return "\n".join(lines)


def questions() -> list[tuple[str, Question]]:
    """Every question, paired with the barrier (or "common errors") it belongs to."""
    out = [(b.name, q) for b in BARRIERS for q in b.questions]
    out += [("common errors", q) for q in COMMON_ERRORS]
    return out


def review(answers: Answers) -> Review:
    """Check a sketch's answers. ``answers`` maps question keys to True, False or
    None (unanswered); unknown keys raise."""
    known = {q.key for _, q in questions()}
    for key in answers:
        if key not in known:
            raise KeyError(f"unknown question {key!r}; see nplab.research.barriers.questions()")
    findings: list[Finding] = []
    unanswered: list[tuple[str, Question]] = []
    for name, q in questions():
        got = answers.get(q.key)
        if got is None:
            unanswered.append((name, q))
        elif got == q.bad_answer:
            findings.append(Finding(name, q, got))
    return Review(findings, unanswered)
