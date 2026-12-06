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

## Completed pilot results

All 330 jobs and automatic analysis finished successfully. Total wall time:
5,813.27 seconds (96.89 minutes). Execution source/input/backend/package guards
pass, and source hashes were independently checked again after completion.
No worker/execution errors or numerical validation failures occurred. All 330
stopping checkpoints and 355 search policies were independently replayed.
Exports contain 330 per-job CSV records and 110 query comparisons under
`outputs/osfond-heuristic-pilot/analysis/2026-12-06T17-45-40Z-48d11392/`.
Raw descriptive calculations/script: `outputs/osfond-heuristic-pilot/final_tables.py`
and `descriptive-results.json`. No further planner jobs were launched for analysis.

| Outcome | Katz hmax | Utility-sum | AND/OR + utility-sum |
| --- | ---: | ---: | ---: |
| Complete fronts | 83/110 | 84/110 | 84/110 |
| Memory limit | 26 | 25 | 23 |
| Cooperative time limit | 1 | 1 | 3 |
| Incomplete queries with replayed search policies | 10 | 10 | 11 |

All three methods complete on 82 queries, with identical fronts and representative
cost vectors. Pairwise complete results and feasible partial incumbents also
pass the cross-heuristic checks. The three coverage disagreements are:

- Elevators p7 B=11: sum and AND/OR complete with `(30,30)`; Katz reaches memory
  without an additional search policy beyond its stopping checkpoint.
- Elevators p1 B=13: AND/OR alone completes, in 117.94 seconds whole-job time;
  the others reach memory limits with the same `(30,30)` incumbent but no proof.
- Zenotravel p8 B=4 (unnormalized control): Katz and sum complete in 63.17/50.73
  whole-job seconds; AND/OR reaches its cooperative allowance in 590.37 seconds
  with the same `(9,9)` incumbent, without certifying completeness.

Thus coverage improvements over Katz are small and AND/OR does not dominate sum
operationally. Every method completes some queries with single-point fronts;
completeness is distinct from finding an apparently good incumbent.

### Work and descriptive timing

Use exactly the 82 queries completed by all three methods for these aggregates;
exclude all failed/incomplete jobs rather than treating checkpoint counters or
time limits as completed measurements.

| Common completed subset | Katz hmax | Utility-sum | AND/OR + utility-sum |
| --- | ---: | ---: | ---: |
| Total expansions | 670,931 | 57,758 | 41,268 |
| Total search seconds excluding checkpoint work | 937.48 | 157.08 | 158.90 |

Utility-sum reduces expansions on 43 queries and ties on 39. AND/OR reduces them
on 49 and ties on 33. Relative to sum, AND/OR reduces expansions on 24 and ties
on 58. These aggregate counts are descriptive of this completed subset, not
estimates of speedup on the full selected collection. Search time still includes
heuristic work; preprocessing and total job time remain separate in the exports.

AND/OR is slower than sum on 75/82 common queries and faster on seven, but some
of those seven have large reductions: Blocksworld p7 B=8 uses 61,925/13,689/5,449
expansions and 203.55/37.93/14.89 search seconds for Katz/sum/AND/OR. Consequently,
similar total search seconds conceal substantial instance-specific tradeoffs.
These are single observations per query, not repeated performance baselines or
a geometric-mean speedup claim. No heuristic default is changed.

Maximum observed child RSS is 5,952,664 KB, distinct from the virtual-memory
allowance. All 74 memory failures retain last-replayed-checkpoint statistics;
those counters are partial lower bounds on actual work and final search times
remain blank in the exported CSV. Five cooperative-limit jobs retain final
incomplete search statistics. Neither kind establishes unsolvability.

### Implications for the benchmark design

The agreed tighter sweep gives substantially more completed evidence at low
budgets while retaining harder levels and more multi-point fronts near 1x:

| Normalized budget level | Katz complete /26 | Sum complete /26 | AND/OR complete /26 | Complete multi-point queries (each method) |
| --- | ---: | ---: | ---: | ---: |
| 25% | 25 | 25 | 25 | 2 |
| 50% | 23 | 24 | 24 | 5 |
| 100% | 16 | 16 | 17 | 8 |
| 200% | 13 | 13 | 13 | 4 |

These counts exclude both Zenotravel controls. Rounded duplicate budgets can
represent two multiplier levels and are counted in both corresponding level
rows, although executed only once. The prevalence of multi-point fronts remains
conditional on completion and is not an estimate for incomplete tasks.

This supports retaining the range: the tight levels supply high coverage, while
intermediate levels expose more certified guaranteed/optimistic utility
tradeoffs. The 200% level retains a difficult tier without the preceding pilot's
400% range. The data also demonstrate measurable heuristic differences in work
without a large coverage separation. Do not select or drop tasks according to
which heuristic wins. This pilot neither establishes full-collection coverage
nor utility-seed robustness; no new reference, utility or selection protocol was
introduced during execution.
