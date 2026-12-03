"""Graph problems on structured families, and a reduction that preserves answers.

    python examples/02_graph_problems_and_reductions.py
"""
from nplab import (
    chromatic_number,
    hamiltonian_cycle,
    max_clique,
    max_independent_set,
    sat3_to_independent_set,
    vertex_cover_complement,
)
from nplab.families import petersen_graph

n, edges = petersen_graph()
print("chromatic number:", chromatic_number(n, edges))          # 3
print("max independent set:", max_independent_set(n, edges))    # size 4
print("max clique size:", len(max_clique(n, edges)))            # 2
print("Hamiltonian cycle:", hamiltonian_cycle(n, edges))        # None: Petersen has none

indep = max_independent_set(n, edges)
print("complement is a vertex cover:", vertex_cover_complement(n, edges, indep))

nv, e, k = sat3_to_independent_set([[1, 2, 3], [-1, 2, -3]])
print(f"3-SAT -> independent set: graph with {nv} vertices; satisfiable iff independent set of size {k} exists")
