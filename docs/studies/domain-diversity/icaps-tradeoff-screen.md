# Tradeoff screening of the ten other ICAPS domains

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The bounded 2026-10-16 screen finds **two-point examples in seven of the ten
non-FrozenLake domains**, using the original domain PDDL byte for byte. Four
small new examples have two finite pairs. A fifth domain, Elevators, already
has a validated finite two-point front in the historical ICAPS collection.
Other small witnesses combine a cyclic policy with a finite alternative.

Some problems broaden the original generator's topology or goal selection.
Unchanged actions do not imply membership in the original restricted instance
family. These are witnesses and qualified limitations, not scalable families
or a finalized multi-domain suite.

## Findings by domain

Costs are `(best,worst)`; infinity denotes a proper cyclic policy. The ten new
core references are exact independent original-PDDL fronts. Both native BOAND*
heuristics reproduce them and every exported policy passes replay.

| Domain | Small screened front | Mechanism and scope | Recommendation |
|---|---|---|---|
| First responders | `(1,5), (4,4)` | On-scene treatment may fail; hospital treatment is deterministic. One victim/unit, two locations. | Strong finite-pair candidate; existing instances also suffice. |
| Deterministic-repair Tires (`st_tires`) | `(3,12), (4,9)` | Initially carried spare permits a shortcut; losing it early requires a stocked detour. | Finite pair; explicitly record the initial spare. |
| Tireworld-Truck | `(3,5), (4,4)` | Two spiky edges with local tires versus a longer normal route. Truck is inactive in this minimal example. | Finite pair; tests route/repair choices, not active truck logistics. |
| Chain of Rooms | `(4,6), (5,5)` | Short route with uncertain light/unlock steps versus an unlocked detour. General graph and target-room visitation, not the original visit-all chain. | Finite pair, subject to accepting the broader task family. |
| Elevators | `(2,∞), (8,8)` | Gate shortcut resets to the start; a two-lift route avoids it. Existing `p06` also has `(20,27), (22,22)`. | Prefer existing finite-pair example; keep tiny cyclic/finite control. |
| Beam Walk | `(3,∞), (4,7)` | Short branch lacks a recovery ladder; longer branch has ladders throughout. Backward edges reverse forward edges, but the beam network branches. | Cyclic/finite witness under broader topology. |
| Doors | `(2,∞), (3,3)` | Initially closed final door, return corridor and optional key collection. Original generator is a directed chain. | Cyclic/finite witness with broader topology/initial assignment. |
| Islands | `(2,2)` control | Proper policies cannot take lethal swimming outcomes; other actions are deterministic. | Structural singleton for ordinary person-alive goals. |
| Tireworld (retrying repair) | `(2,∞)` control | Necessary repair has a no-change outcome and unbounded worst cost. | Structural singleton for the ordinary single destination goal. |
| Exploding Blocksworld | `(2,2)` control; no tradeoff found | Forty exact three-block samples; larger graph checks bounded out. | Unresolved, not an impossibility claim. |

## Existing ICAPS examples already worth retaining

Completed costs and per-policy validation records were reviewed for both native
heuristics. Nonsingleton fronts already occur in First Responders and Elevators:

| Domain / instance | Complete front | Evidence |
|---|---|---|
| First responders `p_2_2` | `(2,6), (5,5)` | hmax and LM-cut; stored valid replay |
| First responders `p_2_3` | `(5,10), (9,9)` | LM-cut; replay repeated against original PDDL here |
| First responders `p_3_1` | `(2,7), (6,6)` | hmax and LM-cut; stored valid replay |
| First responders `p_3_2` | `(4,8), (6,6)` | hmax and LM-cut; stored valid replay |
| First responders `p_4_1` | `(1,5), (4,4)` | hmax and LM-cut; stored valid replay |
| First responders `p_6_1` | `(2,∞), (4,4)` | hmax and LM-cut; stored valid replay |
| Elevators `p06` | `(20,27), (22,22)` | LM-cut; replay repeated against original PDDL here |

Elevator `p06` took about 3.17 seconds of search in the historical LM-cut run;
this is not a new timing measurement. Evidence comes from
`runs/journal_icaps_comparison/2026-10-09T12-43-05Z-paper-05dc1b6e/`.
The original global report retains its separate failure/validation limitations;
this review relies on the relevant individually valid entries.

## Structural limits and their assumptions

**Islands, usual goal including person-alive.** Every swim has an outcome that
permanently deletes `person-alive`. A proper policy therefore cannot swim.
Remaining actions are deterministic: a proper stationary policy follows one
finite path, with equal best and worst costs. A shortest such path dominates
longer ones. This proves a singleton when solvable under that goal restriction,
not for arbitrary goals involving other predicates.

**Tireworld, usual goal vehicle-at destination.** Repair can leave the state
unchanged, so any policy that must repair before its goal has infinite worst
cost. An initially satisfied goal has the empty policy. A ready vehicle with a
direct road to its goal has the dominating one-step policy, even if it becomes
flat at the goal. Otherwise a proper solution must cope with a flat at an
intermediate location, so all solutions have infinite worst cost; minimizing
best cost leaves one pair. This argument uses the original retrying repair,
not the deterministic repair in `st_tires`.

**Original linear Beam Walk.** With only the starting ladder and an up-at-the-end
goal, a fall requires return and retry, giving unbounded worst cost. The shortest
favorable walk dominates. Our branched network with additional ladders is outside
that restriction.

**Original linear Chain of Rooms.** Starting in the first room with required
doors locked and lights off, visiting all n rooms needs one light action and
one move per doorway in the favorable case, plus an unlock per doorway in the
adverse case. Monotone traversal attains both lower bounds:
`(2(n−1),3(n−1))`. Backtracking cannot improve them. Our example changes the
graph and which rooms must be visited.

