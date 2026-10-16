# FrozenLake staged-family calibration results

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The 2026-10-16 calibration confirms useful height scaling, but the tested
stage-count ladders encounter the 6 GB job limit quickly. Both BOAND*
heuristics complete the same six distinct inputs, with identical expected
fronts and search-work counts. PRP solves all 14 inputs with proper cyclic
policies, each dominated by a finite policy on the reference front.

The [follow-up calibration](frozenlake-calibration-followup.md) adds completed
fronts up to eleven points and proposes a balanced candidate subset.

## Main results

| Configuration | Attempted | Complete fronts | Proper exported policies | Memory-limited jobs | Skipped |
|---|---:|---:|---:|---:|---:|
| Direct FD/hmax | 13 | 6 | 13 | 7 | 1 |
| Direct FD/LM-cut | 13 | 6 | 13 | 7 | 1 |
| PRP | 14 | Not applicable | 14 | 0 | 0 |

All 26 BOAND* exports and 14 PRP exports passed independent replay. Every
completed BOAND* front matches its reference formula. No failed BOAND* job
produced an incumbent, and no failure is counted as unsolvability. No job
reached the 600-second deadline: the failed jobs exhausted virtual memory first.
The skipped input is open-rooms h5/k4 under each BOAND configuration.

| Family | h | Stages | Front size | hmax completion search s | LM-cut completion search s | Expansions, either |
|---|---:|---:|---:|---:|---:|---:|
| Width-five open | 5 | 1 | 2 | 6.066 | 6.078 | 73,963 |
| Width-five open | 6 | 1 | 2 | 53.088 | 53.043 | 523,898 |
| Corner bypass | 4 | 1 | 2 | 0.013 | 0.013 | 329 |
| Corner bypass | 6 | 1 | 2 | 0.265 | 0.295 | 4,926 |
| Corner bypass | 8 | 1 | 2 | 20.596 | 20.385 | 232,747 |
| Corner bypass | 4 | 2 | 3 | 1.165 | 1.205 | 16,110 |

Width-five room costs remain `(6,20), (7,15)` as height rises, while completion
search effort grows substantially. Heights seven/eight and stages two/three
at height five are memory-limited. The bypass family scales from milliseconds
to tens of seconds, with changing costs; height ten and stages three/four at
height four are memory-limited. Thus larger analytically established fronts
exist, but these BOAND* runs do not compute them within the agreed memory budget.

PRP whole-invocation times range from roughly 0.075 to 0.244 seconds. All its
policies have infinite worst cost and the minimum best cost on the reference
front. In every case a finite reference policy has that same best cost, so the
improvement available from BOAND* is an infinite-to-finite worst-cost guarantee,
not a finite quality ratio. References for BOAND*-failed cases come from the
family arguments, not a completed planner run in this calibration.

## Benchmark implications

Retain the six completed instances above as an initial calibration pool, with
memory-limited cases explicitly separated as a harder tier. Do not yet call
this a balanced final benchmark: the completed pool only reaches three Pareto
points, and PRP finds all these cases easy. Height and stage count are useful
controls, but they do not independently control computational complexity.

A focused follow-up should test the width-five height-four stage ladder and
intermediate bypass heights (five, seven, nine). Height four has a different
open-room cost formula and must be labeled separately. To include larger
completed fronts immediately, use the already verified narrow staircase family
as a complementary family. Repeat selected boundary cases before freezing a
suite or making timing comparisons. No follow-up cases were launched here.

## Execution and resource observations

Definition and exact commands are in
[the calibration guide](../../../campaigns/journal_frozenlake_calibration/README.md).
The study used one measurement per case, seed zero, three configuration
workers, 600 seconds/invocation and 6,000,000 KB virtual memory/job, with bounded
replay replacing the planner within a worker. It ran in tmux session
`frozenlake-calibration` on server `boand-calibration`. The session ended after
completion. Timings are single observations under concurrent execution, not
repeated speedup measurements.

Initial run `runs/journal_frozenlake_calibration/2026-10-16-v1` stopped because
the harness treated Python's generic exit code for `MemoryError` as unexpected.
Runner revision 2 recognizes the explicit terminal exception; planner code,
inputs, limits and scientific selection were unchanged. The continuation
`runs/journal_frozenlake_calibration/2026-10-16-v1-continued` imported the 20 saved
executions, recorded their original paths, replayed exports again and ran the
remaining cases. Original requests and measurements were preserved. Source,
input and PRP provenance checks passed at completion. Commits `5b5ff81` and
`5a0ea3d` preserve the original definition and infrastructure correction.

Spot checks showed roughly two cores of load after PRP finished and at least
about 17 GB of available system memory during the observed heavier phase.
These are spot checks, not continuous system-wide peak monitoring. The job
failures are explicit per-process `MemoryError` at the imposed limit; there
is no evidence of global RAM exhaustion. Peak child RSS and full error logs are
saved per job; RSS is not virtual memory or aggregate process-tree memory.

Regenerate the detailed measurement table with:

```bash
.venv/bin/python -m analysis.frozenlake_calibration_report \
  runs/journal_frozenlake_calibration/2026-10-16-v1-continued \
  outputs/frozenlake-calibration-report/measurements.md
```

## Detailed measurements

Source revision: `5a0ea3d939fbf246bd48280c9f071d456076c994`. Raw evidence: `runs/journal_frozenlake_calibration/2026-10-16-v1-continued`.

One run per case, 600 seconds per invocation, 6,000,000 KB per job, three configuration workers. These measurements calibrate difficulty; they do not establish repeatable speedups.

