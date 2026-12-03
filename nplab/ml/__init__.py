"""Learned components (numpy only): SAT solver selection and TSP edge scoring.
Install with: pip install "np-lab[ml]"."""
from .model import MLP, Standardizer
from .sat_select import (SolverSelector, features as sat_features, dpll_counted, walksat_counted,
                         strategy_costs, evaluate as evaluate_selector)
from .tsp_learned import (LearnedTSP, tsp_greedy_edge, build_tour, edge_features,
                          evaluate as evaluate_tsp)

__all__ = ["MLP", "Standardizer", "SolverSelector", "sat_features", "dpll_counted",
           "walksat_counted", "strategy_costs", "evaluate_selector", "LearnedTSP",
           "tsp_greedy_edge", "build_tour", "edge_features", "evaluate_tsp"]
