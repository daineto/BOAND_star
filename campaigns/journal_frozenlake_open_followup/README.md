# Open-room composition follow-up (definition 1)

This bounded study supports the [computer-assisted composition argument](../../docs/studies/frozenlake/open-room-composition.md),
calibrates four copies of room A, and checks a wider heterogeneous negative
control. Room A is the previous 3×4 open room with three-tile ports. Room B is
5×4 with the same port rows/lengths and one bottom-right wall (19 ice tiles).
Every connector has straight runs (2,6,3). All PDDL objectives, unit costs and
policy semantics are unchanged. Earlier inputs/manifests remain intact.

Four fixed inputs, both native heuristics, eight jobs total:

- `smoke`: A, expected (5,16), (6,12).
- `wider`: B, expected (6,19), (7,14).
- `mixed`: AB, expected (17,46), (18,41), (19,37).
- `four`: AAAA, expected (38+j,97−4j), j=0,...,4.

The heterogeneous case is a negative control: the mixed combinations (18,42)
and (18,41) tie on best cost, so only the latter remains nondominated. This
study does not claim that different rooms always give four points or that no
other heterogeneous design can do so. The selected B follows bounded adaptive
screens retained under ignored `outputs/frozenlake-open-composition/`, including
rejected cases and enumeration limits.

Run profiles sequentially in the order above, with seed zero, 600 seconds/job,
6,000,000 KB virtual memory/job and at most four workers. No full suite is
scheduled. Stop on search/replay discrepancies; report timeouts/memory failures
as incomplete checks rather than unsolvability. The four-room case is the final
size increase in this round. Do not alter fixed journal smoke/performance inputs.

```bash
.venv/bin/python -m unittest tests.test_open_room_followup -v
.venv/bin/python -m analysis.open_room_certificate --output outputs/frozenlake-open-composition/base-certificate.json
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.run journal_frozenlake_open_followup --profile smoke --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.run journal_frozenlake_open_followup --profile smoke
.venv/bin/python -m campaigns.journal_frozenlake_open_followup.analysis --dataset runs/journal_frozenlake_open_followup/<run> --output outputs/frozenlake-open-composition/smoke-analysis
```

Repeat execution/analysis for `wider`, `mixed`, then `four` after each validation.
Regenerate to a fresh folder with
`.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_open_followup <directory>`.
The independent reachable-policy oracle has a declared limit of 1,500,000
partial assignments and 60 seconds per reference; a limit raises an error,
never a partial front. Original-PDDL actions/outcomes are audited for every
fixed map; all emitted policies receive bounded original-PDDL replay.

The local certificate checks all 1,179,648 stationary assignments, independently
of that reachable enumerator. It supplies an explicit computer-checked finite
lemma; the general composition argument explains cut vertices, boundary slips,
finite-policy restrictions, additive costs and domination of cyclic policies.
It is not a proof-assistant formalization.

## Completed bounded checks

All eight searches and all 24 policy replays passed. Four A rooms gave five
points in about 4.8 seconds of search. AB gave only three points, because one
mixed choice is dominated, and took about 4.6 seconds. Both heuristics agreed.
These are single observations. See the [report and figures](../../docs/studies/frozenlake/open-room-followup-report.md).
No larger chain or full suite was run.

Regenerate the report:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_frozenlake_open_followup.report --analysis-root outputs/frozenlake-open-composition --output outputs/frozenlake-open-composition/report
```
