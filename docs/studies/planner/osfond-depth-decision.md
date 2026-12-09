# Choosing lookahead for a revised OS/FOND campaign

9 December 2026. Requested follow-up to the
[fixed-depth](osfond-lookahead-depth.md) and
[adaptive-depth](osfond-adaptive-depth.md) diagnostics. The user reports that
167 of 188 unfinished main AND/OR runs hit memory limits, with the other 21
hitting time limits. Those external main results were not imported here; this
study tests the resulting hypothesis with fresh local controls.

The hypothesis is that stronger lookahead can reduce retained policies enough
to offset its computation and cache costs. A smaller queue at a time limit is
insufficient evidence: it can also mean the heuristic prevented search progress.
Completed-front coverage, feasible partial fronts, memory and search work must
therefore be considered together. Main inputs, budgets and production defaults
remain unchanged during this study.

## Design and safety

Definition 1 (`0d2d842`) screens fixed depths 2, 4 and 6, plus iterative completed
backups with a 32-miss per-call work quota and maximum depth 6. The predetermined
sample consists of the upper-median numeric task of all 13 main domains at 1x
and 2x, plus the eight earlier diagnostic queries, deduplicated: 32 queries,
19 tasks and 128 jobs. Each gets 45 external / 40 cooperative whole-job seconds.
This screen has one observation per configuration/query and is exploratory.

Definition 2 (`ed8be27`) adds a looser quota of 256 with the same maximum depth 6
for the follow-up. It uses three fresh repeats, five configurations and
300 external / 295 cooperative whole-job seconds: 105 jobs. The seven query
identities are explicitly frozen in the run manifest before execution:

| Query | Budget level | Reason for the follow-up |
| --- | --- | --- |
| Blocksworld p8 | 1x | Fixed-depth guidance and memory gain in the screen |
| Icylake p08 | 2x | Large depth-six gain; weaker adaptive performance |
| Miner p6 | 1x | Depth-six regression and bound-evaluation overhead |
| Elevators p1 | 1x | Earlier depth-four gain and a potentially memory-limited control |
| Truck p8 | 2x | Previously observed deadline-sensitive overhead control |
| Elevators p8 | 1x | Rapid memory growth under every screened configuration |
| Beam Walk p4 | 1x | Rapid queue growth without an apparent guidance gain |

Selection uses the screen results, so the confirmation is a targeted follow-up,
not an independent holdout. Different limits are not pooled into timing estimates.
All runs use four workers, 6,000,000 KB virtual memory per job, fresh processes,
PYTHONHASHSEED=0 and the frozen main tasks. Preprocessing, checkpoints and replay
are charged to the cooperative whole-job allowance. Resident memory is measured
separately from the virtual memory cap.

The adaptive rules retain the last completed root backup if a local quota
interrupts a deeper attempt. Completed descendant cache entries are reusable;
interrupted backups are not cached or published. Global expiration still ends
the search. The quota counts new lookahead cache misses rather than seconds or
all operations, and cannot interrupt atomic cutoff work. Varying completed depth
preserves the separate admissible best/worst-loss bounds. It can select a bound
shallower than depth two; it is not guaranteed to dominate fixed depth two.

All settings use the same experimental adapter and checkpoint machinery. Its
extra state/budget estimate cache is common to the compared settings; this is
not a claim of identical overhead to the unwrapped production main worker.
No external-main timing is mixed into these local comparisons.

## Longer repeated results

Each successful entry below is the median search seconds across three completed
repetitions, including heuristic and checkpoint work and excluding preprocessing.
M means all three runs hit memory; T means all three reached the cooperative
time limit. Neither is treated as a completed timing.