**Original directed-chain Doors.** Intermediate closed doors can be crossed
without a key, while the final closed door cannot. In the standard chain with
at least three locations, entering the penultimate room may close the final
door. Without a return path, a proper policy must collect the key initially,
then follow the fixed route. One finite pair dominates. The return-corridor
witness is outside that restriction.

## Exploding Blocksworld remains unresolved

A seed-zero sample used valid stacks, empty hand, intact table/blocks, initially
undetonated blocks and positive full-arrangement goals. Forty three-block pairs
completed the independent check: 26 singleton fronts with finite best=worst,
and 14 unsolvable cases. Twenty four-block pairs exceeded the initial graph
bounds; those results are unknown, not oracle unsolvability proofs.

Three four-block follow-ups completed no-policy searches with FD/hmax. Their
unsolvability is a planner result, without an independently completed graph
reference here. None of these finite samples proves that this domain cannot
support tradeoffs. Different goals, detonation patterns and larger arrangements
remain insufficiently explored. Stop this domain here unless it becomes needed.

## Planner confirmation and PRP quality

| Configuration | Jobs | Completed searches | Replayed policies |
|---|---:|---:|---:|
| FD/hmax | 13 | 13, including three four-block no-policy completions | 17 |
| FD/LM-cut | 10 | 10 | 17 |
| PRP | 10 | Not a front-completion claim | 10 |

All **44 exported policies passed original-PDDL replay**. Both BOAND*
configurations match the exact independent fronts on all ten core cases.
No planner timed out or exhausted memory. The four separately rechecked archived
policies are not new planner executions and are not included in this total.

PRP returned proper policies on all core cases. Nine lie on the reference
front: short cyclic choices in Doors, Beam Walk and the small Elevator case;
`(5,5)` in Chain of Rooms; `(3,12)` in `st_tires`; `(3,5)` in Tireworld-Truck;
and the three singleton controls. Only the First Responder result `(1,∞)` is
dominated, by `(1,5)`. These are useful complements to FrozenLake's more frequent
dominated PRP policies. One returned point does not confer BOAND*'s guarantee
of computing the complete front.

## Reproduction and validation

The [screening guide](../../../campaigns/journal_domain_screening/README.md)
records settings and scope. Generate the exploratory inputs with:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.domain_tradeoffs outputs/domain-screen-candidates
```

The [generator](../../../experiment_support/benchmark_generators/domain_tradeoffs.py)
supplies ten core constructions and three four-block follow-ups. Each domain
group has one shared original domain and an `instances/` directory. This is
not a newly frozen benchmark selection. No original ICAPS input, published
result, domain action, planning objective or solution semantics changed.

The independent reference builder uses original PDDL, typed bindings and the
existing interpreter, without either planner grounder. It builds the reachable
graph, merges terminal goals and applies the independent favorable-path/minimax
policy oracle. It requires flat types and positive initial facts. Core limits:
five seconds per graph/oracle phase, 2,000 graph states, 100,000 candidate
bindings and 100,000 policy-path nodes. Initial Blocksworld sampling used one
second per phase, 1,500 states and 10,000 path nodes. Bounded-out references
are unknown; partial fronts are never accepted. Goal merging means model-node
counts can differ from the count of distinct original goal states.

Planner limits were two workers, 30 seconds/invocation and 6,000,000 KB/job,
seed/hashseed zero, one observation each. Replay replaces a planner within its
worker, with a separate 120-second bound and the same memory cap. The tiny cases
are not timing-speedup benchmarks. No other campaign ran concurrently.

Original executions are in
`runs/journal_domain_screening/2026-10-16T08-42-17Z/`, revision `ceaf464`.
The legacy-grounder replay failed on Tireworld-Truck because native exports
omitted inactive `truck-at s`, while the legacy state key retained it. Native
costs already matched the independent reference; direct original-PDDL replay
confirmed both policies. This was a representation mismatch in replay, not
evidence of a planner bug. Original failed validation artifacts are preserved.

Revalidation is in `runs/journal_domain_screening/2026-10-16T08-46-02Z/`,
revision `9f73a36`. All 33 executions were reused after checking planner hashes,
PRP provenance, input hashes, expected costs and limits. Original requests and
timings are preserved, with `reused_from` recorded. No planners were rerun for
this step. Every export was checked again against full original-PDDL states:
observed positive/complement literals choose actions, but applicability, goals
and all outcomes use the original facts. Omitted irrelevant facts do not excuse
inapplicable choices or improper regions. Tests cover omitted facts, complement
literals, wrong applicability and improper cycles. Final provenance checks passed.

Archive inventories, initial Blocksworld inputs/results/logs, source copies and
archived-policy replays are in `outputs/domain-tradeoff-screen/`. The initial
discovery source evolved during this session; final core references and planner
confirmation have pinned source snapshots in the run directories. The bounded
sample is not exhaustive over valid instance structures. No full ICAPS campaign
or scalable-family pilot was run.

## Recommended stopping point

Retain the four small finite-pair constructions as candidates, reviewing the
broader goal in Chain of Rooms and inactive truck in the minimal truck example.
Use existing finite Elevator and First Responder examples where possible. Keep
branched-beam and return-door cases optional if the paper accepts their broader
topologies. Do not force tradeoffs into Islands or ordinary Tireworld, and keep
Exploding Blocksworld explicitly unresolved. A small mixed selection can follow;
there is no need to develop another FrozenLake-sized scalability pilot.
