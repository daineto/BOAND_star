# Parameterized quality families and initial calibration

> Supporting study · [Study index](../README.md) · [Earlier witnesses](icaps-tradeoff-screen.md) · [Upstream screening](fond-upstream-screen.md).

Four new parameterized generators provide a practical starting point for a
larger quality benchmark alongside FrozenLake. Of 24 calibrated candidates,
**22 have an identified two-point finite front**: 17 completed FD/LM-cut searches
and five additional cases with exact independent references but resource-limited
searches. Two Elevator cases remain unknown. This is evidence for developing a
larger collection, not a frozen or publication-ready suite.

Truck gives inexpensive quality examples, First Responders and Elevators give
useful difficulty variation, and Tires exposes a steep search boundary. A large
suite should preserve that distinction rather than count all generated inputs
as equally informative or equally independent observations.

## Generators and parameters

All commands use
[`quality_families`](../../../experiment_support/benchmark_generators/quality_families.py)
and preserve the original local domain PDDL byte for byte. Each fresh authoring
folder contains the domain, one problem and a generation record with parameters,
scope and content/source hashes. The reference front starts as null. No frozen
ICAPS input or existing suite is modified.

| Family | Parameters | Structural variation | Scope |
|---|---|---|---|
| First Responders | `distance`, `victims` | Hospital road length and shared-origin victim count | Local modified responder domain; one medical unit, bidirectional road, unlimited loading as allowed by existing actions |
| Deterministic-repair Tires | `detour`, `fallback` | Length of a stocked detour after a conditional shortcut and an independent stocked fallback | Initial carried spare; directed acyclic road network; `4 <= fallback <= detour` |
| Truck route choice | `risky`, `safe` | Number of spiky edges and deterministic alternative length | Local tires at risky arrivals, inactive truck; `risky+2 <= safe <= 2*risky` |
| Elevators | `width`, `shaft`, `floors`, `duplicates` | Shaft separation, two/three floors and endpoint coin multiplicity | Structured p06 variation; two elevators initially at floor two; `3 <= shaft <= width-3` |

