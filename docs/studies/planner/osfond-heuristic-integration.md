# OS/FOND utility heuristic integration

4 December 2026. Parent `c562f0a` on `codex/osfond-positive-costs`. The user
explicitly requested implementation of both explored candidates and the required
separate suffix-loss interface. This is an opt-in feature integration with
correctness validation, not adoption of a default performance optimization.

The [candidate study](osfond-heuristic-candidates.md) gives admissibility and
strength arguments. The [interface guide](../../osfond-grounded.md) gives the
API, CLI and scope. No optimistic budgets, unrestricted numeric PDDL or native
C++ evaluation of these heuristics is introduced.

## Implementation

`planner/osfond/heuristics.py` now contains `IndependentUtilityBounds` and
`AndOrUtilityBounds`. The diagnostic study delegates to these implementations
instead of retaining duplicate recurrences. The versions are:

- `independent-utility-sum-v1`, selected with `utility-sum`.
- `andor-utility-loss-v1`, selected with `andor`; explicit nonnegative depth,
  default 2, with utility-sum at depth zero.
- `separate-suffix-loss-v1`, the generalized policy-bound interface.

`LossBounds(worst, best)` distinguishes the state-level estimates. MaxSum uses
the worst-loss lower bound with maximum loss prefixes; MinSum uses the best-loss
lower bound with minimum loss prefixes. Both use the remaining robust budget
after the maximum execution prefix. Katz retains its original scalar recurrence,
with a `.estimate` adapter returning the same scalar twice. Utility-sum uses
the same adapter pattern. Original execution bounds, keys, dominance rules,
stationarity and canonical accounting semantics are unchanged.

One heuristic instance is shared across each query. Its bounded LRU caches
retain state/budget cutoff values and all completed state/budget/depth lookahead
results, including internal nodes. The pair is cached together. Cache statistics
are exposed through `QueryResult.heuristic_cache` and CLI JSON. Task-specific
instances prevent reuse across different utility definitions or transitions.
The cache size is bounded at 65,536 entries per cache; this is an entry limit,
not a byte-level memory guarantee.

AND/OR checks the search deadline between nodes and actions. Interruption raises
a dedicated internal exception, which search converts to an incomplete result
with any existing incumbents. An unfinished backup is never cached or enqueued
as a valid bound. Fixed-point cutoff evaluation is atomic between checks, and
large recursive depths can exhaust resources. The external runner provides a
whole-process timeout in addition to the cooperative search deadline.

CLI schema 1 gains additive fields: suffix-interface version, effective depth
and cache statistics. Heuristics have separate version identifiers; the existing
blind and Katz identifiers remain valid. Analysis checks the new identifiers,
interface and configured depth before accepting new-variant results.

## Campaign and validation

`campaigns/osfond_icaps2027/heuristic_campaign.py` declares opt-in definition 2:
48 jobs on the same four frozen analytical inputs, three query modes and four
heuristics. AND/OR uses depth 2. Definition 1 remains the default 24-job smoke.
The dry-run comparison checks identical selection/hashes, limits and original
commands; definition 2 contains every original job and adds only the new
configurations. Exact metric expectations remain the original ones. The
expected-results file and frozen input manifest are not rewritten.

Reproduce the opt-in validation with:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --heuristic-variants --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --heuristic-variants
```

Tests cover complete joint and scalar query fronts, independently replayed
four-dimensional nondominated representatives, the archived cost-representative
defect, shared-state budgets, positive cycles, fractional thresholds, empty
utilities, utility interactions, separate outcome extrema, exact completed
policy bounds, and random partial-policy bounds. All depths 0 through 3 are
checked against exhaustive small-task policy fronts. Cache tests exercise shared
descendants, budget/depth key separation, entry limits and interrupted backups.
CLI tests cover both new variants, exact replayed output, explicit depth,
timeout incompleteness and refusal to overwrite files. Campaign analysis rejects
incorrect heuristic/interface/depth provenance.

The 400-task original-policy study reproduces the diagnostic results exactly:
32,400 decision maps, 59,564 feasible map/budget checks, zero admissibility or
monotonicity violations. It uses original operators and terminal utility, not
compiled loss evaluation. The counts include equivalent maps differing at
unreachable states; they are not unique policies.

Before changes, journal smoke passed 14/14 cases with 14 policy replays in
11.96 seconds, and OS/FOND definition 1 passed 24/24 queries with 26 policy
replays in 3.76 seconds. Artifacts:

- `runs/journal_development/2026-12-04T14-34-33Z-smoke-b4cb79bc/`
- `runs/osfond_icaps2027/2026-12-04T14-34-53Z-smoke-99b5742e/`

Final validation passed:

| Check | Result | Artifact |
|---|---|---|
| Full unit suite | 289 passed, no skips; 55.214 s | `outputs/osfond-heuristic-integration/tests.log` |
| Original OS/FOND smoke | 24/24 queries, 26 policies replayed; 3.78 s | `runs/osfond_icaps2027/2026-12-04T14-41-52Z-smoke-79cbf60f/` |
| New definition-2 smoke | 48/48 queries, 52 policies replayed; 6.17 s | `runs/osfond_icaps2027/2026-12-04T14-42-05Z-smoke-0a3ad4b9/` |
| Final journal smoke | 14/14 complete, 12/12 solvable solved, two unsolvable with no policies, 14 policies replayed; 11.92 s | `runs/journal_development/2026-12-04T14-42-24Z-smoke-cc18595e/` |

Before/after journal solution costs and per-instance iterations, expansions,
generations and maximum open count match exactly. Original OS/FOND costs and all
counters also match before/after, including their jobs inside definition 2.
The expanded CLI smoke observed reuse of intermediate AND/OR cache entries
(8 hits, 150 misses across its 12 AND/OR jobs); this confirms caching is active,
not that the hit rate will justify its cost on other tasks. All executions
returned success, output records declared completion, raw stderr was empty,
and the dedicated validators independently replayed every returned policy.
The runner verified source, input and pinned-backend hashes at completion.

All raw logs, dry-run manifests, oracle output and comparison/provenance data
for this integration are retained in `outputs/osfond-heuristic-integration/`.
Suites run sequentially, with four workers, 6,000,000 KB/job and their existing
60-second suite deadlines. The unrelated existing host sampler is untouched.
No full campaign, merge, push or published/frozen-data change is involved.

## Interpretation

Retain both as user-requested opt-in features with their own version identifiers.
The stronger bound arguments do not establish lower runtime or memory use.
The analytical smoke validates results and execution plumbing; it is too small
and specialized to establish practical scaling gains. No repeated timing
baseline, geometric-mean speedup, node-reduction benefit or memory benefit is
claimed. The journal performance profile does not exercise OS/FOND heuristics;
its historical timings are not controls for these variants. A future performance
study requires fixed OS/FOND inputs and repeated matched measurements under the
repository protocol before recommending a default switch or optimization.
