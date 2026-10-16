# Open FrozenLake rooms connected through narrow corridors

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The 2026-10-15 follow-up successfully connects copies of the previous open
`verified-03` map. **Two connected rooms have three finite Pareto points;
three connected rooms have four.** Both native heuristics match the independent
references. All ten searches complete and all 24 policies pass original-PDDL
replay. No planner source or original benchmark input was changed.

## Open interiors, narrow connections

![Original room, ported room and two-room composition](../../figures/frozenlake-open-rooms/open-room-maps.png)

Each room retains the original 3×4 tile layout: eleven ice tiles and the wall
at local `(2,0)`. No additional walls partition its interior. The original
start is `(1,2)` and goal is `(0,1)`. Composition moves the initial boundary
outside the room: a three-tile entrance reaches the right boundary at row 2,
and a three-tile exit leaves the left boundary at row 1. For multiple rooms,
only the last exterior exit is a PDDL goal.

A one-tile-wide connector runs down two tiles, left six and up three between
successive port tips. Bends at those tips prevent slipping past an interface.
All adjacency remains standard rectangular-grid adjacency; all actions and
unit costs come from the unchanged original FrozenLake domain.
Tests check every original room tile and verify that each room has exactly
two exterior contacts, at the intended entrance and exit.

Adding ports changes action outcomes and terminal boundaries. Therefore the
original costs cannot be assumed to survive unchanged: the successful ported
room has costs **(5,16) and (6,12)** rather than (2,10) and (3,4).

## Verified fronts and search times

| Layout | Complete Pareto front | FD/hmax search s | FD/LM-cut search s |
|---|---|---:|---:|
| Original open room | (2,10), (3,4) | 0.0015 | 0.0013 |
| One room, two-tile ports | (4,10) | 0.0049 | 0.0049 |
| 1 room(s), three-tile ports | (5,16), (6,12) | 0.0095 | 0.0070 |
| 2 room(s), three-tile ports | (16,43), (17,39), (18,35) | 0.0470 | 0.0387 |
| 3 room(s), three-tile ports | (27,70), (28,66), (29,62), (30,58) | 1.2984 | 1.2988 |

![Finite fronts for one through three connected rooms](../../figures/frozenlake-open-rooms/open-room-fronts.png)

For the three-tile-port cases, the connector has best/worst costs (6,11).
The observed fronts agree with adding the two ported-room trade-offs and these
connector costs. The two mixed choices in a two-room chain both give (17,39),
so there are three distinct points. For the checked counts, costs fit
`(11k−6+j, 27k−11−4j)`, `j=0,...,k`. This study does not establish a theorem
for all larger open-room chains.

A ported room has three reachable strong policies but only two Pareto cost
pairs. Independent enumeration finds 9 and 27 strong policies for two and three
rooms. All front points have finite worst cost; cyclic proper policies add no
nondominated point because a finite policy attains the minimum proper best cost.

These are single unprofiled measurements, not repeated timing comparisons or
heuristic speedup estimates. Search time excludes preprocessing and replay.
The more open rooms add useful search difficulty while retaining multiple
finite trade-offs; no larger chains or full suite were run.

## Adaptive discovery and controls

Before freezing the native checks, a bounded independent search evaluated four
exit-only lengths and 27 combinations of right-entrance row/length and exit
length. The selected three-tile port design is an adaptive discovery, not an
unbiased benchmark sample. All candidates and results are retained, including
failures to preserve the front.

The two-tile-port control demonstrates that connecting open rooms is not a
purely structural operation: it reduces the complete front to **(4,10)**.
Many sampled entrance placements likewise become singletons. The original
room control reproduces (2,10) and (3,4). Both controls were included in native
execution, rather than reporting only successful compositions.

## Correctness and resources

Every fixed front was independently computed by complete reachable strong-policy
enumeration and a strong-cyclic winning-region/shortest-path bound. All available
geometric actions/outcomes were compared to typed original-PDDL preconditions
and effects. Every emitted policy was then replayed against the original PDDL
using the previously validated FrozenLake-specific interpreter. Four targeted
tests passed, including complete fronts, room/contact preservation,
deterministic regeneration, domain identity and invalid-parameter checks.

The four profiles ran sequentially in detached tmux, with seed zero,
600 seconds/job, 6,000,000 KB virtual memory/job and at most four workers.

One-second samples observed up to 2 active planner processes,
221 MiB combined planner resident memory, and at least
25.6 GiB available system memory (17 samples).
These are sampled values, not exact peaks; brief phases may be missed.

## Provenance and next use

Inputs and execution definitions were frozen at `e382db3`. The
[campaign guide](../../../campaigns/journal_frozenlake_open_rooms/README.md) gives
profiles, limits and reproduction commands. Source inputs, frozen ICAPS data
and existing campaign profiles remain unchanged.

Ignored evidence is retained in `outputs/frozenlake-open-rooms/`:
`port-discovery.json`, `port-discovery.log`, `chain-discovery.json`, exploratory
scripts, dry-run manifests, `tests.log`, `driver.py`, `driver.log`, `status.json`,
`resources.csv`, four `*-analysis/` folders and `report/`. The report JSON records
numerical measurements and manifest/analysis hashes.

Native run directories:

- `runs/journal_frozenlake_open_rooms/2026-10-15T09-43-28Z-smoke-456137d2`.
- `runs/journal_frozenlake_open_rooms/2026-10-15T09-43-32Z-control-db282a23`.
- `runs/journal_frozenlake_open_rooms/2026-10-15T09-43-36Z-connected-595c99ed`.
- `runs/journal_frozenlake_open_rooms/2026-10-15T09-43-40Z-extension-b23881b0`.

Regenerate figures, numerical data and this report:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_frozenlake_open_rooms.report --analysis-root outputs/frozenlake-open-rooms --output outputs/frozenlake-open-rooms/report
```

Reviewed PNG copies and their generated-source hashes are registered in the
[figure manifest](../../figures/manifest.json).

The construction now provides the requested open-room alternative to narrow
staircase stages. A useful follow-up is to establish its general interface
argument, then calibrate larger chains or larger open-room variants. Retain the
port-length control and keep this adaptive collection separate from final paper
selection until broader domain coverage and repeated timing checks are available.
