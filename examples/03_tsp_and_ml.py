"""Exact vs heuristic TSP, and the learned scorer (needs numpy: pip install "np-hard-lab[ml]").

    python examples/03_tsp_and_ml.py
"""
from nplab import random_euclidean, tour_cost, tsp_held_karp, tsp_nearest_neighbor, tsp_two_opt

dist = random_euclidean(10, seed=3)
print("optimal (Held-Karp):", round(tsp_held_karp(dist)[0], 3))
print("nearest neighbor:   ", round(tsp_nearest_neighbor(dist)[0], 3))
print("2-opt:              ", round(tsp_two_opt(dist)[0], 3))
try:
    from nplab.ml import LearnedTSP

    cost, tour = LearnedTSP().fit().solve(dist, polish=True)
    print("learned + 2-opt:    ", round(tour_cost(dist, tour), 3), "(a heuristic; no guarantee)")
except ImportError:
    print("install numpy to try the learned scorer")
