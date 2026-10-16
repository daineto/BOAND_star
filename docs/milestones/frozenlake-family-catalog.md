# FrozenLake pilot families and generators

> Milestone summary · [Documentation index](../README.md).

The pilot produced several complementary families, rather than one replacement
benchmark. All retain the original FrozenLake PDDL domain. None is a finalized
journal selection, and generating a candidate does not add it to a campaign.
Costs below are `(best, worst)` for proper strong or strong-cyclic policies;
cyclic worst cost is infinity. A stage is one repeated room or route-choice
section, connected to the next through a constrained corridor.

The approved [first diversity suite](frozenlake-diversity-suite.md) selects 16
mixed instances from these families and controls, with a frozen manifest and
validated three-planner run. It is separate from future controlled scalability
sweeps; the exploratory generators remain available beyond that selection.

## What the families let us evaluate

The pilot now supports complementary controlled studies, rather than a single
notion of “larger problem.” The main question and the observation to report
should be explicit for each sweep:

| Evaluation aspect | Best construction / parameter sweep | What to hold fixed | What to measure |
|---|---|---|---|
| Pareto-front cardinality | Staircase stage count k | Staircase size n | Completion coverage/time, time to each new nondominated pair, generated/expanded policies and memory; front has exactly k+1 points. |
| Difficulty with unchanged optimal costs | Width-five open-room height h≥5, one stage | Width, ports, stage count and local front `(6,20),(7,15)` | Search work, first-policy/completion time and memory; additional height does not change the answer. |
| Cost levels and magnitude of the tradeoff | Corner-bypass height h | Stage count k | Returned cost pairs and the best-cost sacrifice required to reduce worst cost, alongside search effort. |
| Combined front-size and cost scaling | Corner-bypass h and k, one sweep at a time | Hold h while varying k, then hold k while varying h | Front cardinality, cost-pair changes and resource boundaries. This is the most flexible single construction, but currently has a short completed stage sweep. |
| Open interiors and composition | Repeated 3×4 open rooms | Local layout and corridor interfaces | Cost/front composition and frontier growth in an open geometry; compare with narrow staircase stages without claiming matched intrinsic difficulty. |
| Finite versus cyclic guarantees | Recovery rooms, height and tail choice | Shared recovery geometry | Whether policies are proper, finite/infinite worst cost, and which tradeoffs the planner returns. |
| Heterogeneous local choices | Mixed A/B rooms | A/B geometry and connector rules | Which combinations remain nondominated; heterogeneous stages need not multiply front cardinality. |
| Singleton and failure controls | Top-entry, open, staggered, random and barrier layouts | Explicit dimensions and seed | Correct handling of singletons, obstacles, pits and unsolvability; no broad front-size promise. |

These parameters do not isolate all computational effects. More stages also
increase map and policy size; greater height adds states and possible policy
assignments. Report the proved cost/front relationship separately from observed
runtime scaling. The families preserve movement semantics but do not all have
the same local geometry or boundary ports.

### What the calibration supports today

The [first calibration](../studies/frozenlake/frozenlake-calibration-report.md) and
[follow-up](../studies/frozenlake/frozenlake-calibration-followup.md) provide 15 distinct instances
completed by both native heuristics under 600 seconds and 6,000,000 KB per job.
They span two to eleven Pareto points and search times from milliseconds to
about two minutes. These are single-run calibrations, not repeated timing wins.

- **Staircase:** ten stages completed with eleven Pareto points in about
  56 seconds of search. It offers the broadest verified completed front sweep.
- **Corner bypass:** single-stage height nine completed in about 124 seconds;
  height-four two-stage rooms completed with three points. Three/four stages
  hit the memory limit, so a general formula does not imply feasible computation
  of every generated front.
- **Width-five open rooms:** one stage completed through height six; tested
  heights seven/eight and two-stage rooms at heights four/five exhausted memory.
  The height≥5 invariant-cost sweep remains distinct from the height-four costs.
- **Quality comparison:** PRP returned proper cyclic policies with minimum best
  cost but infinite worst cost on all calibrated cases; every one is dominated
  by a finite reference policy with the same best cost. These families currently
  challenge BOAND* more than PRP's satisficing search.