Examples:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.quality_families responders outputs/responders-example --distance 2 --victims 2
.venv/bin/python -m experiment_support.benchmark_generators.quality_families tires outputs/tires-example --detour 5 --fallback 4
.venv/bin/python -m experiment_support.benchmark_generators.quality_families truck outputs/truck-example --risky 3 --safe 5
.venv/bin/python -m experiment_support.benchmark_generators.quality_families elevators outputs/elevators-example --width 8 --shaft 4 --floors 3 --duplicates 1
```

The responder generator varies the number of real treatment/transport subgoals,
not object names. It intentionally leaves action capacity assumptions unchanged.
The Tires generator extends the existing conditional-detour witness. The Truck
generator extends the stocked-shortcut witness; it must not be described as an
active truck-logistics benchmark. Elevators reproduces the p06 geometry at
`width=8, shaft=4, floors=3, duplicates=1`, with systematic object names.
`duplicates` counts additional endpoint coins beyond the five base coins;
those add collection goals, not merely unused objects. Only value one was
calibrated in this round.

## Calibration results

The predeclared grid contains six candidates per family. FD/LM-cut runs every
candidate; hmax repeats the first candidate from each family. Individual
searches have a deliberately short 15-second bound, 6,000,000 KB virtual memory,
two workers and hash seed zero. Timings below are one observation, not repeated
performance comparisons. Search time excludes preprocessing and policy replay.

| Family | Candidates | Independent complete references | Completed LM-cut searches | Known nonsingleton fronts |
|---|---:|---:|---:|---:|
| First Responders | 6 | 5 | 6 | 6 |
| Tires | 6 | 6 | 1 | 6 |
| Truck | 6 | 6 | 6 | 6 |
| Elevators | 6 | 0 | 4 | 4 |
| Total | 24 | 17 | 17 | 22 |

All 17 independent references have two finite pairs and all available completed
planner fronts agree. The five completed cases without independent full-front
references are supported by BOAND completion and original-PDDL replay of their
policies; replay checks feasibility, properness and costs, not Pareto
completeness independently.

![Finite front variation across four families](../../figures/quality-calibration/fronts.png)

Each line is one instance's front; intermediate points on the connecting line
are not attainable costs. Coincident fronts overlap. Dashed lines are exact
independent references whose BOAND search did not complete within 15 seconds.
Unknown fronts are omitted. All front coordinates and search measurements are
retained in the generated JSON/CSV.

### First Responders

| Hospital distance | Victims | Completed front | Search seconds |
|---:|---:|---|---:|
| 1 | 1 | `(1,5), (4,4)` | 0.0013 |
| 1 | 2 | `(2,8), (7,7)` | 0.0270 |
| 2 | 1 | `(1,6), (5,5)` | 0.0012 |
| 2 | 2 | `(2,9), (8,8)` | 0.2754 |
| 4 | 1 | `(1,8), (7,7)` | 0.0024 |
| 4 | 2 | `(2,11), (10,10)` | 7.1466 |

All policies pass replay. The distance-four/two-victim independent oracle
exceeded its bounds. Distance raises costs, but difficulty rises much more
strongly when it interacts with the second victim: generations rise from 3,738
to 32,273 to 577,890 for two victims at distances one, two and four. This is
promising for a mixture of easy quality examples and harder searches. More than
two victims remains uncalibrated.

### Deterministic-repair Tires

| Detour | Fallback | Exact front | LM-cut outcome |
|---:|---:|---|---|
| 4 | 4 | `(3,12), (4,9)` | Complete, 0.6063 s search |
| 5 | 4 | `(3,15), (4,9)` | 15 s timeout, no policy |
| 5 | 5 | `(3,15), (5,12)` | 15 s timeout, no policy |
| 6 | 4 | `(3,18), (4,9)` | 15 s timeout, no policy |
| 6 | 5 | `(3,18), (5,12)` | 15 s timeout, no policy |
| 6 | 6 | `(3,18), (6,15)` | 15 s timeout, no policy |

The tradeoff persists across every sampled setting. These are known-solvable
hard cases, not unknown solvability or unsolvability. Peak recorded planner RSS
for timed-out cases is approximately 1.2–2.0 GiB; none reaches the virtual-memory
limit during this short run. Terminal expansion/generation counts are unavailable
because those executions emit no terminal statistics. Their final completion
cost at the intended 600-second limit remains unmeasured.

### Truck route choice

| Risky edges | Safe length | Exact and completed front |
|---:|---:|---|
| 2 | 4 | `(3,5), (4,4)` |
| 3 | 5 | `(4,7), (5,5)` |
| 3 | 6 | `(4,7), (6,6)` |
| 4 | 6 | `(5,9), (6,6)` |
| 4 | 7 | `(5,9), (7,7)` |
| 4 | 8 | `(5,9), (8,8)` |

All searches finish in roughly 0.0012–0.0019 seconds, with 14–54 generations and
maximum open size two. This family varies quality tradeoffs but does not yet
provide meaningful BOAND search difficulty.

The construction also gives a direct front argument: the root chooses one of
two disjoint forward routes. The risky route has `r` spiky edges, followed by one
normal goal edge. Each spiky arrival has exactly one local tire, so best cost is
`r+1` and worst cost is `2r+1`. The safe route has deterministic cost `s`.
There is no return edge or truck move, and no other route-changing action.
Thus the stated parameter restriction makes `{(r+1,2r+1),(s,s)}` a two-point
front. Independent oracle checks confirm the six sampled cases. Increasing
route length alone should not be advertised as a search-hardness mechanism.

### Elevators

| Width | Left shaft | Floors | Complete front or limitation | Search seconds |
|---:|---:|---:|---|---:|
| 7 | 3 | 2 | Timeout; front unknown, no policy | — |
| 7 | 3 | 3 | Timeout; front unknown, no policy | — |
| 8 | 4 | 2 | `(20,27), (22,22)` | 0.6990 |
| 8 | 4 | 3 | `(20,27), (22,22)` | 3.3316 |
| 9 | 4 | 2 | `(21,29), (23,23)` | 1.1548 |
| 9 | 4 | 3 | `(21,29), (23,23)` | 5.2620 |

None of these full-graph independent references completes under the small
oracle limits. Exported policies from completed searches all pass original-PDDL
replay. Two versus three floors preserves the front in the completed width-eight
and width-nine pairs while increasing search work: width eight grows from
87,777 to 294,164 generations; width nine from 126,194 to 444,119. This supports
an effort-control axis alongside the cost variation from width. The width-seven
failures show that smaller geometry need not be easier. The four successful
cases provide two distinct fronts, not four distinct cost landscapes.

## Proposed larger selection matrix

The next authoring pool can target the following **120 candidates**, before
adding up to twelve existing singleton/unsolvable anchors from other ICAPS
domains. This is a proposal for further calibration, not authorization to launch
a full campaign or a claim that 120 suitable instances are already validated.

| Group | Proposed candidate pool | Count | Selection question |
|---|---|---:|---|
| FrozenLake | Stratify existing families by front size, cost scale and difficulty; about 32 nonsingleton cases plus eight controls | 40 | Cover the existing independent axes without letting one family dominate |
| First Responders | Distances 1–6 crossed with victim counts 1–4 | 24 | Locate the usable difficulty band beyond two victims |
| Tires | All `4 <= fallback <= detour <= 8`, plus `(9,4)` | 16 | Distinguish moderate cases from a dedicated resource-limited tier |
| Truck | All legal safe lengths for risky count 2–7; risky count 8 with safe lengths 10, 13, 16 | 24 | Sample tradeoff gaps and cost scale; retain its easy quality role |
| Elevators | Widths 8–11, shaft positions 4/5, floors 2/3; fixed endpoint multiplicity one | 16 | Confirm front persistence and cost/effort variation |

Aim for **at least two-thirds nonsingleton instances in the eventual frozen
quality suite**, while retaining all resource failures and unsuccessful
constructions in the calibration record. Larger parameter combinations remain
conditional on validation. Do not fill quotas with renamed problems, unused
objects, or many near-identical easy instances. Report domain-balanced results
alongside pooled coverage so a large easy Truck stratum cannot dominate.

Choose the main selection from structural features and calibrated difficulty
before inspecting competitor quality results. Keep known-solvable resource-limit
cases separate from unknown fronts and unsolvable controls. If Tires or larger
Responder instances are mostly beyond the campaign budget, reduce that stratum
or refine its construction rather than present an arbitrary grid as a balanced
benchmark. Keep focused scalability sweeps separate from this mixed collection.
The full frozen ICAPS suite remains the broad historical comparison.

## Reproduction and validation

The [campaign guide](../../../campaigns/journal_quality_calibration/README.md)
records the predeclared grid, commands, bounds and native provenance.
The four-anchor smoke run at
`runs/journal_quality_calibration/2026-11-26-smoke/` contains eight jobs:
six complete searches and two Elevator timeouts; twelve exported policies pass
replay. This smoke does not pass an all-searches-complete gate. No planner code
was changed or retained based on those results. Definition 2 replaces only the
Elevator smoke/hmax anchor with the width-eight/two-floor case; its eight-job
smoke at `runs/journal_quality_calibration/2026-11-26-smoke-v2/` completes seven
searches and replays fourteen policies. The Elevator LM-cut search completes,
but hmax times out again. Definition 3 keeps LM-cut on all four anchors and
hmax on the three inexpensive non-Elevator anchors. Its seven-job smoke at
`runs/journal_quality_calibration/2026-11-26-smoke-v3/` completes all searches
and replays all fourteen policies. The three hmax anchors agree with LM-cut. The Elevator full-front oracle remains bounded
out, so its current validation is BOAND completion plus original-PDDL policy replay.

The main definition-1 run at `runs/journal_quality_calibration/2026-11-26-v1/` contains 28 jobs:
24 LM-cut and four hmax anchors. Twenty complete; eight time out. All **40
exported policies pass original-PDDL replay**. The three completed hmax anchors
match LM-cut and their independent references; the Elevator hmax anchor times
out. No crashes, memory-limit exits or incorrect known costs occur. Timed-out
executions have no policy; their absence does not establish unsolvability.

References run sequentially, with two seconds per graph/oracle phase, ten
seconds wall, 2,000 states, 100,000 candidate bindings, 20,000 path nodes and the
same virtual-memory cap. Bounds produce unknown results. The input/source
snapshot, native binary/translator provenance and final integrity checks are
retained. Final dry-run manifests preserve all 24 selected input hashes,
identities, configurations and limits. Eight generator/original-replay tests
pass, including exact changed-parameter references, parameter rejection,
overwrite protection and original-domain preservation.

Regenerate summary JSON, CSV and the figure with:

```bash
.venv/bin/python -m analysis.quality_calibration_report \
  runs/journal_quality_calibration/2026-11-26-v1 outputs/quality-calibration-report-new
```

Reproducing the definition-1 execution exactly uses its recorded source snapshot;
the current definition-3 runner changes the smoke Elevator anchor and omits
its resource-limited hmax confirmation, preserving all 24 LM-cut calibration
inputs and limits. Earlier definitions and failed checks remain in their
original run directories.

The analysis command accepts only a finished run and a fresh output folder. Current
analysis is in `outputs/quality-calibration-report/`. The reviewed figure is
copied byte for byte under `docs/figures/quality-calibration/`, with its source
and hash in the figure manifest. These measurements support benchmark design;
they do not compare heuristic speedups or establish a universal front formula
for Responders, Tires or Elevators.