| Query | Fixed 2 | Fixed 4 | Fixed 6 | Quota 32 / max 6 | Quota 256 / max 6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blocksworld p8, B9 | 168.213 | 26.393 | 17.444 | 168.100 | **8.072** |
| Icylake p08, B8 | M | T | **0.088** | 37.244 | 0.092 |
| Elevators p1, B13 | 117.984 | 0.777 | **0.382** | 0.564 | 0.390 |
| Miner p6, B9 | **23.729** | 39.593 | 83.955 | 38.350 | 66.974 |
| Truck p8, B6 | **8.798** | 9.958 | 10.355 | 9.934 | 10.624 |
| Elevators p8, B30 | M | M | M | M | M |
| Beam Walk p4, B32 | M | M | M | M | M |
| Completed /21 runs | 12 | 12 | 15 | 15 | 15 |

Search-work counts on completed cases are identical across repetitions for a
configuration. Timing ranges are small relative to the main effects: Blocksworld
quota256 takes 8.052–8.160 seconds versus 165.790–170.461 for fixed2; Miner quota256
66.533–67.837 versus 23.728–23.735 for fixed2. The regression is repeatable.
The full per-repetition CSV and raw counters preserve the remaining ranges.
No aggregate speedup is presented over this deliberately selected sample.

Median peak resident memory, MiB (M/T still denote incomplete searches):

| Query | Fixed 2 | Fixed 4 | Fixed 6 | Quota 32 / max 6 | Quota 256 / max 6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blocksworld p8, B9 | 2,184 | 459 | 143 | 2,186 | **116** |
| Icylake p08, B8 | 5,808 M | 4,317 T | **79** | 846 | **79** |
| Miner p6, B9 | **140** | 202 | 456 | 201 | 353 |

Blocksworld's peak OPEN drops from 58,003 (fixed2) to 2,198 (fixed6 and quota256).
Its expansions drop from 57,396 to 1,889 and 2,058 respectively. Quota256's
completed-depth choices are 3/4/5/6 on 7/13/6/37 new state/budget evaluations;
they vary within the task and are identical across repetitions.

Miner demonstrates the countervailing cost. Fixed6 retains only 118 open policies
at peak versus fixed2's 993, but uses substantially more memory. It caches 40,151
lookahead entries and 22,207 cutoff entries, versus 9,012 and 6,362 for fixed2.
Quota256 reduces these to 33,315 and 18,009, but still loses to fixed2 here.
A smaller queue alone is not evidence of lower memory or better performance.

All 15 Elevators p8 runs and all 15 Beam Walk runs hit memory. The former retains
only the stopping policy; the latter saves one nontrivial point. No tested
configuration solves these failures. Memory-limited work counts are unavailable
as final counters and are not replaced with the last checkpoint's smaller counts.

At the longer allowance, **all settings save the same utility points and
representative cost vectors on each of the seven queries**, across repetitions.
On Icylake the incomplete fixed2/fixed4 saved set matches the certified set from
the stronger settings. Much of the gain is therefore faster certification, with
less memory, rather than a different final set of incumbents. Equality on the two
universally incomplete stress queries does not establish front completeness.

The 128-job screen took 817.88 seconds and replayed 126 search policies; the
105-job confirmation took 2,639.96 seconds and replayed 120. Every job also
replayed its feasible stopping policy. There are no worker errors, numerical
contradictions or hard external kills. Source, input, package and backend guards
pass. All limited runs retain their status and replayed incumbents.

## Broad adaptive check and decision

The new quota256 rule is then run on all 32 original screen queries, using the
same 45/40-second allowance, in 202.83 seconds. It completes **16/32**, versus
13/32 for fixed2 and 15/32 for fixed4, fixed6 and quota32. Outside the seven
confirmation queries, it completes 12/25 versus 11/25 for each control.
Input hashes, resource limits, native/translator identity, packages and Python
match. Strict comparison accepts only the exact reviewed source pairs that add
the new adapter/configuration; planner, executor and replay sources match.
Completed fronts/representatives agree and partial incumbents contradict none.