The follow-up proposes a twelve-instance subset, not a finalized paper suite.
Memory-limited cases are resource failures, not unsolvability. The separate
[memory diagnosis](../studies/frozenlake/frozenlake-memory-diagnostics.md) motivates a
[deferred compact-policy-storage attempt](../algorithm-roadmap.md) when algorithm
work resumes; it does not change the benchmark definitions.

## Family summary

| Family / common command name | Parameters | Quality and difficulty controls | Evidence and limitations |
|---|---|---|---|
| Original corner / `corner` | Height; width defaults to 3 | For width 3, front `(1,2h+1), (h+1,2h−1)`: two finite tradeoffs whose costs change with height. Search effort increased sharply in our probes. | [Pilot report](../studies/frozenlake/frozenlake-pilot-report.md); tested heights, not a general guarantee for other widths. |
| Recovery routes / `recovery` | Height ≥5; cyclic or pit tail | Three points in evaluated cases: `(1,∞)` for cyclic tail or `(2,∞)` for pit tail, plus `(3,2h−1), (h,2h−3)`. Height scales finite costs; front size stays three. | [Recovery report](../studies/frozenlake/frozenlake-recovery-report.md). Heights 5,6,7,8,10 completed under both heuristics; independent exhaustive references at height 5. Formula at arbitrary heights is not established by those runs. |
| Narrow staircase / `staircase` | Stages k≥1; even size n≥6 | Exactly k+1 finite points; size changes costs and stage count changes front size. Narrow routes rather than open rooms. | [Composition proof](../studies/frozenlake/frozenlake-stage-composition.md), [scaling report](../studies/frozenlake/frozenlake-scaling-report.md). |
| Staged open rooms / `open-rooms` | Width ≥2, height ≥3, stages ≥1 | General geometry generator. The verified 3×4 room has two points; repeating it gives k+1 points. Arbitrary dimensions may instead yield a singleton or only cyclic policies. | [Composition](../studies/frozenlake/open-room-composition.md), [generator guide](../studies/frozenlake/frozenlake-room-generator.md). |
| Height-invariant-cost open rooms / `open-rooms --width 5` | Height h≥5; stages k≥1 | Local front `(6,20), (7,15)` is independent of height. Stage count gives k+1 points. Increasing height added substantial BOAND* effort in probes, while PRP remained largely unaffected. This is a distinct benchmark use of the open-room geometry. | [Width-five proof and measurements](../studies/frozenlake/frozenlake-width5-family.md), [PRP checks](../studies/frozenlake/prp-width5-report.md). Timing is measured evidence, not a monotonic runtime theorem. |
| Mixed open rooms / `mixed-rooms` | Sequence of A=3×4 and B=5×4 | Heterogeneous control. Two choices per room do not imply all combinations have distinct nondominated costs; AB has three points rather than four. | [Follow-up report](../studies/frozenlake/open-room-followup-report.md); no general front-size formula for arbitrary sequences. |
| Corner with outside bypass / `corner-bypass` | Height h≥4; stages k≥1 | Exactly k+1 finite points. Height increases costs and the best-cost sacrifice between the two local choices. Combines the two intended scaling controls. | [Construction, proof and checks](../studies/frozenlake/frozenlake-corner-ports.md). Open 3-column core plus separating wall and outside bypass, not a fully open 5-column room. Independent/compositional checks cover more cases than completed BOAND* runs; calibration exposes memory-limited larger cases. |
| Top-entry control / `top-entry` | Height ≥3; width fixed at 5 | For h≥4, singleton `(ceil(h/2)+4,h+9)`; height 3 has `(6,∞)`. Useful control, not a growing-front family. | [Certificate and PRP report](../studies/frozenlake/frozenlake-top-entry-report.md). |
| Other controls / `open`, `staggered`, `random`, `barrier` | Width, height; random seed | Original pilot controls for singleton fronts, obstacles, pits and unsolvability. No general multi-point guarantee. | [Pilot report](../studies/frozenlake/frozenlake-pilot-report.md). Barrier is intended as an unsolvable control at the pilot dimensions, not every possible dimension. |

