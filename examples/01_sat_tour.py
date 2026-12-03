"""SAT three ways: DPLL, CDCL and WalkSAT, plus what 'None' means for each.

    python examples/01_sat_tour.py
"""
from nplab import cdcl, check_sat, dpll, walksat
from nplab.families import pigeonhole, planted_ksat

formula, hidden = planted_ksat(40, 150, seed=7)
for name, solver in [("dpll", dpll), ("cdcl", cdcl), ("walksat", walksat)]:
    model = solver(formula)
    print(f"{name:8} -> {'model, verified' if model and check_sat(formula, model) else model}")

php = pigeonhole(4)  # 5 pigeons, 4 holes: provably UNSAT
print("dpll on pigeonhole(4):", dpll(php))
print("cdcl on pigeonhole(4):", cdcl(php))
print("walksat on pigeonhole(4):", walksat(php), "(None here proves nothing; only DPLL/CDCL None means UNSAT)")
