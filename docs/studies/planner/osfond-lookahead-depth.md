# AND/OR lookahead depth sensitivity

9 December 2026. Exploratory study on `codex/osfond-positive-costs`, study
source revision `23e2e3d`. The main campaign remains fixed at depth two.
The [study definition](../../../campaigns/osfond_depth_study/README.md) records
all inputs, depths and resource settings. Depth zero is utility-sum without
lookahead; it is not Katz hmax. No planner recurrence or main selection changed.

## Exact bound strength

Enumerate all 81 stationary decision maps on each of 100 seeded four-state
original tasks (seed 2910). Original-action/terminal-utility replay, independent
of compiled loss and heuristic recurrences, supplies exact feasible-policy
optima at budgets 0, 1/2, 1, 2 and 4. Check each best/worst-loss bound against
these optima, with exact arithmetic, and check nondecreasing strength with depth.
There are 8,100 decision maps, 500 task/budget cases and 14,706 feasible
policy/budget combinations checked at all five depths. Maps differing only at
unreachable states are not distinct reachable policies.

| Depth | Exact worst-loss bound / 500 | Exact best-loss bound / 500 | Strict worst/best improvements over previous depth | Mean worst/best loss gap |
| --- | ---: | ---: | ---: | ---: |
| 0 | 301 | 330 | — | 2.324 / 1.780 |
| 1 | 403 | 372 | 134 / 65 | 0.986 / 1.340 |
| 2 | 453 | 399 | 69 / 48 | 0.428 / 1.016 |
| 3 | 468 | 411 | 23 / 20 | 0.276 / 0.904 |
| 4 | 487 | 426 | 23 / 22 | 0.110 / 0.752 |

No admissibility or depth-monotonicity violation occurred. The largest gains
appear early, but depth four still strengthens some estimates. These exactness
rates include the zero-budget cases and are not benchmark coverage estimates.
The bounded history-dependent relaxation can remain optimistic, so depth four
is not an exact solver even on these small tasks.

## Repeated benchmark measurements

Eight explicit diagnostic queries, depths 0–4, three repetitions each: 120 fresh
processes, four workers, PYTHONHASHSEED=0, 6,000,000 KB virtual memory/job,
10 seconds search and 15 seconds external whole-job limit. Direct FD grounding
is repeated per job; search and preprocessing timings are separate. Configuration
order rotates by case and repetition. This is a deliberately small diagnostic
selection from existing main-campaign queries, not a representative new benchmark.

All 120 workers returned valid results: 42 completed searches and 78 cooperative
search limits, no external timeouts or crashes. All 168 returned policies replayed
independently. Completed utility fronts and four-dimensional representatives agree
across depths and repetitions; partial incumbents contradict none. Source/input/
backend/package guards passed. Maximum measured child RSS was 475,920 KB.
The whole study, including the oracle, took 236.72 seconds.

| Depth | Completed queries / 8, in every repetition | Completed runs / 24 |
| --- | ---: | ---: |
| 0 | 2 | 6 |
| 1 | 2 | 6 |
| 2 | 3 | 9 |
| 3 | 3 | 9 |
| 4 | 4 | 12 |

Median search seconds over the three repetitions; `>10` indicates no completed
front within the allowance, not a measured completed-search duration:

| Query | Depth 0 | Depth 1 | Depth 2 | Depth 3 | Depth 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blocksworld p1, B=5 | 0.492 | 0.614 | 0.780 | 1.031 | 1.318 |
| Miner p1, B=5 | 0.072 | 0.104 | 0.229 | 0.250 | 0.251 |
| Truck p8, B=6 | >10 | >10 | 8.516 | 9.316 | 9.350 |
| Elevators p1, B=13 | >10 | >10 | >10 | >10 | 0.736 |