For reference, the established composition formulas are, with j=0,…,k:

- Staircase: `((n+11)k−7+(n−4)j, (2n+22)k−14−8j)`.
- Identical 3×4 open rooms: `(11k−6+j, 27k−11−4j)`.
- Identical width-five rooms, h≥5: `(12k−6+j, 31k−11−5j)`.
- Corner bypass: `(13k−6+j(2ceil(h/2)−3), (2h+20)k−12−2j)`.

There can be 2^k combinations of local choices while only k+1 distinct cost
pairs remain. These formulas concern complete nondominated fronts, not the
number of policies explored by a planner.

## Visual guide to the families

These are actual generated maps, not schematics or policy graphs. Ice is pale
blue, walls grey and pits red; **S** is the initial position and **G** the only
terminal goal. A corridor joins successive stages; an intermediate exit is not
a separate PDDL goal. Movement may slip one or two tiles according to the
unchanged original domain. Panel scales can differ. Figures illustrate geometry,
not new planner runs or independent verification of the pictured instance.

### Original corner rooms — competing costs that scale with height

![Original corner rooms at heights four and six](../figures/frozenlake-family-catalog/corner.png)

The adjacent S/G positions permit a short favorable route, while the opposite
corner obstruction creates competition in worst cost. Height changes the two
finite cost pairs; this construction itself has no stage-count parameter.

### Recovery routes — cyclic versus two finite alternatives

![Recovery rooms with cyclic and pit tails](../figures/frozenlake-family-catalog/recovery.png)

The open upper region provides finite recovery alternatives. The small bottom
tail changes the shortest proper cyclic option. The red pit is a possible
failure outcome, not a goal; proper policies must avoid becoming trapped there.

### Narrow staircase stages — front-size scaling

![One and three size-six staircase stages](../figures/frozenlake-family-catalog/staircase.png)

Each stage offers a narrow deterministic staircase and a longer slipping detour.
Repeated choices give k+1 distinct nondominated cost pairs, even though there
are 2^k local-choice combinations. Staircase size also controls route lengths.

### Open-room stages — composition through constrained corridors

![One and two three-by-four open rooms](../figures/frozenlake-family-catalog/open-rooms.png)

Open 3×4 interiors are joined through three-tile ports and bent corridors. The
interfaces preserve the established composition argument; arbitrary room
dimensions do not guarantee two local alternatives. Traversal in this layout
starts on the right and finishes on the left.

### Width-five rooms — more search without changing the optimal costs

![Width-five rooms at heights five and seven](../figures/frozenlake-family-catalog/width-five.png)

For h≥5 and these fixed entry/exit rows, the complete local front remains
`(6,20),(7,15)`. Added upper rows enlarge the search space without changing
these pairs. The height-seven map is a generated member with a certified family
formula; its BOAND* calibration failed at the memory limit.

### Mixed open rooms — heterogeneous composition

![An A room connected to a B room](../figures/frozenlake-family-catalog/mixed-rooms.png)

A is 3×4 and B is 5×4. In the AB example, A is entered first on the right, then
B on the left. Local alternatives combine into three nondominated pairs, not
four; this is a control against assuming independent choices multiply front size.

### Corner bypass — combined cost and front-size control

![One and two height-six corner-bypass stages](../figures/frozenlake-family-catalog/corner-bypass.png)

Each stage contains an open three-column corner core, a separating wall and
an outside one-tile bypass. The separator and external ports are part of the
construction. Height changes the local tradeoff, while k stages yield k+1
points. The two-stage height-six picture illustrates the generator and theorem;
it is not a claim that BOAND* completed that exact instance in calibration.

### Top-entry rooms — singleton control

![Top-entry width-five rooms at heights four and six](../figures/frozenlake-family-catalog/top-entry.png)

Moving the entrance to row h−1 removes the competing pair for h≥4: the front
is a singleton whose costs scale with height. Port placement can therefore
change front structure even when the room looks similar.

### Other controls — open, staggered, random and barrier maps

![Four original pilot control geometries](../figures/frozenlake-family-catalog/controls.png)

