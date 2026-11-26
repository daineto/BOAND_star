# Multi-domain quality calibration

Definition 3 is a bounded exploratory calibration of four parameterized
families. It does not freeze a paper suite, expand ICAPS inputs or change
planner semantics. All domain files are copied byte for byte from the local
ICAPS collection. The generator is
`experiment_support.benchmark_generators.quality_families`.

The predeclared `calibration` profile contains 24 distinct candidates:

- Responders: hospital road distance 1, 2 or 4; one or two initially injured
  victims at the shared origin; one medical unit (six cases).
- Deterministic-repair Tires: `(detour,fallback)` lengths `(4,4)`, `(5,4)`,
  `(5,5)`, `(6,4)`, `(6,5)`, `(6,6)`; initially carried spare (six cases).
- Truck: `(risky,safe)` route parameters `(2,4)`, `(3,5)`, `(3,6)`, `(4,6)`,
  `(4,7)`, `(4,8)`; one stocked tire at each risky arrival; inactive truck
  (six cases).
- Elevators: `(width,left shaft)` `(7,3)`, `(8,4)`, `(9,4)` crossed with two or
  three floors; right shaft at the last position; structured p06 coin/gate
  layout with one extra coin on the right endpoint (six cases).

`smoke` selects the first Responders, Tires and Truck cases, plus Elevator
`width=8, shaft=4, floors=2`. Both profiles run LM-cut on every selected input
and hmax on the three inexpensive non-Elevator anchors: 27 jobs for calibration,
7 for smoke. Resource limits are two workers, 6,000,000 KB virtual memory per
job and 15 seconds per planner invocation, hash seed zero. Replay replaces the
planner within the same worker and has a separate 120-second limit. Resource
failures are recorded as incomplete, never unsolvable. A resource-limited smoke
anchor remains a difficulty observation, not a passed correctness gate.

Before planners, independent original-PDDL references run sequentially in bounded
children: two seconds per graph/oracle phase, ten seconds wall, 2,000 states,
100,000 bindings, 20,000 path nodes and the same memory cap. The worker from
`analysis.fond_upstream_screen` supplies this interface; it does not require or
read an upstream checkout in worker mode. Complete references become exact
expected fronts; bounded-out references remain unknown. Completed BOAND fronts
must match available references. Every exported BOAND policy is replayed against
original PDDL, including properness and costs; incorrect replay fails the run.
A completed search without an independent front is planner evidence only.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_quality_calibration.run \
  --directory outputs/quality-dry --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_quality_calibration.run \
  --directory runs/journal_quality_calibration/example-smoke --profile smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_quality_calibration.run \
  --directory runs/journal_quality_calibration/example
```

Each command requires a fresh destination. Dry runs generate the same input
manifest but launch neither oracles nor planners. The initial manifest records
all inputs, hashes, generator parameters, settings, source copies and native
build/translator provenance. `resolved-entries.json` records references used by
execution. Planner sources, native provenance and selected input hashes are
checked again at completion. Do not run concurrently with another campaign.

Single-instance authoring uses one consistent command family:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.quality_families responders outputs/responders-demo --distance 2 --victims 2
.venv/bin/python -m experiment_support.benchmark_generators.quality_families tires outputs/tires-demo --detour 5 --fallback 4
.venv/bin/python -m experiment_support.benchmark_generators.quality_families truck outputs/truck-demo --risky 3 --safe 5
.venv/bin/python -m experiment_support.benchmark_generators.quality_families elevators outputs/elevators-demo --width 8 --shaft 4 --floors 3 --duplicates 1
```

Authoring refuses overwrite and writes the original domain, one problem and
`generation.json`. References start as null; a generator parameter does not
certify a nonsingleton front. These exploratory standalone folders may be
consolidated later using a verified shared-domain manifest when a collection
is frozen. Retain unknown/resource-limited and rejected calibration results.

Definition 1 used `width=7, shaft=3, floors=2` as the Elevator smoke/hmax
anchor. Both heuristics timed out on it. Definition 2 replaces that anchor
with the completed width-eight/two-floor case; the 24 LM-cut calibration inputs,
limits and generator semantics are unchanged. Historical definition-1 manifests
and source snapshots remain intact. The report records those earlier results
separately from the subsequent anchor checks.

Definition 2 still timed out on the replacement Elevator anchor with hmax,
although LM-cut completed it. Definition 3 retains that LM-cut anchor and omits
the resource-limited Elevator hmax confirmation. It has seven smoke jobs and
27 calibration jobs. Earlier failed/resource-limited anchor runs remain intact;
this is an explicit profile revision, not evidence of hmax/LM-cut equivalence.

## Definition 4 follow-up

The separate `followup` module calibrates 17 predeclared FD/LM-cut jobs at
60 seconds/job, 6,000,000 KB/job and two workers, seed/hash seed zero. It does
not launch the proposed 120-case pool or add hmax confirmation jobs. It uses
the same independent reference limits, original-PDDL replay and provenance
checks as the initial calibration.

| Family | Parameters | Jobs |
|---|---|---:|
| Responders | `(distance,victims)` = `(1,3)`, `(2,3)`, `(1,4)`, `(3,2)`, `(5,2)`, `(6,2)` | 6 |
| Tires | `(detour,fallback)` = `(5,4)`, `(5,5)`, `(6,4)` | 3 |
| Truck | `(risky,safe)` = `(5,7)`, `(6,8)`, `(8,10)`, `(8,16)` | 4 |
| Elevators | Widths 10/11 crossed with floors 2/3, shaft 4, endpoint multiplicity one | 4 |

The Tires jobs retry three identical inputs from the 15-second calibration with
a longer budget. The other fourteen inputs are new. Retain both observations;
this is difficulty calibration, not a timing-speedup comparison. Three/four
victims test whether the proposed responder expansion is usable; the remaining
two-victim distances bracket the previously completed distance-four case.
Truck and Elevators extend the earlier cost/effort axes. Resource-limited and
unknown outcomes remain in the record, without a claim of unsolvability.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_quality_calibration.followup \
  --directory outputs/quality-followup-dry --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_quality_calibration.followup \
  --directory runs/journal_quality_calibration/example-followup
```

The shared controller now accepts explicit case/limit/confirmation definitions;
its existing definition-3 smoke and calibration defaults are unchanged. Before
and after the controller refactoring, run the seven-job smoke and compare
completion, exported costs and replay. Run long remote calibration in a
persistent session, keeping planner and recorded controller sources fixed.

The first definition-4 attempt, `2026-11-26-followup-v4`, was interrupted
after an external planner kill and identification of another active planning
campaign. It is not a finished calibration. Its raw outcomes and interruption
record are preserved. Do not run concurrently or resume it under changed source
hashes; use a fresh directory during an exclusive campaign window. The initial
executor submits its queue eagerly and waits for active/queued work when an
unexpected future fails; improve cancellation before another long run.
