# Security policy

## What np-lab is

A pure-Python library and command-line tool for NP-hard problems. It has no network access, no credentials, no server component, and it runs no code from the instances it reads: DIMACS CNF and TSPLIB files are parsed as data. The realistic problems are a parser that mishandles a malformed file, or a solver that returns an answer it cannot back.

## Supported versions

The latest release on PyPI, `np-hard-lab`, is supported. Older releases are not patched: upgrade to the newest one.

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting: the **Security** tab of this repository, then **Report a vulnerability**. If that button is not shown, email **iamsimoka@gmail.com** with the subject `[security] np-lab`. Please do not open a public issue for a security problem.

This is a one-person project maintained in spare time. The goal is a first reply within seven days and an assessment within thirty, then a fix or a clear decision on the report; the [shared security policy](https://github.com/simomistralii/.github/blob/main/SECURITY.md) has the details.

## What is not a vulnerability

- A heuristic returning a worse answer than the optimum. That is documented behaviour, and `docs/benchmarks.md` says what backs each answer.
- A solver taking exponential time on a hard instance. That is the problem the project is about, not a bug.
- An answer that is simply wrong, or a crash on a valid instance. Please open a normal issue: it is just as welcome, and it is faster for everyone.
