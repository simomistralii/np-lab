"""Fit measured work against size: polynomial or exponential?

A claim of "polynomial time" is a claim about growth, so the only honest test
of one is to measure the work at several sizes and look at how it grows. Two
models are fitted by least squares on the logarithm of the measurements:

* polynomial, ``work = a * n^b``, a straight line in log-log coordinates;
* exponential, ``work = a * 2^(b*n)``, a straight line in log-linear ones.

Whichever fits the measurements better wins, and the fit reports both residuals
so you can see how clear the verdict is. This is evidence, never a proof: every
finite table of timings is consistent with both models, which is exactly why no
benchmark can settle P vs NP.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def _linfit(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    """Least squares y = a + b*x. Returns (a, b, sum of squared residuals)."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx if sxx else 0.0
    a = my - b * mx
    resid = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    return a, b, resid


@dataclass
class ScalingFit:
    """The outcome of fitting both growth models to (size, work) pairs."""

    sizes: list[int]
    work: list[float]
    poly_exponent: float  # b in work = a * n^b
    poly_residual: float
    exp_rate: float  # b in work = a * 2^(b*n)
    exp_residual: float
    verdict: str  # "polynomial", "exponential" or "inconclusive"

    @property
    def doubling_size(self) -> float | None:
        """How many more units of size double the work, under the exponential fit."""
        return 1.0 / self.exp_rate if self.exp_rate > 0 else None

    def summary(self) -> str:
        lines = [
            f"sizes {self.sizes[0]} to {self.sizes[-1]}, {len(self.sizes)} points",
            f"polynomial fit: work ~ n^{self.poly_exponent:.2f} (residual {self.poly_residual:.3f})",
            f"exponential fit: work ~ 2^({self.exp_rate:.3f} n) (residual {self.exp_residual:.3f})",
            f"verdict: {self.verdict}",
        ]
        if self.verdict == "exponential" and self.doubling_size:
            lines.append(f"the work doubles about every {self.doubling_size:.1f} units of size")
        return "\n".join(lines)


def fit_scaling(sizes: list[int], work: list[float], margin: float = 1.5) -> ScalingFit:
    """Fit both models to the measurements. ``margin`` is how much better one
    residual must be than the other before the verdict leaves "inconclusive":
    the default asks for 1.5x. Needs at least three positive measurements at
    three distinct positive sizes."""
    pts = [(n, w) for n, w in zip(sizes, work) if n > 0 and w > 0]
    if len({n for n, _ in pts}) < 3:
        raise ValueError("need at least three distinct positive sizes with positive work")
    ns = [float(n) for n, _ in pts]
    ws = [math.log(w) for _, w in pts]
    _, pb, pres = _linfit([math.log(n) for n in ns], ws)
    _, eb, eres = _linfit(ns, [w / math.log(2) for w in ws])
    # put both residuals in the same units (log base 2 of the work)
    pres_cmp = pres / (math.log(2) ** 2)
    if eres * margin < pres_cmp:
        verdict = "exponential"
    elif pres_cmp * margin < eres:
        verdict = "polynomial"
    else:
        verdict = "inconclusive"
    return ScalingFit([int(n) for n, _ in pts], [w for _, w in pts], pb, pres_cmp, eb, eres, verdict)


def extrapolate(fit: ScalingFit, size: int) -> dict[str, float]:
    """What each fitted model predicts at a size you have not measured. Useful
    for the honest question: if this really is polynomial, the prediction at
    n = 1000 should not be a number with 40 digits in it."""
    ns = [float(n) for n in fit.sizes]
    ws = [math.log(w) for w in fit.work]
    pa, pb, _ = _linfit([math.log(n) for n in ns], ws)
    ea, eb, _ = _linfit(ns, [w / math.log(2) for w in ws])
    return {
        "polynomial": math.exp(pa + pb * math.log(size)),
        "exponential": 2 ** (ea + eb * size),
    }
