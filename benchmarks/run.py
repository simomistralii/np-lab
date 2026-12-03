"""Time exact vs smarter solvers and plot the growth. Run: python benchmarks/run.py"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from nplab import (
    brute_force_sat,
    dpll,
    subset_sum_brute_force,
    subset_sum_dp,
    subset_sum_meet_in_middle,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
)

OUT = os.path.join(os.path.dirname(__file__), "..", "docs")
os.makedirs(OUT, exist_ok=True)
LIMIT = 2.0  # stop growing a solver once it takes longer than this (seconds)


def timeit(f, *a):
    t = time.perf_counter()
    f(*a)
    return time.perf_counter() - t


def sweep(solvers, make, sizes):
    res = {name: [] for name in solvers}
    dead = set()
    for n in sizes:
        inst = make(n)
        for name, f in solvers.items():
            if name in dead:
                continue
            t = timeit(f, *inst)
            res[name].append((n, t))
            if t > LIMIT:
                dead.add(name)
    return res


def plot(res, title, xlabel, fname):
    plt.figure(figsize=(7, 4.5))
    for name, pts in res.items():
        plt.plot(*zip(*pts), marker="o", label=name)
    plt.yscale("log")
    plt.xlabel(xlabel)
    plt.ylabel("seconds (log scale)")
    plt.title(title)
    plt.grid(True, alpha=.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, fname), dpi=130)
    plt.close()


rng = random.Random(0)
sat = sweep({"brute force": brute_force_sat, "DPLL": dpll},
            lambda n: ([[rng.choice([-1, 1]) * rng.randint(1, n) for _ in range(3)] for _ in range(int(4.3 * n))],),
            range(4, 60, 2))
plot(sat, "3-SAT (clause/variable ratio 4.3)", "variables", "1-sat.png")
tsp = sweep({"brute force": tsp_brute_force, "Held-Karp": tsp_held_karp, "nearest neighbor": tsp_nearest_neighbor},
            lambda n: ([[0 if i == j else rng.randint(1, 100) for j in range(n)] for i in range(n)],),
            range(4, 22))
plot(tsp, "Travelling salesman", "cities", "2-tsp.png")
ss = sweep({"brute force": subset_sum_brute_force, "meet in the middle": subset_sum_meet_in_middle, "DP": subset_sum_dp},
           lambda n: ([rng.randint(1, 1000) for _ in range(n)], 1000 * n // 4 + 1),
           range(4, 44, 2))
plot(ss, "Subset sum (values up to 1000)", "numbers", "3-subset_sum.png")
for name, r in (("sat", sat), ("tsp", tsp), ("subset_sum", ss)):
    print(name, {k: v[-1] for k, v in r.items()})
