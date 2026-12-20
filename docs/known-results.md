# What is actually known

A map of the landscape around P vs NP: the results that are settled, the
partial progress, and where each one stops. Dates and attributions are given so
every line can be checked. Nothing here is np-lab's own work.

## Settled

| Result | Who, when | What it says |
|---|---|---|
| Cook-Levin theorem | Cook 1971, Levin 1973 | SAT is NP-complete: every NP problem reduces to it in polynomial time. `nplab.research.circuits.to_cnf` is its central step, executable |
| Karp's 21 problems | Karp 1972 | Clique, vertex cover, Hamiltonian cycle, subset sum, set cover and sixteen more are NP-complete. np-lab solves ten of them |
| Time hierarchy | Hartmanis, Stearns 1965 | More time decides strictly more problems, so P != EXP. It relativizes, which is why it does not reach P vs NP |
| Ladner's theorem | Ladner 1975 | If P != NP there are NP problems that are neither in P nor NP-complete |
| Resolution lower bound for the pigeonhole principle | Haken 1985 | Resolution refutations of PHP(n+1, n) are exponentially long, so DPLL and CDCL are exponential on it. Watch it in `nplab research refute` |
| Resolution lower bound for Tseitin formulas | Urquhart 1987 | Same for parity on expander graphs, which Gaussian elimination solves in polynomial time |
| Size-width tradeoff | Ben-Sasson, Wigderson 2001 | Short resolution refutations can be made narrow, so no narrow refutation means no short one |
| Parity is not in AC^0 | Furst, Saxe, Sipser 1984; Hastad 1986 | Constant-depth unbounded-fan-in circuits need exponential size for parity |
| Monotone circuit lower bound for clique | Razborov 1985 | Monotone circuits for clique need super-polynomial size. The technique does not extend to general circuits |
| NEXP is not in ACC^0 | Williams 2011 | The one lower bound known to escape all three barriers |
| PCP theorem | Arora, Safra, Arora-Lund-Motwani-Sudan-Szegedy 1992 | Every NP proof can be rewritten so that checking a constant number of random bits suffices, which is where hardness of approximation comes from |

## Partial progress on lower bounds

| Line of work | Where it stands |
|---|---|
| General circuit lower bounds for explicit functions | About 3.1n gates (Li, Yang 2022), improving on 3n - o(n) (Blum 1984) and 5n/3 over a restricted basis (Iwama, Morizumi 2002). A proof of P != NP needs super-polynomial, so the gap is not a matter of degree |
| Counting versus explicit | Shannon (1949): almost every n-input function needs about 2^n / n gates. Not one explicit function in NP is known to need even 4n. `nplab research minimize` shows both sides of this gap at n = 3 and 4 |
| Geometric complexity theory | Mulmuley, Sohoni, from 2001: recast lower bounds as a question about orbit closures and representation theory. No lower bound yet, and the 2016 "no occurrence obstructions" results ruled out the first plan of attack |
| Meta-complexity | The complexity of the Minimum Circuit Size Problem itself. MCSP's NP-hardness is still open, and would have strong consequences; Hirahara's work from 2018 connects worst-case and average-case hardness in this setting |
| Proof complexity | Exponential lower bounds for resolution, cutting planes and bounded-depth Frege. Nothing for Frege or Extended Frege, and NP != coNP needs lower bounds for *every* proof system |
| Fine-grained complexity | Conditional lower bounds from SETH and similar hypotheses: sharp, but they assume rather than prove hardness |

## Upper bounds: what algorithms reach

| Problem | Best known | Note |
|---|---|---|
| 3-SAT | O(1.307^n) (Hertli 2011, derandomising Paturi-Pudlak-Saks-Zane) | Exponential, just with a smaller base |
| k-SAT | roughly 2^(n(1 - c/k)) | The exponential savings shrink as k grows, which is what SETH says cannot be fixed |
| TSP | O(n^2 2^n) (Held, Karp 1962) | Still the textbook exact algorithm, and in np-lab as `tsp_held_karp` |
| Graph isomorphism | quasi-polynomial (Babai 2016) | Not known to be in P, not known to be NP-complete |
| Primality | polynomial (Agrawal, Kayal, Saxena 2002) | A problem that looked hard and turned out to be in P: the warning against reading current ignorance as proof |
| Linear programming | polynomial (Khachiyan 1979, Karmarkar 1984) | Same lesson |

## What people believe, and how much that is worth

Polls of theoretical computer scientists have run strongly towards P != NP
(Gasarch's surveys in 2002, 2012 and 2019: about 80 to 90 percent). Belief is
not evidence. Two of the entries above are problems that most people expected to
be hard until someone proved otherwise.

## Where np-lab fits

| np-lab piece | The result it makes runnable |
|---|---|
| `nplab.reductions`, `sat_to_3sat`, `sat3_to_subset_sum` | Karp-style reductions, with the answer checked on random instances |
| `nplab.research.circuits.to_cnf` | the circuit-to-CNF step inside Cook-Levin |
| `nplab.research.circuits.minimize` | exact circuit complexity, the quantity a lower bound has to bound |
| `nplab.research.proof_complexity` | Haken and Urquhart's families, with every proof step checked |
| `nplab.research.hard` | the standard hard families, with known answers |
| `formal/` | P and NP in Lean, with the provable part proved |

None of it is new mathematics. The point is that each of these is a thing you
can run, on an instance you can regenerate, with an answer you can check.
