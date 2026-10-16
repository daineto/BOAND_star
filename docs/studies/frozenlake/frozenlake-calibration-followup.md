# FrozenLake calibration follow-up: usable larger fronts

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The 2026-10-16 definition-2 follow-up supplies the missing larger-front range.
Both native BOAND* heuristics completed nine of eleven attempted instances,
including a ten-stage staircase with **eleven Pareto points** in about 56 seconds
of search. Height-nine bypass rooms completed in about 124 seconds. The
height-four open-room composition still exceeds 6 GB at two and three stages.

## Outcomes

| Planner | Attempted | Complete fronts | Replayed policies | Memory-limited | Skipped |
|---|---:|---:|---:|---:|---:|
| FD/hmax | 11 | 9 | 44 | 2 | 1 |
| FD/LM-cut | 11 | 9 | 44 | 2 | 1 |
| PRP | 12 | Not applicable | 12 | 0 | 0 |

All **100 exported policies passed original-PDDL replay**. Every completed
BOAND* front matches the composition reference; no failed job produced a policy.
The fourth open-room stage count was skipped for BOAND* after consecutive
memory failures. No job timed out. PRP returned proper cyclic policies for all
12 instances, always with minimum best cost and infinite worst cost. A finite
reference policy has the same best cost in each case, so all 12 PRP policies
are dominated. This remains a difference in guarantees, not a finite cost ratio.

## Completed cases

The following are single-run search completion times, excluding preprocessing;
end-to-end measurements are in the detailed table below.

| Family | Height / size | Stages | Front size | hmax search s | LM-cut search s | Expansions, either | Peak RSS MiB, max of the two |
|---|---:|---:|---:|---:|---:|---:|---:|
| open-rooms | 4 | 1 | 2 | 0.233 | 0.229 | 4,293 | 61.1 |
| corner-bypass | 5 | 1 | 2 | 0.056 | 0.095 | 1,181 | 58.4 |
| corner-bypass | 7 | 1 | 2 | 3.097 | 3.099 | 49,540 | 165.9 |
| corner-bypass | 9 | 1 | 2 | 124.138 | 123.745 | 1,206,550 | 5152.9 |
| staircase | 6 | 3 | 4 | 0.035 | 0.041 | 551 | 68.6 |
| staircase | 6 | 4 | 5 | 0.144 | 0.121 | 1,298 | 73.2 |
| staircase | 6 | 6 | 7 | 1.041 | 1.121 | 7,447 | 87.5 |
| staircase | 6 | 8 | 9 | 7.249 | 7.446 | 36,404 | 252.4 |
| staircase | 6 | 10 | 11 | 56.022 | 56.707 | 203,544 | 1349.2 |

The staircase gives a gradual front-size sweep with modest memory use. Bypass
heights five and seven fill the short/intermediate range; height nine is a
solvable harder case near the height-ten memory boundary. All completed cases
have identical expansion counts under hmax and LM-cut; these inputs do not
show a guidance advantage from LM-cut. Single timings do not establish small
performance differences.

## Proposed benchmark pool

Together with the [first calibration](frozenlake-calibration-report.md), we now
have **15 distinct instances completed by both heuristics**. Keep these as a
calibrated pool rather than immediately freezing a paper selection.
A compact twelve-instance proposal is:

| Role | Proposed parameters | Front sizes |
|---|---|---|
| Open-room height control | width 5, heights 4,5,6, one stage | 2 each; height four uses different costs |
| Bypass height/cost control | heights 4,7,8,9, one stage | 2 each |
| Open-core composition | bypass height 4, two stages | 3 |
| Larger-front control | staircase size 6, stages 3,6,8,10 | 4,7,9,11 |

This preserves the height-five/six invariant-cost comparison and spans
milliseconds through two-minute searches. The omitted bypass heights five/six
and four-stage staircase remain useful calibration points. Memory-limited
cases should be an explicitly labeled hard tier, never treated as unsolvable.
The families are complementary: staircase stages scale front size without open
interiors, while open/bypass rooms add different forms of search difficulty.
PRP finds all tested constructions easy, so this is a quality-oriented BOAND*
study, not yet a diverse benchmark of satisficing-planner difficulty.

