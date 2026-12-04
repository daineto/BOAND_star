# Positive execution costs: implementation and validation

4 December 2026. This is the first execution-cost extension requested in the
OSFOND handoff. It is a correctness/feature delivery, with no performance claim.
See the [interface guide](../../weighted-costs.md) for executable usage and the
numerical contract.

## Source and evidence provenance

The handoff recorded `4c84ec8b42ddd4d7c64b20a1411da821a317f8a1` on
`codex/journal-development`. The actual clean checkout was
`33f5f31887078bc2391c819eb68abbbe96b68033` on that branch. Intervening work
developed and evaluated benchmark families and added bounded search progress
and memory-failure diagnostics. The planner differences were in `search.py`
and the new `progress.py`; the existing cache, backend and progress behavior
were retained. No user changes were present.

Development uses the isolated branch `codex/osfond-positive-costs` in the same
checkout, reusing its installed environment and native build. The user explicitly
authorized commits on this branch after reviewing the initial delivery. The
implementation is committed on this branch; `delivery-manifest.json` below
records its final revision and patch hashes. No merge, push or full campaign
was performed.

All 29 handoff files matched the size and SHA-256 values in
`/media/datos/aineto/fond_multiobjective/OSFOND/PACKAGE_MANIFEST.json`.
The packaged evidence, diagnostics, manuscripts and archives were preserved.
They were not copied into the planner repository or executed.

Pinned submodules at inspection:

| Component | Revision |
|---|---|
| fondutils | `a7a24b338f3badacda01c7ee492d9ec6ee46c3dd` |
| pddl | `514d5683c4402fb3e0a119687186a82b4942c7fa` |
| pyperplan | `5c547b822dda1188505306dfcdd82281f1b884c5` |

The available native dependency was release `release-26.6.0`, revision
`7ea2755269ff9398279b30f5c848e32ba6047c9c`, module SHA-256
`8f7b1c6df7ac7c3548ea182525ce4b0822c294a06aaa4d5be952cc6dd43663b5`.
Both smoke runs used that build; the native bridge and dependency were not
changed or rebuilt.

The initial process inspection was confined to the sandbox's process namespace.
A subsequent host process inspection confirmed no competing planner campaign
before post-change smoke. It found this task's test process and an unrelated
long-lived `outputs/i8/sampler.py` process, which was left alone. Consequently,
absence of a competing host campaign during the *initial* smoke is not proven
by the initial process listing. This does not support a timing comparison.

## Patch and cost-model audit

| Files | Change |
|---|---|
| `planner/costs.py` | `WeightedTask`, complete original-action cost assignments, exact numeric normalization, grouping helper and explicit rejection of PDDL numeric input |
| `planner/search.py` | Shared search initialization, public `search_grounded`, Dijkstra/Kahn weighted evaluation, conservative incremental updates, blind classical guidance and cyclic infinity admission |
| `planner/policy.py`, `planner/heuristics.py` | Per-policy cycle representation, copied with sibling bounds and used consistently by separate/joint estimators |
| `planner/backends/downward.py` | Refuse weighted tasks in the unit-cost native SAS encoder |
| `planner/output.py`, `analysis/results.py` | Document weighted output and parse exact rational/infinite cost columns while retaining integer unit output |
| `analysis/validate_policies.py` | Independent NetworkX weighted shortest paths, weighted longest paths and replay costs |
| `tests/test_weighted_costs.py` | Analytical and randomized graph/policy oracles, validation and end-to-end search |
| Documentation and indexes | Interface, compatibility boundaries and this validation record |

The opt-in model is versioned as `positive-execution-v1` in weighted backend
sidecars. Journal definition 9 and its costs, selections and configurations
remain unchanged. Weighted policies use exact finite rationals and `math.inf`;
legacy unit policies retain their existing `999999` convention. This avoids
changing frozen archive/report interpretations or silently reclassifying the
number `999999` in weighted runs.

Audit results:

- Weighted graph costs never use `CYCLE_COST` in arithmetic or comparisons.
  Dijkstra handles unequal and fractional edge costs. Topological residue marks
  only cycle states and descendants as unbounded. Best costs stay finite.
- Incremental bounds are reused only for entirely new children. Every contact
  with an old state rebuilds exact bounds. This includes dominated merges,
  root edges and cycle creation. Parent and sibling tables remain independent.
