# FrozenLake pilot families and generators

The pilot produced several complementary families, rather than one replacement
benchmark. All retain the original FrozenLake PDDL domain. None is a finalized
journal selection, and generating a candidate does not add it to a campaign.
Costs below are `(best, worst)` for proper strong or strong-cyclic policies;
cyclic worst cost is infinity. A stage is one repeated room or route-choice
section, connected to the next through a constrained corridor.

## Family summary

| Family / common command name | Parameters | Quality and difficulty controls | Evidence and limitations |
|---|---|---|---|
| Original corner / `corner` | Height; width defaults to 3 | For width 3, front `(1,2h+1), (h+1,2h−1)`: two finite tradeoffs whose costs change with height. Search effort increased sharply in our probes. | [Pilot report](frozenlake-pilot-report.md); tested heights, not a general guarantee for other widths. |
| Recovery routes / `recovery` | Height ≥5; cyclic or pit tail | Three points in evaluated cases: `(1,∞)` for cyclic tail or `(2,∞)` for pit tail, plus `(3,2h−1), (h,2h−3)`. Height scales finite costs; front size stays three. | [Recovery report](frozenlake-recovery-report.md). Heights 5,6,7,8,10 completed under both heuristics; independent exhaustive references at height 5. Formula at arbitrary heights is not established by those runs. |
| Narrow staircase / `staircase` | Stages k≥1; even size n≥6 | Exactly k+1 finite points; size changes costs and stage count changes front size. Narrow routes rather than open rooms. | [Composition proof](frozenlake-stage-composition.md), [scaling report](frozenlake-scaling-report.md). |
| Staged open rooms / `open-rooms` | Width ≥2, height ≥3, stages ≥1 | General geometry generator. The verified 3×4 room has two points; repeating it gives k+1 points. Arbitrary dimensions may instead yield a singleton or only cyclic policies. | [Composition](open-room-composition.md), [generator guide](frozenlake-room-generator.md). |
| Height-invariant-cost open rooms / `open-rooms --width 5` | Height h≥5; stages k≥1 | Local front `(6,20), (7,15)` is independent of height. Stage count gives k+1 points. Increasing height added substantial BOAND* effort in probes, while PRP remained largely unaffected. This is a distinct benchmark use of the open-room geometry. | [Width-five proof and measurements](frozenlake-width5-family.md), [PRP checks](prp-width5-report.md). Timing is measured evidence, not a monotonic runtime theorem. |
| Mixed open rooms / `mixed-rooms` | Sequence of A=3×4 and B=5×4 | Heterogeneous control. Two choices per room do not imply all combinations have distinct nondominated costs; AB has three points rather than four. | [Follow-up report](open-room-followup-report.md); no general front-size formula for arbitrary sequences. |
| Corner with outside bypass / `corner-bypass` | Height h≥4; stages k≥1 | Exactly k+1 finite points. Height increases costs and the best-cost sacrifice between the two local choices. Combines the two intended scaling controls. | [Construction, proof and checks](frozenlake-corner-ports.md). Open 3-column core plus separating wall and outside bypass, not a fully open 5-column room. Independent/compositional checks cover more cases than completed BOAND* runs; larger probes include timeouts. |
| Top-entry control / `top-entry` | Height ≥3; width fixed at 5 | For h≥4, singleton `(ceil(h/2)+4,h+9)`; height 3 has `(6,∞)`. Useful control, not a growing-front family. | [Certificate and PRP report](frozenlake-top-entry-report.md). |
| Other controls / `open`, `staggered`, `random`, `barrier` | Width, height; random seed | Original pilot controls for singleton fronts, obstacles, pits and unsolvability. No general multi-point guarantee. | [Pilot report](frozenlake-pilot-report.md). Barrier is intended as an unsolvable control at the pilot dimensions, not every possible dimension. |

For reference, the established composition formulas are, with j=0,…,k:

- Staircase: `((n+11)k−7+(n−4)j, (2n+22)k−14−8j)`.
- Identical 3×4 open rooms: `(11k−6+j, 27k−11−4j)`.
- Identical width-five rooms, h≥5: `(12k−6+j, 31k−11−5j)`.
- Corner bypass: `(13k−6+j(2ceil(h/2)−3), (2h+20)k−12−2j)`.

There can be 2^k combinations of local choices while only k+1 distinct cost
pairs remain. These formulas concern complete nondominated fronts, not the
number of policies explored by a planner.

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