Before final selection, repeat chosen cases under identical conditions to check
variance, then review the desired balance of easy cases, front sizes and hard
cases. No campaign selection or frozen benchmark was changed in this round,
and no repetitions beyond the preflight/calibration runs were launched.

## Execution, provenance and validation

[Definition 2](../../../campaigns/journal_frozenlake_calibration/README.md) specifies
12 instances and at most 36 jobs: smaller height-four open stages, intermediate
bypass heights, and size-six staircases. Actual execution attempted 34 jobs,
with seed zero, one measurement each, three configuration workers, 600 seconds
per invocation and 6,000,000 KB virtual memory per job. Replay replaces a planner
within its worker, with a separate 120-second deadline and the same memory cap.
The previous campaign had finished before launch. Spot checks showed about
17 GB or more available system memory in observed busy phases; these are not
continuous peak measurements. Job memory failures do not indicate system-wide
RAM exhaustion.

Run provenance is in `runs/journal_frozenlake_calibration/2026-10-16-v2/` and
its sibling log. The fixed execution revision is `205c191`; input, planner-source
and PRP provenance checks passed on completion. Raw measurements, exact commands,
stderr, stats and replay outputs are preserved. The run used detached tmux
session `frozenlake-calibration` on server `boand-calibration`, which ended
when execution finished.

The generic replay preflight exceeded its 120-second deadline grounding the
staircase after BOAND* had completed search in 0.04 seconds. That failed
preflight is preserved under `outputs/frozenlake-calibration-dry-v2/` and is not
counted as a calibration job or planner failure. The staircase replay path now
uses applicable original-PDDL moves directly, follows every selected outcome,
and independently checks properness and costs. It does not use the predicted
front to reconstruct a policy. It agrees with generic replay on the open-room
preflight and has tests for strong, cyclic, wrong-cost and incomplete exports.
Other families retain the previous generic replay path.

Regenerate the detailed table with:

```bash
.venv/bin/python -m analysis.frozenlake_calibration_report \
  runs/journal_frozenlake_calibration/2026-10-16-v2 \
  outputs/frozenlake-calibration-report/followup-measurements.md
```

## Detailed measurements

Source revision: `205c191eb3e98829cd29f9627b7284484882a2d8`. Raw evidence: `runs/journal_frozenlake_calibration/2026-10-16-v2`.

One run per case, 600 seconds per invocation, 6,000,000 KB per job, three configuration workers. These measurements calibrate difficulty; they do not establish repeatable speedups.

