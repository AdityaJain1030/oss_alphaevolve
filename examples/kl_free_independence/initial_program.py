# EVOLVE-BLOCK-START
"""
Search algorithm for Problem 2.7 (Kl-free independence-number conjecture).

    Fix l >= 4. Does there exist c = c(l) > 0 such that
        alpha(G) >= c * n * log(d) / d
    for every K_l-free graph G with n vertices and maximum degree d?

This program *searches for / constructs* a K_l-free graph on n vertices with
maximum degree at most d whose independence number alpha(G) is as SMALL as
possible -- i.e. it tries to MINIMIZE the constant

    c(G) = alpha(G) * d / (n * ln d).

A graph achieving a small c(G) is evidence pushing against the conjectured
positive lower bound. OpenEvolve evolves THIS search heuristic; the evaluator
(separately, and treated as a black box for now) measures the c(G) of whatever
graph this returns.

Contract:
    build_graph(ell, n, d, rng) -> list[tuple[int, int]]
        Returns a list of undirected edges (i, j) with 0 <= i < j < n.
        The graph it describes should be K_ell-free with max degree <= d.
        The evaluator validates these constraints and penalizes violations,
        so it is the search algorithm's job to respect them.
"""
import itertools


def build_graph(ell, n, d, rng):
    """
    Baseline search: greedily add random edges, rejecting any edge that would
    create a vertex of degree > d or complete a K_ell. This is intentionally
    simple -- it is the starting point for evolution, not a good solution.

    Args:
        ell: clique size to avoid (graph must be K_ell-free)
        n:   number of vertices
        d:   maximum allowed degree
        rng: a random.Random instance (seeded by the evaluator for determinism)

    Returns:
        list of (i, j) edges with i < j
    """
    adj = [set() for _ in range(n)]
    edges = []

    # Candidate edges in random order.
    candidates = list(itertools.combinations(range(n), 2))
    rng.shuffle(candidates)

    for (i, j) in candidates:
        # Degree constraint.
        if len(adj[i]) >= d or len(adj[j]) >= d:
            continue
        # K_ell constraint: adding (i, j) creates a K_ell iff i, j share a
        # common (ell - 2)-clique inside their common neighborhood.
        common = adj[i] & adj[j]
        if len(common) >= ell - 2 and _has_clique(common, adj, ell - 2):
            continue
        adj[i].add(j)
        adj[j].add(i)
        edges.append((i, j))

    return edges


def _has_clique(vertices, adj, k):
    """Return True if `vertices` contains a clique of size k (using adjacency adj)."""
    if k <= 1:
        return len(vertices) >= k
    verts = list(vertices)
    for combo in itertools.combinations(verts, k):
        if all(b in adj[a] for a, b in itertools.combinations(combo, 2)):
            return True
    return False


# EVOLVE-BLOCK-END


# ---- Fixed entrypoint (not evolved) ---------------------------------------
import random


def run_search(ell=4, n=64, d=8, seed=0):
    """Run the (evolved) search and return the discovered edge list."""
    rng = random.Random(seed)
    return build_graph(ell, n, d, rng)


if __name__ == "__main__":
    edges = run_search()
    print(f"Found a graph with {len(edges)} edges")