The extra outside-query success is Doors p8/B18: quota256 completes in 39.643
search seconds, very near the 40-second cooperative whole-job deadline.
It returns (10,12), where the other screen runs have only the stopping policy.
A separate three-repeat five-setting check at 60/55 external/cooperative seconds
was therefore launched rather than treating this single near-deadline success as
robust superiority. All 15 boundary runs complete, with unchanged fronts/representatives. Median
search seconds are 43.631 (fixed2), 42.567 (fixed4), 42.449 (fixed6),
43.095 (quota32) and 42.064 (quota256). Counts are identical across each
configuration's repetitions. The extra screen completion is therefore sensitive
to the deadline and is not used as evidence of a robust coverage advantage.
This check takes 172.12 seconds and replays 15 search policies. Across all four
phases there are **280 comparison jobs, 292 search-policy replays and 280 stopping
policy replays**, with 3,832.80 seconds of execution (63.88 minutes), plus setup,
validation and analysis. All four run-integrity guards pass.

**Recommend quota256 with maximum depth six for the next versioned AND/OR
campaign setting.** Its complete-backup fallback preserves admissibility and
allows different depths within a task. On the repeated cases it retains the
large depth-six gains, reduces Blocksworld's cost below fixed6 and softens
Miner's fixed6 regression. Quota32 is too conservative on Blocksworld and
Icylake. Fixed4 misses the strong Icylake benefit even at the longer allowance.

This is a pragmatic configuration choice, not a claim that the quota or depth
is universally optimal. Miner still loses about 2.82x in search time and 2.52x
in RSS relative to fixed2; Truck loses about 21% in search time. Two memory-stress
queries remain unresolved under every setting. The development sample and
post-screen selection are explicit; short-screen gains near deadlines require
care. No inference of full 621-query coverage or external-machine speedup is
made. A revised main comparison must preserve the completed depth-two results
and declare the new parameter setting; the repeated constrained baseline should
use the same AND/OR setting when that comparison is run.

**No production default or main/baseline campaign definition was changed.** The
adapters remain diagnostic tools pending incorporation into the next campaign.
The original main's inputs, costs, budget grid and utility assignment are intact.

## Validation

Independent original-policy optima for 100 seeded small tasks and 500 budgets
check 2,000 bound pairs for the four screen rules and 2,500 for all five rules.
No bound exceeds its corresponding exact original-policy optimum. Deadline,
cache and per-call depth tests pass. All saved experimental policies are replayed.
Final relevant tests: **71 pass**. Fixed journal smoke passes **14/14** instances
and all **14** replayed policies, within its suite deadline; final raw gate:
`runs/journal_development/2026-12-09T18-35-22Z-smoke-0c984b44/`.
The earlier before/after gates also pass; logs are in the artifact directory.
Production/main source comparison against `ee3b771` remains empty.

## Artifacts and reproduction

- Screening: `runs/osfond_depth_decision/2026-12-09T17-31-48Z-869917a0/`.
- Confirmation: `runs/osfond_depth_decision/2026-12-09T17-46-34Z-ddb70fa2/`.
- Broad check: `runs/osfond_depth_validation/2026-12-09T18-31-20Z-20a771d2/`.
- Doors boundary check: `runs/osfond_depth_decision/2026-12-09T18-36-15Z-a7857287/`.
- Exports and oracle checks: `outputs/osfond-depth-decision/`.
- [Commands and campaign definition](../../../campaigns/osfond_depth_decision/README.md).

The custom analysis keeps completed timings separate from censored observations
and excludes last-checkpoint work counts from final-search summaries. Supplemental area analysis is explicitly version 2: compute dominated area
relative to the origin after including the stopping point, subtract the stopping
point's area U0^2, and divide by M^2-U0^2. The already-maximal case M=U0 gets one.
This counts risk/reward points whose worst utility is below the stopping utility;
using the stopping point as a lower rectangle reference would miss those gains.
Earlier preliminary area exports are superseded by `analysis-v2/`; raw search
records and all timing/coverage/cost measurements are unchanged. Exact saved
point sets remain the primary partial-front comparison. The supplemental score
does not certify an unknown front.

Broad cross-run comparison: `outputs/osfond-depth-validation/comparison/comparison.json`.
A companion local-machine snapshot records the i9-12900KF host and 32 GB RAM in
`outputs/osfond-depth-decision/local-machine.json`; it is not retroactively added
to raw manifests. All runs used the same local host; no external main run was
used as a timing control.
