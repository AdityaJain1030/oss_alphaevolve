# K_l-free Independence-Number Search (Problem 2.7)

Using OpenEvolve to attack:

> **Problem 2.7.** Fix `l >= 4`. Does there exist a constant `c = c(l) > 0` such that
> `alpha(G) >= c * n * log(d) / d` for every `K_l`-free graph `G` with `n` vertices
> and maximum degree `d`?

Here `alpha(G)` is the independence number. We evolve a **search algorithm** that
constructs `K_l`-free graphs (with bounded max degree `d`) whose independence number
is as small as possible — i.e. that **minimize**

```
c(G) = alpha(G) * d / (n * ln d)
```

A graph achieving a small `c(G)` is evidence against a positive lower bound `c(l)`.

## Files

| File | Role |
| --- | --- |
| `initial_program.py` | The thing being evolved. `build_graph(ell, n, d, rng)` returns an edge list; the `# EVOLVE-BLOCK` markers bound the evolvable region. Starts from a naive greedy baseline. |
| `evaluator.py` | Loads the program, validates the graph (K_l-free + max-degree), and scores it. **The c-scoring is isolated as a black box** (`compute_c` / `independence_number`) so it can be replaced once an efficient computation is settled on. |
| `config.yaml` | OpenEvolve / LLM settings. `l = 4` by default. |

## Scoring

OpenEvolve **maximizes** `combined_score`. The evaluator reports
`combined_score = valid_fraction * 1/(1 + mean_c)`, so **smaller `c` ⇒ higher score**,
and graphs that violate the K_l-free or degree constraints score `0`.

## The black box

`compute_c` in `evaluator.py` is the only piece tied to *how* `c` is measured. The
current implementation is a **fast heuristic**: a multi-restart greedy minimum-degree
independent set, returning a **lower bound** on the true `alpha(G)` (hence a lower
bound on `c`). It is fast at the configured sizes but **not exact**. Replace its body
(and `independence_number`) with an exact / better-bounded scorer when ready; nothing
else needs to change.

## Configuring `l` and instances

- `l`: set `ELL` at the top of `evaluator.py`, or the `OPENEVOLVE_ELL` env var.
- Problem sizes: edit `INSTANCES = [(n, d), ...]` in `evaluator.py`.

## Running

```bash
micromamba activate alphaevolve_conjecture
export OPENAI_API_KEY=...        # or your provider's key; match config.yaml api_base
cd examples/kl_free_independence
python ../../openevolve-run.py initial_program.py evaluator.py --config config.yaml
```

Quick sanity check of the baseline without the LLM:

```bash
python evaluator.py initial_program.py
```
