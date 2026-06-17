"""
Evaluator for the K_l-free independence-number search (Problem 2.7).

The evolved program (initial_program.py) returns a graph; this evaluator
measures how SMALL a constant c(G) = alpha(G) * d / (n * ln d) that graph
achieves while remaining a valid K_l-free graph of max degree <= d.

OpenEvolve MAXIMIZES `combined_score`, so we report combined_score = 1/(1+c):
smaller c  ->  higher score. Invalid graphs are penalized.

>>> IMPORTANT <<<
The function `compute_c` below is the SCORING BLACK BOX. It is deliberately
isolated so it can be swapped wholesale once an efficient way to compute c
(really: to compute / bound the independence number alpha(G)) is settled on.
The current implementation is a FAST HEURISTIC placeholder: a multi-restart
greedy minimum-degree independent set, which returns a LOWER BOUND on the true
alpha(G) (hence a lower bound on c). It is fast at the configured sizes; it is
NOT exact. Everything outside compute_c (loading, validation, instances,
scoring) is stable and should not need to change when the black box is
replaced with an exact / better-bounded scorer.
"""

import importlib.util
import math
import concurrent.futures

import networkx as nx

# ---------------------------------------------------------------------------
# Problem instances. l = 4 by default (configurable here, or via OPENEVOLVE_ELL).
# Each instance is (n, d): build a K_ELL-free graph on n vertices, max degree d.
# ---------------------------------------------------------------------------
import os

ELL = int(os.environ.get("OPENEVOLVE_ELL", "4"))
INSTANCES = [
    (48, 6),
    (64, 8),
    (96, 10),
]
NUM_SEEDS = 2          # search runs per instance (search may be randomized)
SEARCH_TIMEOUT = 20    # seconds per search call
INVALID_PENALTY = 0.0  # combined_score assigned to an invalid/failed graph


# ===========================================================================
# BLACK BOX: c-scoring.  Replace the body of this function (and alpha) later.
# ===========================================================================
def independence_number(G, restarts=64, rng=None):
    """Heuristic alpha(G): multi-restart greedy minimum-degree independent set.

    Returns a LOWER BOUND on the true independence number (fast, not exact).
    Replace with an exact or better-bounded routine when ready.
    """
    if G.number_of_nodes() == 0:
        return 0
    import random as _random
    rng = rng or _random.Random(0)
    nodes = list(G.nodes())
    best = 0
    for _ in range(restarts):
        remaining = set(nodes)
        chosen = 0
        # Randomized tie-breaking across restarts.
        order_jitter = {v: rng.random() for v in nodes}
        while remaining:
            # Pick the vertex with fewest remaining neighbors (degeneracy-style).
            v = min(remaining,
                    key=lambda u: (sum(1 for w in G[u] if w in remaining),
                                   order_jitter[u]))
            chosen += 1
            remaining.discard(v)
            remaining.difference_update(G[v])
        best = max(best, chosen)
    return best


def compute_c(G, n, d):
    """The scoring black box: c(G) = alpha(G) * d / (n * ln d)."""
    if d < 2:
        raise ValueError("d must be >= 2 so that ln(d) > 0")
    alpha = independence_number(G)
    return alpha * d / (n * math.log(d))
# ===========================================================================
# END BLACK BOX
# ===========================================================================


def _max_clique_size(G):
    """Largest clique in G (for the K_ELL-free check)."""
    if G.number_of_nodes() == 0:
        return 0
    return max((len(c) for c in nx.find_cliques(G)), default=1)


def _build_validated_graph(edges, n, d, ell):
    """Turn an edge list into a validated nx.Graph. Returns (G, reason_or_None)."""
    G = nx.Graph()
    G.add_nodes_from(range(n))
    for e in edges:
        if (not isinstance(e, (tuple, list))) or len(e) != 2:
            return None, f"malformed edge: {e!r}"
        i, j = int(e[0]), int(e[1])
        if not (0 <= i < n and 0 <= j < n) or i == j:
            return None, f"edge out of range or self-loop: {(i, j)}"
        G.add_edge(i, j)

    max_deg = max((deg for _, deg in G.degree()), default=0)
    if max_deg > d:
        return None, f"max degree {max_deg} exceeds d={d}"
    if _max_clique_size(G) >= ell:
        return None, f"graph contains a K_{ell} (not K_{ell}-free)"
    return G, None


def _run_with_timeout(func, timeout_seconds):
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
        return ex.submit(func).result(timeout=timeout_seconds)


def evaluate(program_path):
    """Evaluate the evolved search algorithm across all instances/seeds."""
    try:
        spec = importlib.util.spec_from_file_location("program", program_path)
        program = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(program)
    except Exception as e:
        return {"combined_score": INVALID_PENALTY, "error": f"import failed: {e}"}

    if not hasattr(program, "build_graph"):
        return {"combined_score": INVALID_PENALTY,
                "error": "program is missing required 'build_graph(ell, n, d, rng)'"}

    import random

    c_values = []
    valid_runs = 0
    total_runs = 0
    failures = []

    for (n, d) in INSTANCES:
        for seed in range(NUM_SEEDS):
            total_runs += 1
            rng = random.Random(seed)
            try:
                edges = _run_with_timeout(
                    lambda: program.build_graph(ELL, n, d, rng), SEARCH_TIMEOUT
                )
            except Exception as e:
                failures.append(f"n={n},d={d},seed={seed}: search error: {e}")
                continue

            G, reason = _build_validated_graph(edges, n, d, ELL)
            if G is None:
                failures.append(f"n={n},d={d},seed={seed}: {reason}")
                continue

            try:
                c = compute_c(G, n, d)
            except Exception as e:
                failures.append(f"n={n},d={d},seed={seed}: scoring error: {e}")
                continue

            c_values.append(c)
            valid_runs += 1

    if not c_values:
        return {"combined_score": INVALID_PENALTY,
                "valid_fraction": 0.0,
                "error": "no valid graphs produced",
                "failures": failures[:5]}

    # We minimize c; report the mean of the smallest c per validity.
    mean_c = sum(c_values) / len(c_values)
    best_c = min(c_values)
    valid_fraction = valid_runs / total_runs

    # Higher score == smaller c, weighted by how reliably valid graphs are made.
    combined_score = valid_fraction * (1.0 / (1.0 + mean_c))

    return {
        "combined_score": combined_score,
        "mean_c": mean_c,
        "best_c": best_c,
        "valid_fraction": valid_fraction,
        "num_valid": valid_runs,
        "num_total": total_runs,
    }


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "initial_program.py"
    print(evaluate(path))