All examples use 5×6 maps; random uses seed zero. These demonstrate the four
supported control generators, not a newly selected collection. The pit barrier
separates S from G and provides an unsolvable control. Random and staggered
maps carry no general guarantee about solvability or front cardinality.

## Uniform generation interface

Use this entry point for new instances:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family FAMILY OUTPUT [OPTIONS]
```

Examples (each output directory must be fresh):

```bash
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family corner outputs/families/corner-h6 --height 6
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family recovery outputs/families/recovery-h5 --height 5 --tail pit --verify
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family staircase outputs/families/staircase-k4 --stages 4 --size 6
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family open-rooms outputs/families/open-a-k3 --width 3 --height 4 --stages 3
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family open-rooms outputs/families/open-w5-h8-k2 --width 5 --height 8 --stages 2
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family mixed-rooms outputs/families/mixed-ab --rooms AB
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family corner-bypass outputs/families/bypass-h4-k1 --height 4 --stages 1 --verify
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family top-entry outputs/families/top-h6 --height 6
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family random outputs/families/random --width 4 --height 5 --seed 0
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_family barrier outputs/families/barrier --width 5 --height 5
```

Only relevant parameters are accepted: for example, `--stages` on `corner`
is an error. Omitted optional parameters resolve to explicit values in metadata.
All commands write `domain.pddl`, one problem PDDL and `generation.json` using
schema 2, with family, parameters, source/domain/problem SHA-256 hashes and an
`instances` list. Generated files belong in ignored `outputs/` until a collection
is explicitly reviewed and selected.

Without `--verify`, `front` is null and `reference.status` is `not_evaluated`,
even for a family with an analytic formula. This deliberately separates a
family-level argument from a numerical check of the particular generated input.

`--verify` audits all geometric transitions against parsed original PDDL,
including pit outcomes, and computes the complete front using the independent
favorable-path/minimax oracle. A successful result records
`reference.status: independently_verified`; costs use the string `infinity`
for unbounded worst cost and an empty front for proved unsolvability.
The shared defaults are `--oracle-seconds 20 --max-nodes 1000000`.
An exceeded oracle bound is an error and creates no output directory; a partial
front is never accepted. This optional check runs no BOAND* or PRP search and
is intended for small cases. The time bound governs oracle enumeration, not
PDDL parsing or a process-wide wall-clock deadline.

## Historical generator commands

The new entry point reuses the existing geometry functions and renderer.
Existing fixed collections, their metadata schemas and historical commands
remain unchanged for reproduction:

| Module under `experiment_support.benchmark_generators` | Role |
|---|---|
| `frozenlake` | Fixed original pilot, including verified examples and controls |
| `frozenlake_recovery` | Fixed ten-instance recovery follow-up |
| `frozenlake_stages` | Fixed initial one-to-three-stage staircase checks |
| `frozenlake_stage_scaling` | Fixed larger staircase probes |
| `frozenlake_open_rooms` | Initial fixed open-room collection |
| `frozenlake_open_followup` | Fixed A, AAAA, B and AB follow-up |
| `frozenlake_rooms` | Earlier parameterized open-room interface |
| `frozenlake_corner_ports` | Earlier parameterized bypass interface |

Top-entry geometry is also exposed through the common interface; its earlier
analysis probe remains available. Exploratory discovery scripts in ignored
outputs are provenance, not additional supported generator APIs.

## Validation of this interface

Tests check byte-identical PDDL against existing geometry for the five main
constructions, exact known fronts including pits and unsolvability, common
metadata and hashes, rejection of unused parameters, overwrite refusal and
absence of output after an oracle limit failure. Existing family/oracle tests
are also run. No planner, frozen benchmark or campaign definition is changed;
this organization work does not require a planner campaign.

## Reproducing the illustrations

```bash
.venv/bin/python -m analysis.frozenlake_family_figures outputs/frozenlake-family-catalog
```

This renders maps from the common generator, without invoking a planner.
`figures.json` records exact example parameters, geometry, generated-PDDL hashes
and generator-source hashes. Reviewed PNG copies are committed under
`docs/figures/frozenlake-family-catalog/`; source/output hashes are in the figure
manifest. The existing generator commands and frozen inputs remain unchanged.