| Instance | Planner | Proper export | Completed front | First proper marker, total s | Completion search s | Peak child RSS MiB | Costs |
|---|---|---|---|---:|---:|---:|---|
| corner-bypass-h10-k1 | PRP | valid | n/a | 0.107 | — | 17.2 | (7,∞) |
| corner-bypass-h10-k1 | hmax | no_policy | memory_error | — | — | 5843.8 | — |
| corner-bypass-h10-k1 | lmcut | no_policy | memory_error | — | — | 5843.8 | — |
| corner-bypass-h4-k1 | PRP | valid | n/a | 0.073 | — | 15.2 | (7,∞) |
| corner-bypass-h4-k1 | hmax | valid | yes | 0.242 | 0.013 | 58.1 | (7,16); (8,14) |
| corner-bypass-h4-k1 | lmcut | valid | yes | 0.271 | 0.013 | 58.3 | (7,16); (8,14) |
| corner-bypass-h4-k2 | PRP | valid | n/a | 0.117 | — | 18.9 | (20,∞) |
| corner-bypass-h4-k2 | hmax | valid | yes | 0.494 | 1.165 | 87.4 | (20,44); (21,42); (22,40) |
| corner-bypass-h4-k2 | lmcut | valid | yes | 0.484 | 1.205 | 87.9 | (20,44); (21,42); (22,40) |
| corner-bypass-h4-k3 | PRP | valid | n/a | 0.158 | — | 22.3 | (33,∞) |
| corner-bypass-h4-k3 | hmax | no_policy | memory_error | — | — | 5843.0 | — |
| corner-bypass-h4-k3 | lmcut | no_policy | memory_error | — | — | 5844.6 | — |
| corner-bypass-h4-k4 | PRP | valid | n/a | 0.210 | — | 25.3 | (46,∞) |
| corner-bypass-h4-k4 | hmax | no_policy | memory_error | — | — | 5843.7 | — |
| corner-bypass-h4-k4 | lmcut | no_policy | memory_error | — | — | 5844.1 | — |
| corner-bypass-h6-k1 | PRP | valid | n/a | 0.083 | — | 15.9 | (7,∞) |
| corner-bypass-h6-k1 | hmax | valid | yes | 0.377 | 0.265 | 61.1 | (7,20); (10,18) |
| corner-bypass-h6-k1 | lmcut | valid | yes | 0.400 | 0.295 | 61.0 | (7,20); (10,18) |
| corner-bypass-h8-k1 | PRP | valid | n/a | 0.092 | — | 16.7 | (7,∞) |
| corner-bypass-h8-k1 | hmax | valid | yes | 19.053 | 20.596 | 1561.2 | (7,24); (12,22) |
| corner-bypass-h8-k1 | lmcut | valid | yes | 18.835 | 20.385 | 1561.1 | (7,24); (12,22) |
| open-rooms-h5-k1 | PRP | valid | n/a | 0.084 | — | 15.2 | (6,∞) |
| open-rooms-h5-k1 | hmax | valid | yes | 3.887 | 6.066 | 368.7 | (6,20); (7,15) |
| open-rooms-h5-k1 | lmcut | valid | yes | 3.910 | 6.078 | 368.4 | (6,20); (7,15) |
| open-rooms-h5-k2 | PRP | valid | n/a | 0.134 | — | 19.7 | (18,∞) |
| open-rooms-h5-k2 | hmax | no_policy | memory_error | — | — | 5843.6 | — |
| open-rooms-h5-k2 | lmcut | no_policy | memory_error | — | — | 5844.1 | — |
| open-rooms-h5-k3 | PRP | valid | n/a | 0.204 | — | 23.4 | (30,∞) |
| open-rooms-h5-k3 | hmax | no_policy | memory_error | — | — | 5844.7 | — |
| open-rooms-h5-k3 | lmcut | no_policy | memory_error | — | — | 5844.6 | — |
| open-rooms-h5-k4 | PRP | valid | n/a | 0.240 | — | 26.8 | (42,∞) |
| open-rooms-h6-k1 | PRP | valid | n/a | 0.088 | — | 16.1 | (6,∞) |
| open-rooms-h6-k1 | hmax | valid | yes | 45.386 | 53.088 | 3905.4 | (6,20); (7,15) |
| open-rooms-h6-k1 | lmcut | valid | yes | 45.367 | 53.043 | 3905.3 | (6,20); (7,15) |
| open-rooms-h7-k1 | PRP | valid | n/a | 0.097 | — | 16.5 | (6,∞) |
| open-rooms-h7-k1 | hmax | no_policy | memory_error | — | — | 5844.0 | — |
| open-rooms-h7-k1 | lmcut | no_policy | memory_error | — | — | 5843.8 | — |
| open-rooms-h8-k1 | PRP | valid | n/a | 0.100 | — | 16.9 | (6,∞) |
| open-rooms-h8-k1 | hmax | no_policy | memory_error | — | — | 5844.6 | — |
| open-rooms-h8-k1 | lmcut | no_policy | memory_error | — | — | 5844.4 | — |

## Coverage and quality

- hmax: 13 attempted; 6 proper exports; 6 complete fronts; 1 explicitly skipped cases; 0 recorded dominated PRP policies.
- lmcut: 13 attempted; 6 proper exports; 6 complete fronts; 1 explicitly skipped cases; 0 recorded dominated PRP policies.
- PRP: 14 attempted; 14 proper exports; 0 complete fronts; 0 explicitly skipped cases; 14 recorded dominated PRP policies.

BOAND completion requires the exact expected front and replay of every export. Timeout incumbents count only when replayed. PRP completion is not a Pareto-front proof. Its first-certification marker is an internal claim: only the final exported policy is independently replayed. Infinite worst costs are not finite quality ratios. Peak RSS describes a child process, not combined process-tree memory.