The other four queries—Acrobatics p5/B17, Blocksworld p7/B8,
Chain of Rooms p1/B18 and Earth Observation p1/B9—remain incomplete at every
depth in all repetitions. Their partial utility sets are unchanged with depth
within this allowance. Earth Observation yields no search policy beyond the
separately feasible initial stopping policy.

### Guidance versus overhead

- Blocksworld p1 expansions fall 304 → 283 → 241 → 176 → 161, identically in
  all repetitions. Bound-evaluation time rises approximately 0.076 → 0.231 →
  0.452 → 0.790 → 1.098 seconds. Stronger guidance reduces work but increases
  runtime monotonically on this inexpensive query.
- Miner p1 expansions fall 26 → 19 → 16 and then plateau. Deeper evaluation
  continues to cost more after it stops changing the search work.
- Truck p8 completes at depth two. Depths three/four save only one further
  expansion (5,441 → 5,440) and are slower. They return the same complete front
  {(8,8),(3,13)}; depths zero/one save only (8,8) in ten seconds.
- Elevators p1 is the important contrary case. Depth four finishes in
  0.730–0.738 seconds with exactly 1,328 expansions. Depths zero/one return no
  search policy; two/three find (30,30) but cannot prove completeness in ten
  seconds. Depth-four completion and work counts repeat in all three runs.
- Fewer expansions on an incomplete ten-second run do not establish better
  pruning: slower heuristic calls also reduce how much work fits in the limit.
  No speedup average is formed by treating these limits as completion times.

Additional bounded initial-state probes explain why root strength alone is
insufficient to pick depth. Acrobatics p5's worst-loss estimate becomes 10 at
depth two (best-loss stays zero). Elevators and Truck have zero root estimates
at all five depths despite the later search gains: useful distinctions appear
at states reached during policy expansion. The root-probe script and data are
retained in `outputs/osfond-depth-study/root_probe.py` and `root-probes.json`;
those probes are separate from the timed benchmark repetitions.

## Interpretation and limitations

Depth two is a compromise, not an empirically established optimum. Depth four
has the best short-limit coverage in this sample, including a large repeatable
Elevators gain, but substantially slows easy instances and does not help every
hard query. The data support studying an inexpensive adaptive choice; they do
not justify silently changing an already fixed main campaign.

The study is small and deliberately diagnostic; results depend on these budgets
and ten-second limits. Three repetitions establish the observed stability here,
not portability of timings to the colleague's machine or a general depth ranking.
No automatic rule or default change is adopted by this fixed-depth study.

## Artifacts and checks

- Raw study: `runs/osfond_depth_study/2026-12-09T13-27-52Z-504d9f47/` (manifest,
  oracle rows, report, all repetitions and per-job raw output).
- Launch log: `outputs/osfond-depth-study/study.log`.
- Study smoke: `runs/osfond_depth_study/2026-12-09T13-24-58Z-e36b990c/`, six
  completed jobs with matching results and 50 exact oracle budget cases.
- 32 relevant tests pass, including fixed selection/limits, exact original-policy
  oracles, reproducibility and rejection of missing/contradictory results.
- Before journal smoke: 14 instances/14 replayed policies, 46.47 seconds;
  `runs/journal_development/2026-12-09T13-22-05Z-smoke-9710b359/`.
- After journal smoke: 14 instances/14 replayed policies, 12.76 seconds;
  `runs/journal_development/2026-12-09T13-25-47Z-smoke-795b48f8/`.
- After analytical OS/FOND smoke: 48 queries/52 replayed policies, 7.27 seconds;
  `runs/osfond_icaps2027/2026-12-09T13-25-59Z-smoke-a9270457/`.

The journal before/after timing difference is not a depth-study speedup: its
inputs do not use these OS/FOND heuristics and the host execution conditions
vary. Planner, main campaign and frozen expected numerical costs are unchanged.

The subsequent [broader depth-choice study](osfond-depth-decision.md) includes
depth six, longer repeated memory-stress runs and a recommendation for the next
campaign. The measurements and conclusions above preserve this earlier stage.
