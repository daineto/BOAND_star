# Open-room composition: proof, four-room calibration and heterogeneous control

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The 2026-10-15 follow-up completes the general identical-room argument and
calibrates a four-room map. **All eight searches completed with exact references;
all 24 policies passed original-PDDL replay.** Four A rooms give five Pareto
points in about 4.8 seconds. The tested heterogeneous pair gives three points,
not four: changing room size alone did not preserve both mixed trade-offs.

## General identical-room result

The [composition argument](open-room-composition.md) gives the complete front
for `k >= 1` copies of the previous three-tile-port room A:

```
(best, worst) = (11k−6+j, 27k−11−4j), j=0,...,k.
```

This is a **computer-assisted local lemma plus an analytic interface argument**,
not a proof-assistant formalization or an extrapolation from four measurements.
The local certificate checks all 1,179,648 stationary assignments using original
PDDL actions/outcomes. Its finite cost pairs are (5,16), (6,12), (6,14);
the last is dominated. BFS over all possible action outcomes independently
shows that even an unconstrained favorable path requires at least five actions.

Bends make each port tip a mandatory cut state even under two-tile slips.
A finite-worst policy cannot return across an interface without a cycle.
The connector costs (6,11), and local best/worst costs add. Cyclic proper policies
cannot beat the finite all-fast policy's best cost, so add no Pareto point.
Tests explicitly remove port tips from the full one-/two-tile outcome graph
and confirm that none can be bypassed in the checked constructions.

## Fixed native checks

| Layout | Complete Pareto front | FD/hmax search s | FD/LM-cut search s | Expansions, either | Generations, either |
|---|---|---:|---:|---:|---:|
| A | (5,16), (6,12) | 0.006 | 0.006 | 168 | 413 |
| B | (6,19), (7,14) | 0.225 | 0.226 | 4,293 | 11,868 |
| AB | (17,46), (18,41), (19,37) | 4.559 | 4.576 | 46,666 | 121,715 |
| AAAA | (38,97), (39,93), (40,89), (41,85), (42,81) | 4.803 | 4.819 | 44,284 | 103,405 |

These are single unprofiled measurements, not repeated speedup comparisons.
Search timings exclude preprocessing/setup and replay. All input fronts were
independently enumerated and every available geometric action/outcome was
compared against typed original PDDL. Five targeted tests passed, including the
full local certificate, four-room and mixed references, interface cuts, prior
geometry preservation and the heterogeneous domination calculation.

The four-room input retains the exact geometry of the earlier generator's
four-copy construction. It has 81 reachable strong policies but only five
Pareto cost pairs. This is the last size increase run in this round.

![Identical-room fronts and the dominated mixed choice](../../figures/open-room-followup/composition-fronts.png)

## Heterogeneous result and its limitation

![Room designs A and B and their connection](../../figures/open-room-followup/heterogeneous-maps.png)

A is the preserved 3×4 open room (eleven ice tiles, one corner wall). B is a
new 5×4 open room (nineteen ice tiles, one bottom-right wall), with the same
three-tile port lengths and entrance/exit rows. Its local front is (6,19),
(7,14). Neither interior is partitioned into narrow routes; only external
ports and connectors are one tile wide.

Adding connector costs (6,11), the four combinations of local Pareto choices
are:

| A choice | B choice | Combined costs | Outcome |
|---|---|---|---|
| Fast | Fast | (17,46) | Pareto |
| Safe | Fast | (18,42) | Dominated by (18,41) |
| Fast | Safe | (18,41) | Pareto |
| Safe | Safe | (19,37) | Pareto |

Both rooms sacrifice one best-case action for their safer option. Their mixed
choices therefore tie on best cost, and only the better worst cost survives.
Different local absolute costs do not by themselves create four points.
For this A, a two-option B with a best-cost sacrifice of at least two and a
worst-cost improvement of at least five would make all four combinations
strictly ordered in opposite directions, provided the same isolation conditions
hold and neither room adds a cyclic Pareto point.

The wider B and mixed AB nevertheless offer useful difficulty controls: B
retains two front points while requiring substantially more search than A;
AB takes roughly as long as four A rooms despite having only three points.
These observations do not establish a general runtime relationship.

## Adaptive heterogeneous screening

Bounded geometric screens varied room dimensions, port rows/directions and
small tile changes. All candidates, limits and rejected results remain in
`discovery.json`, `variants.json`, `port-variants.json`, `wall-variants.json`
and `edge-variants.json` under the ignored study directory. These are adaptive,
partly overlapping screening batches, not a representative benchmark sample.
Some enumerations hit their limits; those cases remain unknown. Rejected
geometric candidates did not all receive original-PDDL/native audits.

No suitable four-point heterogeneous pair was established in this bounded
search. This is a limitation of the present exploration, not an impossibility
result for open FrozenLake maps. B/AB were retained explicitly as a negative
control and calibrated only after their full independent references were fixed.

## Resources and reproducibility

The profiles ran sequentially in tmux, with two heuristic jobs each, seed zero,
600 seconds/job, 6,000,000 KB virtual memory/job and at most four workers.

One-second resource samples observed up to 2 active planners,
724 MiB combined planner resident memory, and at least
27.7 GiB available system memory (23 samples).
These are sampled observations, not exact peaks; short phases may be missed.

Planner source was unchanged. Inputs, the certificate verifier, composition
argument and execution definitions were frozen at `2f1e4a4`. Earlier inputs,
ICAPS data, campaign definitions and journal fixed profiles remain intact.
The [campaign guide](../../../campaigns/journal_frozenlake_open_followup/README.md)
gives commands, profile order and the independent oracle's declared limits.

Ignored evidence resides in `outputs/frozenlake-open-composition/`: screening
JSON/scripts, `four-oracle.json`, `base-certificate.json`/`.log`, `tests.log`,
dry-run manifests, `driver.py`, `driver.log`, `status.json`, `resources.csv`,
the four `*-analysis/` folders and `report/`. Report JSON preserves measurements,
the local certificate, and manifest/analysis hashes.

Run directories:

- `runs/journal_frozenlake_open_followup/2026-10-15T13-11-56Z-smoke-10da17a8`.
- `runs/journal_frozenlake_open_followup/2026-10-15T13-11-59Z-wider-0f99eb6d`.
- `runs/journal_frozenlake_open_followup/2026-10-15T13-12-02Z-mixed-63a9abbe`.
- `runs/journal_frozenlake_open_followup/2026-10-15T13-12-10Z-four-7429b7b2`.

Regenerate figures, data and this report:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_frozenlake_open_followup.report --analysis-root outputs/frozenlake-open-composition --output outputs/frozenlake-open-composition/report
```

Reviewed PNG copies and generated-source hashes are registered in the
[figure manifest](../../figures/manifest.json).

The identical-room family is now supported by a general argument and a
millisecond-to-several-second calibration ladder through five Pareto points.
Keep B/AB as candidate difficulty controls. Further heterogeneous discovery
should target different trade-off increments explicitly; no additional size
increase or full campaign is justified by this round alone.