- Blind classical guidance is zero, rather than a unit heuristic hidden behind
  blind policy estimators. `MinSum`, `SumMin`, `MaxSum`, blind estimators and
  selectors use these same cost units when selected in weighted search.
- Queue bounds admit infinite cyclic worst costs. The existing no-incumbent
  threshold does not eliminate the first proper cyclic policy in `bw`, `wb`,
  `b` or `w`. Structural trap detection and closed-policy properness remain
  responsible for rejecting deadlocks. Unit pruning remains unchanged.
- Weighted output uses `inf`; rational values round-trip exactly. Replay uses
  weighted edges and independent shortest-path machinery. Generic statistics
  parsing is extended; historical campaign-specific plotting/comparisons remain
  unit-only and are not the weighted evaluation interface.

## Validation

Commands ran with `.venv/bin/python`, without global package installation:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_development.smoke
PYTHONHASHSEED=0 .venv/bin/python -m unittest discover -s tests -v
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_development.smoke
git diff --check
```

The implementation was held fixed during each smoke run. Both used the fixed
14-instance/11-domain selection, direct FD/hmax, four workers, 6,000,000 KB/job,
30-second job limits and seed/hash seed 0. No other campaign was launched.

| Outcome | Before | After |
|---|---:|---:|
| Completed searches | 14/14 | 14/14 |
| Solvable instances solved | 12/12 | 12/12 |
| Unsolvable controls completed without policies | 2/2 | 2/2 |
| Emitted policies replayed | 14/14 | 14/14 |
| Expected Pareto sets | All match | All match |
| Reported suite wall seconds | 117.88 | 13.66 |

All per-instance final iterations, expansions, generations and maximum open
counts match the baseline exactly. No intentional unit-cost search-order or
work-count change was introduced. Raw output and error/completion checks are
included in the dedicated smoke validator; all policies agreed with independent
replay. The complete repository suite passed **209 tests**, including **17 new
weighted tests**, with no skips reported (48.07 seconds).

The baseline printed a successful validation despite reporting 117.88 seconds
against the configured 60-second suite deadline. That timing/deadline discrepancy
was observed and is unresolved; it is not presented as a compliant 60-second
baseline or as evidence of a speedup. The post-change run met the deadline at
13.66 seconds. No repeated timing baseline or performance evaluation was done.

The weighted tests independently enumerate simple paths and propagate cycle
effects, rather than compare two shared graph algorithms. They include 250
fixed-seed random graphs and 100 repeated-extension cases, checked against that
oracle and full recomputation, with alternate siblings at each step. Thirty-five
small tasks additionally enumerate all 16 stationary decision maps, reject
improper maps using independently enumerated goal paths, derive the exact
nondominated pairs, and compare complete `bw`/`wb` search results.

Analytical cases cover fewer expensive edges versus longer cheap paths,
converging DAGs and shared decisions, fractions, binary-float semantics, finite
costs at and above `999999`, sums above floating-point range, self-loops,
multi-state/root cycles, independent finite branches, dominated merges,
deterministic reductions, initial goals, improper policies and invalid costs.
End-to-end tests exercise all queue modes and selectors, reject unsupported
backend/heuristic combinations, forbid construction of unit classical heuristics,
and round-trip statistics and serialized policy replay.

Raw artifacts (ignored, repository-relative paths):

- Before: `runs/journal_development/2026-12-04T09-35-17Z-smoke-9342ea9d/`.
- After: `runs/journal_development/2026-12-04T09-43-40Z-smoke-89d5defa/`.
- `outputs/osfond-positive-costs/tests.log`.
- `outputs/osfond-positive-costs/after-smoke.log`.
- `outputs/osfond-positive-costs/smoke-comparison.json`: per-instance cost,
  work-count and search-time comparison, with both validation summaries.
- `outputs/osfond-positive-costs/implementation.patch` and
  `delivery-manifest.json`: reviewable implementation patch, revision and file hashes.

## Supported scope and next boundary

This delivery supports exact positive weighted grounded execution costs with
blind search. The wrapper requires complete original-action outcome groups and
an unweighted non-native Boolean STRIPS task. PDDL numeric parsing, weighted
native/informed heuristics, zero-cost bookkeeping, utility compilation, budget
queries and new scientific evaluation campaigns remain future stages. No legacy
OSFOND implementation was ported, and no manuscript result was revised.
