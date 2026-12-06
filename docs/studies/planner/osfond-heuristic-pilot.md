# OS/FOND hmax variant pilot

6 December 2026. Parent `edba1e4`, branch `codex/osfond-positive-costs`.
The user requested testing the new hmax variants after accepting an optimal
classical reference and a 25/50/100/200% geometric budget sweep. This pilot
keeps the existing 28-task primary seed-0 selection rather than computing
references or constructing tasks for the full 248-source collection.

## Fixed comparison

Joint BOAND* compares Katz hmax, utility-sum and depth-two AND/OR. The latter
already uses utility-sum at its cutoff, so this is also the combined variant.
No repeated-constrained factor, extra utility seeds or lookahead-depth sweep is
added. All task PDDL, utility assignments, reference values, properness, objective
semantics and pinned direct-FD grounding are shared and unchanged.

There are 102 distinct normalized task-budget queries after flooring and removing
duplicates, plus eight explicit controls: **110 queries / 330 jobs**. Nine queries
have budget zero, a valid stopping-only case on these positive-cost tasks.
Zero/unavailable-reference Zenotravel controls use absolute 0/1/2/4, reported
separately. Every rounded budget records all represented multipliers. This
explicitly replaces the preceding matched pilot's 1x/4x range in a new campaign;
the historical definition and its frozen manifest remain intact.

Whole-job allowance is 600 seconds, with 590 cooperative seconds including
preprocessing and checkpoints, 6,000,000 KB virtual memory and four workers.
Interleave heuristic triples and rotate the first configuration by task/budget.
Each query builds independent caches; stop/answer checkpoints are independently
replayed and survive resource exhaustion. Numerical disagreement between complete
fronts, representative costs, or a partial incumbent and a complete front fails
analysis. Timing/work counters from memory-failure checkpoints remain explicitly
partial. Single-run timing is descriptive, not a repeatable speedup claim.

The shared matched executor gains configurable manifest/collection/analysis hooks;
its default campaign remains the original joint/repeated comparison. The durable
worker adds an optional heuristic selector defaulting to Katz hmax. Historical
inputs, campaign defaults and numerical expectations are unchanged. New analysis
exports per-query CSV, complete/partial coverage and cross-heuristic comparisons;
cache statistics and effective depth are validated and recorded. Successful
execution automatically exports analysis, without a separate watcher.

Protocol/commands: [campaign README](../../../campaigns/osfond_heuristic_pilot/README.md).
Raw validation, manifest and launch artifacts: `outputs/osfond-heuristic-pilot/`.
Generated executions: `runs/osfond_heuristic_pilot/`.

## Validation record

Before journal smoke: 14/14 complete, 12/12 solvable solved, 14 replays,
13.69 seconds, `runs/journal_development/2026-12-06T17-39-48Z-smoke-e54cc7c5/`.
Before OS/FOND repeated-baseline smoke: 32 queries/40 replays, 2.97 seconds,
`runs/osfond_icaps2027/2026-12-06T17-40-00Z-smoke-382716b2/`.

Initial new smoke: 36/36 complete jobs, 36 replayed search policies plus stopping
checks; all 12 three-heuristic comparisons agree. Wall 8.23 seconds, at
`runs/osfond_heuristic_pilot/2026-12-06T17-41-50Z-340f7574/`.
Ten targeted tests pass (0.311 seconds), covering the old matched contract,
checkpoint durability, frozen 330-job definition, rounded/deduplicated budgets,
configuration commands/limits, contradictory full/partial results, duplicate or
missing configurations and heuristic provenance. Final checks and launch are
recorded below before the long comparison begins.


Final regression suite passes **325 tests**, no skips, in 59.822 seconds.
After journal smoke: 14/14 complete, 12/12 solvable solved, 14 replays,
13.53 seconds, `runs/journal_development/2026-12-06T17-44-11Z-smoke-db0969f5/`.
After OS/FOND baseline smoke: 32 queries/40 replays, 2.99 seconds,
`runs/osfond_icaps2027/2026-12-06T17-44-23Z-smoke-975ad6a5/`.
The original matched smoke remains 12/12 complete, six exact matching pairs,
12 replayed search policies, 2.03 seconds, at
`runs/osfond_matched_pilot/2026-12-06T17-44-26Z-92ede5d1/`.
Final new smoke: 36/36 complete, 12 matching triples, 36 search policy replays,
8.21 seconds, at `runs/osfond_heuristic_pilot/2026-12-06T17-44-28Z-4e2b53af/`.
Automatic export passes, with 36 CSV rows under
`outputs/osfond-heuristic-pilot/smoke-analysis/2026-12-06T17-44-28Z-4e2b53af/`.
Final 330-job dry-run manifest, source hashes and documentation links validate.
These smoke timings are correctness diagnostics, not comparative performance
baselines. No variant superiority is established before the long pilot results.


## Persistent launch

Launched from `873758d9deaee8eb6223fc6072c55e4ae1c3ccd9` at 17:45:40 UTC,
6 December 2026. Run:
`runs/osfond_heuristic_pilot/2026-12-06T17-45-40Z-48d11392/`.
Detached controller PID 1694711; launch metadata and log:
`outputs/osfond-heuristic-pilot/launch.json`, `pilot.log`.
The first 18 jobs finish without errors; this is a launch check, not a completed
comparison. Keep planner/execution/analysis source and frozen inputs fixed until
the run ends. VPN/SSH/chat disconnection does not stop the detached controller.
Successful completion automatically exports summary/comparisons/CSV into
`outputs/osfond-heuristic-pilot/analysis/2026-12-06T17-45-40Z-48d11392/`.
No conclusions about heuristic performance are claimed while the pilot is running.