| Instance | Planner | Proper export | Completed front | First proper marker, total s | Completion search s | Peak child RSS MiB | Costs |
|---|---|---|---|---:|---:|---:|---|
| corner-bypass-h5-k1 | PRP | valid | n/a | 0.078 | — | 15.8 | (7,∞) |
| corner-bypass-h5-k1 | hmax | valid | yes | 0.267 | 0.056 | 58.4 | (7,18); (10,16) |
| corner-bypass-h5-k1 | lmcut | valid | yes | 0.271 | 0.095 | 58.4 | (7,18); (10,16) |
| corner-bypass-h7-k1 | PRP | valid | n/a | 0.089 | — | 15.9 | (7,∞) |
| corner-bypass-h7-k1 | hmax | valid | yes | 1.561 | 3.097 | 165.9 | (7,22); (12,20) |
| corner-bypass-h7-k1 | lmcut | valid | yes | 1.554 | 3.099 | 165.1 | (7,22); (12,20) |
| corner-bypass-h9-k1 | PRP | valid | n/a | 0.097 | — | 16.9 | (7,∞) |
| corner-bypass-h9-k1 | hmax | valid | yes | 66.456 | 124.138 | 5152.9 | (7,26); (14,24) |
| corner-bypass-h9-k1 | lmcut | valid | yes | 66.189 | 123.745 | 5152.8 | (7,26); (14,24) |
| open-rooms-h4-k1 | PRP | valid | n/a | 0.077 | — | 15.2 | (6,∞) |
| open-rooms-h4-k1 | hmax | valid | yes | 0.386 | 0.233 | 61.1 | (6,19); (7,14) |
| open-rooms-h4-k1 | lmcut | valid | yes | 0.384 | 0.229 | 60.7 | (6,19); (7,14) |
| open-rooms-h4-k2 | PRP | valid | n/a | 0.129 | — | 18.9 | (18,∞) |
| open-rooms-h4-k2 | hmax | no_policy | memory_error | — | — | 5844.3 | — |
| open-rooms-h4-k2 | lmcut | no_policy | memory_error | — | — | 5844.0 | — |
| open-rooms-h4-k3 | PRP | valid | n/a | 0.228 | — | 22.1 | (30,∞) |
| open-rooms-h4-k3 | hmax | no_policy | memory_error | — | — | 5843.9 | — |
| open-rooms-h4-k3 | lmcut | no_policy | memory_error | — | — | 5844.0 | — |
| open-rooms-h4-k4 | PRP | valid | n/a | 0.252 | — | 25.1 | (42,∞) |
| staircase-n6-k10 | PRP | valid | n/a | 2.221 | — | 167.4 | (163,∞) |
| staircase-n6-k10 | hmax | valid | yes | 15.442 | 56.022 | 1348.8 | (163,326); (165,318); (167,310); (169,302); (171,294); (173,286); (175,278); (177,270); (179,262); (181,254); (183,246) |
| staircase-n6-k10 | lmcut | valid | yes | 15.864 | 56.707 | 1349.2 | (163,326); (165,318); (167,310); (169,302); (171,294); (173,286); (175,278); (177,270); (179,262); (181,254); (183,246) |
| staircase-n6-k3 | PRP | valid | n/a | 0.234 | — | 31.9 | (44,∞) |
| staircase-n6-k3 | hmax | valid | yes | 0.432 | 0.035 | 68.6 | (44,88); (46,80); (48,72); (50,64) |
| staircase-n6-k3 | lmcut | valid | yes | 0.422 | 0.041 | 66.3 | (44,88); (46,80); (48,72); (50,64) |
| staircase-n6-k4 | PRP | valid | n/a | 0.365 | — | 44.8 | (61,∞) |
| staircase-n6-k4 | hmax | valid | yes | 0.595 | 0.144 | 73.2 | (61,122); (63,114); (65,106); (67,98); (69,90) |
| staircase-n6-k4 | lmcut | valid | yes | 0.611 | 0.121 | 69.7 | (61,122); (63,114); (65,106); (67,98); (69,90) |
| staircase-n6-k6 | PRP | valid | n/a | 0.719 | — | 76.0 | (95,∞) |
| staircase-n6-k6 | hmax | valid | yes | 1.328 | 1.041 | 87.5 | (95,190); (97,182); (99,174); (101,166); (103,158); (105,150); (107,142) |
| staircase-n6-k6 | lmcut | valid | yes | 1.412 | 1.121 | 87.5 | (95,190); (97,182); (99,174); (101,166); (103,158); (105,150); (107,142) |
| staircase-n6-k8 | PRP | valid | n/a | 1.237 | — | 121.6 | (129,∞) |
| staircase-n6-k8 | hmax | valid | yes | 3.640 | 7.249 | 251.8 | (129,258); (131,250); (133,242); (135,234); (137,226); (139,218); (141,210); (143,202); (145,194) |
| staircase-n6-k8 | lmcut | valid | yes | 3.835 | 7.446 | 252.4 | (129,258); (131,250); (133,242); (135,234); (137,226); (139,218); (141,210); (143,202); (145,194) |

## Coverage and quality

- hmax: 11 attempted; 9 proper exports; 9 complete fronts; 1 explicitly skipped cases; 0 recorded dominated PRP policies.
- lmcut: 11 attempted; 9 proper exports; 9 complete fronts; 1 explicitly skipped cases; 0 recorded dominated PRP policies.
- PRP: 12 attempted; 12 proper exports; 0 complete fronts; 0 explicitly skipped cases; 12 recorded dominated PRP policies.

BOAND completion requires the exact expected front and replay of every export. Timeout incumbents count only when replayed. PRP completion is not a Pareto-front proof. Its first-certification marker is an internal claim: only the final exported policy is independently replayed. Infinite worst costs are not finite quality ratios. Peak RSS describes a child process, not combined process-tree memory.
