# Parameterized open-room FrozenLake generator

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

Generate identical rectangular rooms joined through the existing narrow bent
corridors. The parameters are **room interior width**, **room interior height**
and **number of stages**. Width must be an integer at least 2, height at least
3, and stages at least 1.

```bash
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_rooms \
  --width 3 --height 4 --stages 4 \
  outputs/generated-open-rooms/3x4-k4
```

The output directory must be new. It receives the unchanged original
`domain.pddl`, one generated problem such as `open-w3-h4-k04.pddl`, and
`generation.json` with parameters, full tile layout, stage boundaries, source
hashes and input hashes. Output is an exploratory candidate; this command does
not modify a frozen collection, register a campaign or launch BOAND*.

## Geometry

Each room is open ice except its bottom-right corner wall. A three-tile
entrance reaches the right boundary at local row 2, and a three-tile exit leaves
the left boundary at local row 1. Row numbers are zero-based from the bottom;
they remain fixed as height changes. Only the final exterior exit is a goal.

One-tile-wide connectors run down 2, left 6 and up 3 tiles. Bends at exterior
port tips prevent slips across an interface. Padding and separation are added
automatically. The metadata's `width` and `height` describe the **whole map**;
`room_widths`, `room_heights` and top-level `parameters` describe the interiors.
All adjacency, actions, unit costs and policy semantics are unchanged FrozenLake.

For example, a wider candidate with three stages is:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_rooms \
  --width 5 --height 4 --stages 3 \
  outputs/generated-open-rooms/5x4-k3
```

## Optional independent verification

Generation alone leaves `front: null` and `reference.status: not_evaluated`.
Dimensions do not guarantee two local Pareto points, finite worst costs or
`stages+1` global points. Known one-stage examples illustrate this:

| Room width × height | Independently checked front |
|---|---|
| 3×4 | (5,16), (6,12) |
| 4×4 | (6,13) |
| 3×3 | (5, infinity) |

Add `--verify` to audit every geometric action/outcome against typed original
PDDL and completely enumerate the reachable strong-policy front, accounting
also for cyclic proper policies:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.benchmark_generators.frozenlake_rooms \
  --width 3 --height 4 --stages 2 --verify \
  outputs/generated-open-rooms/3x4-k2-verified
```

A successful check records `reference.status: independently_verified`, the
front, strong-policy count and minimum proper best cost. Generator definition
1 uses strict JSON: an unknown front is `null`, and infinite worst cost is the
string `"infinity"`, never a finite numerical ratio or display sentinel.

The independent enumerator defaults to 1,500,000 partial assignments and 60
seconds of enumeration. These can be set with `--max-nodes` and
`--oracle-seconds`. Exceeding a limit exits unsuccessfully and creates no output
directory; it does not publish a partial or falsely verified reference.
Original-PDDL parsing/action auditing precedes the enumeration timer.
No planner campaign is run by verification.

The [computer-assisted composition argument](open-room-composition.md) supplies
a general front formula for the specific 3×4 room and declared interfaces.
It is not a theorem for every width/height accepted by this generator.

The [width-5 family certificate](frozenlake-width5-family.md) additionally
establishes two local points for every height at least 5 and `stages+1`
composed points under the existing interfaces. Its independent path oracle
is separate from this command's older `--verify` enumerator.

## Shared implementation and historical inputs

`compose_rooms([(width,height), ...])` also supports a heterogeneous list in
Python; the command-line interface deliberately takes one dimension pair and
repeats it. The existing A/B follow-up generator now calls this shared geometry.
Tests require byte-identical PDDL for every previously frozen A/B/AB/AAAA input
and unchanged geometry for the earlier one-through-four A cases.

Historical generation manifests keep their original source hashes as provenance
of the revisions that generated them. They are not rewritten after this
structural extraction. Any future regeneration of the fixed follow-up generator
records the new shared dependency in its generated source hashes. Use a fresh
ignored output directory and compare inputs before freezing a new campaign;
see [campaign authoring](../../campaigns.md).

Validation:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m unittest tests.test_frozenlake_rooms tests.test_open_room_followup -v
```
