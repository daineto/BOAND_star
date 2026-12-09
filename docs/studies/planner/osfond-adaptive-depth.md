# Choosing AND/OR lookahead depth cheaply

9 December 2026. Follow-up to the [fixed-depth study](osfond-lookahead-depth.md).
The user requested cheap depth selection, including variation between calls in
the same task. All models here are experimental worker-process adapters. No
production planner source, main depth-two setting, baseline heuristic or frozen
benchmark selection changed.

## When varying depth is safe

For each state and remaining robust budget, every completed fixed-depth backup
supplies an admissible best/worst-loss pair. Selecting any such completed pair
preserves admissibility, including choices that depend on state, budget,
branching or previously cached work. Exact terminal/complete-policy values are
unchanged. This policy-enumeration engine does not require heuristic consistency,
so differing depth choices between calls do not invalidate its queue argument.
The original stationary policy decisions and worst incoming-prefix budget rule
remain unchanged. Best/worst estimates still have different outcome backups.

The important restriction is to return a **completed** backup. A local work quota
may interrupt an attempted deeper backup only if the previous completed root pair
is retained as fallback. An unfinished minimum over outcomes is unsafe as a best-
loss lower bound. The implementation never publishes that partial result, never
caches interrupted calls, and distinguishes local work exhaustion from the global
search deadline. Complete descendant results can still be cached safely.

The diagnostic pair cache uses state and exact remaining budget; lookahead caches
also key depth. Thus selection can vary between states/budgets within a task while
identical cached inputs reuse their result. Reported selected-depth counts describe
cache-miss evaluations, not all cached calls. This study does not implement a
production adaptive option.

## Tested selectors

All target maximum depth four and retain the same utility-sum cutoff:

1. Task branching: select once from initial affordable successor count q, using
   the largest d with 1+q+...+q^d <=128.
2. Call branching: reevaluate that cheap choice for each state/budget pair.
3. Iterative completed-backup work quota: compute depth zero, try depths 1–4,
   stop after approximately N new lookahead cache misses, and fall back safely.
   First test N=256, then a focused follow-up at N=32.

Local branching is cheap but only predicts local tree size. The quota counts
new cached subproblems, not seconds or all operation costs; atomic cutoff work
can still be expensive. Iterative deepening adds overhead but can reuse completed
results. Stopping merely because the bound did not improve at one depth is not a
reliable selector: deeper benefits can appear after a plateau. In the fixed study,
Elevators' initial bound was zero at every tested depth despite its depth-four win.
The archived relaxed-layer automatic selector was not executed in these tests.

## Correctness evidence

Independent original-policy oracles cover 100 seeded four-state tasks and 500
budgets. All six configurations (fixed2, fixed4, task/call branching, quotas 256
and 32) produce 3,000 bound pairs: each lies between the depth-zero and depth-four
bounds and below the corresponding exact feasible-policy optima. No violation
occurs. Additional tests force local quota exhaustion and a global interruption,
check caching and demonstrate within-task depth variation.

The exact checks reuse the independently enumerated 8,100 original stationary
maps and 14,706 feasible map/budget combinations from the fixed study. They are
small-task checks plus the completed-backup argument, not a proof by benchmark
coverage. Root checks are in `outputs/osfond-adaptive-depth-study/oracle-checks.json`,
with the generating script `check_oracles.py` in the same ignored artifact folder.

## Matched exploratory measurements

All measurements use the same eight diagnostic queries as the fixed-depth study,
three repetitions, four workers, PYTHONHASHSEED=0, 6,000,000 KB/job, fifteen seconds
external and ten **cooperative whole-job** seconds, including preprocessing and
policy checkpoints. Fresh fixed2/fixed4 controls share the same adapter machinery.
These allowances differ from the earlier fixed study's search-only deadline;
compare within these runs, not by mixing their timings with the earlier CLI run.

Definition 1 (`a487280`) tested five configurations in 120 jobs, taking 229.67
seconds. Definition 2 (`8994a7e`) tested quota32 with fresh controls in 72 jobs,
taking 134.97 seconds. Every saved policy replayed; complete fronts/representative
vectors agree, and partial points contradict none. Source/input/backend/package
checks pass. No worker errors or hard resource failures occur.

