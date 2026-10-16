# Open-room FrozenLake composition (definition 1)

This study connects copies of the earlier `verified-03` open 3×4 map through
one-tile-wide corridors. Every room retains all 12 original tile types (11 ice,
one wall), including its open interior. Inputs are new, separately frozen in
`benchmarks/journal_tradeoffs/open_rooms/`; source inputs and previous campaigns
remain unchanged. The FrozenLake domain is copied byte for byte.

The original room's start/goal are `(1,2)` and `(0,1)`. For composition, its
initial state moves to the end of a three-tile entrance from the right at row 2;
its terminal boundary moves to the end of a three-tile exit to the left at row 1.
These exterior changes alter costs, so original reference pairs are not reused.
Bends at the exterior port tips connect copies without opening other room tiles.
Only the final exit is declared as a goal; internal tips are ordinary ice.

Exploration first checked four exit-only lengths and 27 two-port combinations.
That was adaptive discovery, not a representative sample or a runtime campaign.
Its evidence remains in `outputs/frozenlake-open-rooms/port-discovery.json`.
Three-tile ports preserve two finite Pareto points; two-tile ports provide a
singleton control. Fixed native checks were frozen only after this discovery.

Five inputs, both direct FD heuristics, ten jobs total:

- `smoke`: original geometry control and one three-tile-port room (four jobs).
- `control`: one two-tile-port room (two jobs).
- `connected`: two rooms with three-tile ports (two jobs).
- `extension`: three such rooms (two jobs).

Run profiles sequentially and stop if search/replay fails to establish a
reference. Use seed zero, 600 seconds/job, 6,000,000 KB virtual memory/job and
at most four workers. This is a bounded exploratory validation, not a finalized
suite or a request to run full campaigns. Fixed journal profiles are unchanged.

```bash
.venv/bin/python -m unittest tests.test_frozenlake_open_rooms -v
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.run journal_frozenlake_open_rooms --profile smoke --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.run journal_frozenlake_open_rooms --profile smoke
.venv/bin/python -m campaigns.journal_frozenlake_open_rooms.analysis --dataset runs/journal_frozenlake_open_rooms/<run> --output outputs/frozenlake-open-rooms/smoke-analysis
```

Repeat execution/analysis for `control`, `connected`, then `extension` after
validation of preceding profiles. Regenerate to a fresh destination with
`.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_open_rooms <directory>`.

References come from complete independent reachable strong-policy enumeration,
plus a strong-cyclic winning-region bound. All geometric actions/outcomes are
compared with typed original PDDL. Replay uses the previously validated original
FrozenLake PDDL interpreter, with bounded jobs and the same concurrency cap.
A three-tile-port room has three reachable strong policies but only two distinct
Pareto cost pairs; do not confuse number of policies with front cardinality.
General growth beyond the fixed checked cases is not established by this study.

## Completed bounded checks

All ten searches completed and all 24 policies passed original-PDDL replay.
One/two/three three-tile-port rooms have 2/3/4 finite Pareto points. Search took
roughly 0.007–0.010, 0.039–0.047 and 1.30 seconds respectively (single observations).
See the [report and actual maps](../../docs/studies/frozenlake/frozenlake-open-rooms-report.md).

Regenerate the report from the saved validated analyses:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_frozenlake_open_rooms.report --analysis-root outputs/frozenlake-open-rooms --output outputs/frozenlake-open-rooms/report
```