| Configuration | Completed runs /24 in first study | Completed runs /24 in tighter-quota study |
| --- | ---: | ---: |
| Fixed depth 2 | 9 | 9 |
| Fixed depth 4 | 9 | 9 |
| Task branching | 6 | — |
| Call branching | 6 | — |
| Work quota 256 | 9 | — |
| Work quota 32 | — | 11 |

Equal aggregate fixed2/fixed4 coverage hides different successes: fixed2 completes
Truck but not Elevators; fixed4 completes Elevators but misses Truck's tight
whole-job deadline. Both complete Blocksworld p1 and Miner p1. The branching rules
miss both hard gains. Quota256 behaves mostly like fixed4. Quota32 retains the
Elevators gain while reducing some deeper-call cost, but Truck is near the deadline.

Median search seconds in the tighter-quota study (three repetitions):

| Query | Fixed 2 | Fixed 4 | Quota 32 |
| --- | ---: | ---: | ---: |
| Blocksworld p1, B5 | 0.785 | 1.340 | 0.857 |
| Miner p1, B5 | 0.238 | 0.267 | 0.250 |
| Elevators p1, B13 | incomplete | 0.797 | 1.008 |
| Truck p8, B6 | 8.849 | incomplete | 2/3 completed, near limit |

Quota32 incurs about 9%/5% overhead over fixed2 on the two easy cases, but solves
Elevators where fixed2 does not. Its within-task variation is real: one Elevators
model selects depth 2 twice, depth 3 on 55 evaluations and depth 4 on 276. Across
all quota32 models, selected-depth counts are 102/1,569/876/5,421 at depths 1/2/3/4,
with 2,547 locally interrupted deeper attempts safely falling back.

### Five-repetition deadline check

Because the Truck outcome was noisy near the deadline, definition 3 adds a
separate five-repeat Truck-only check with fresh controls (15 jobs, 40.25 seconds).
Fixed2 completes 5/5, quota32 completes 5/5, fixed4 completes 0/5. Median search
times are approximately 8.873 seconds (fixed2) and 9.751 (quota32). Counting the
three earlier repetitions, quota32 completes 7/8 and fixed2 8/8; the earlier miss
is retained, not erased by the follow-up. Quota32 remains slower and close to
the allowance here. This does not establish a uniformly better selector.

All three adaptive studies total 207 jobs and 301 independently replayed search
policies, plus 207 stopping-policy replays. Completed cases are numerically
compatible; neither limits nor matching partial fronts establish completeness.
No speedup average treats incomplete cases as completed timings.

## Decision

It makes sense for depth to vary **in principle**, and a cache-miss work quota is
a more promising cheap mechanism than the tested local branching predictors.
The promising result is a trade-off: much of the deep Elevators guidance with
less easy-case overhead than always using four, at some cost relative to fixed2.
The quota value was explored after seeing the first diagnostic results; it is
not a validated universal tuning constant. Larger samples/limits and independent
controls would be needed before adopting a default or claiming general superiority.

Keep the fixed main and repeated-baseline depth at two. Retain the adaptive code
only as explicitly requested diagnostic tooling, not an adopted production or
performance improvement. No extra full adaptive campaign was launched.

## Reproduction and artifacts

See the [adaptive study guide](../../../campaigns/osfond_adaptive_depth_study/README.md).
Raw runs:

- Definition 1: `runs/osfond_adaptive_depth_study/2026-12-09T13-42-57Z-03482c5a/`.
- Definition 2: `runs/osfond_adaptive_depth_study/2026-12-09T13-48-55Z-b4c0303a/`.
- Boundary check: `runs/osfond_adaptive_depth_study/2026-12-09T13-56-05Z-9eab1719/`.

Exports, oracle checks and logs: `outputs/osfond-adaptive-depth-study/`.
Final combined relevant suite: 65 tests pass. Fixed journal smoke passes 14
instances/14 replayed policies in 11.92 seconds at
`runs/journal_development/2026-12-09T13-58-37Z-smoke-cead9ae3/`.
Analytical OS/FOND smoke passes 48 queries/52 replayed policies in 6.68 seconds at
`runs/osfond_icaps2027/2026-12-09T13-58-48Z-smoke-ba734b9c/`.
These are correctness gates, not timing controls for adaptive speedups.

The subsequent [broader depth-choice study](osfond-depth-decision.md) includes
depth six, longer repeated memory-stress runs and a recommendation for the next
campaign. The measurements and conclusions above preserve this earlier stage.
