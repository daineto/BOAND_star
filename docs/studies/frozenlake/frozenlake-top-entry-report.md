# Width-5 FrozenLake rooms with top entry

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

With entry on row h−1 and exit on row 1, the complete Pareto front is a singleton for **every integer height h >= 4**:

```
(best, worst) = (ceil(h/2) + 4, h + 9).
```

This is a stable structural and numerical formula, rather than constant cost values. Height 3 is the checked exception: its front is (6, infinity). The geometry uses the unchanged original FrozenLake domain, a bottom-right blocked tile, open width-5 interior and three-tile horizontal ports.

## Exact checks and PRP observations

| Height | Complete front | PRP costs, every repetition | Median PRP certification search ms | Median invocation ms |
|---:|---|---|---:|---:|
| 3 | (6, infinity) | (6, infinity) | 13.33 | 70.2 |
| 4 | (6, 13) | (6, infinity) | 12.60 | 82.2 |
| 5 | (7, 14) | (7, infinity) | 13.85 | 85.8 |
| 6 | (7, 15) | (7, infinity) | 14.11 | 88.5 |
| 7 | (8, 16) | (8, infinity) | 14.69 | 95.4 |
| 8 | (8, 17) | (8, infinity) | 14.98 | 109.1 |
| 9 | (9, 18) | (9, infinity) | 15.99 | 114.6 |
| 10 | (9, 19) | (9, infinity) | 15.56 | 118.4 |
| 11 | (10, 20) | (10, infinity) | 16.09 | 122.4 |
| 12 | (10, 21) | (10, infinity) | 15.83 | 446.9 |

The independent path/minimax oracle completed at every height 3–20 and additionally 24, 32 and 40. Every height at least 4 matches the formula. The all-height argument below goes beyond this finite sample. Independent full reachable-policy enumeration also agrees at heights 3, 4 and 5. BOAND* was not rerun in this probe; these are independent policy-front references, not BOAND* timing results.

All **30 PRP exports passed original-PDDL replay**. At height 3 they match the cyclic-only front; at every other tested height they are dominated by the finite-worst optimum with the same best cost. PRP certification search intervals rise mildly from around 12–13 ms to 16 ms. Whole-invocation timings contain substantial noise at larger heights: height 12 ranges from 128 to 545 ms, with median 447 ms. Three repetitions provide limited evidence about runtime scaling; this task primarily establishes the cost invariant.

## General certificate and attaining policy

Use local coordinates x=0,...,4 inside the room and y=0,...,h−1. Entry is at (7,h−1), goal at (−3,1). A move changes only one coordinate by at most two. Therefore every path needs at least five horizontal actions to cover ten columns, and ceil((h−2)/2) vertical actions. Their sum is ceil(h/2)+4. This lower bound applies even to favorable paths of cyclic or improper policies.

The following state potential supplies the worst-cost lower bound:

| Region | V(x,y) |
|---|---|
| Exit corridor and room row y=1 | x+3 |
| Room bottom row y=0, x=0,...,3 | 13−x |
| Room rows y>=2 | 10+y−x |
| Entry corridor x=5,6,7 at y=h−1 | h+x+2 |

At the goal V=0, and at the entry V=h+9. For **every available action** at every nongoal state, V(s) <= 1+max V(outcome). Hence an adversary can select outcomes whose potential drops by at most one per action. A strong policy must eventually reach the goal, so its worst cost is at least h+9.

The inequalities follow by substituting the unit or two-tile moves into the table. Away from row boundaries, the potentials are affine and a one-tile outcome suffices. At the row-2 downward boundary, the blocked bottom-right corner makes the downward move at x=4 deterministic; the other columns retain a high-potential bottom outcome. At row 3, the near row-2 outcome supplies the bound. Entry-port contacts only add larger-potential alternatives. Bottom, exit and wall-stopping cases are likewise covered by the displayed formulas. `analysis.frozenlake_top_entry_certificate` checks every original-PDDL action inequality at the declared test heights. The finite cases represent height-independent affine regions and boundary rules; this is an analytic argument with executable checks, not a proof-assistant formalization.

A stationary policy attains both lower bounds:

- Move left along the entry port.
- In room rows y>=3, move down.
- On row 2, move right until x=4, then down to row 1.
- On row 1, move left to the goal.

Every selected outcome strictly decreases the displayed potential. Thus this policy is strong, with worst cost at most h+9, meeting the lower bound. A favorable execution slips left from x=7 to 5 to 3, descends to row 1, then slips left to 1, −1 and −3. For odd height, one near downward outcome changes the parity before the remaining two-tile descents; for even height, all descents can be two-tile. This realizes the best lower bound.

One policy therefore simultaneously minimizes both objectives. It dominates every other finite pair and every cyclic pair, proving the singleton front for all h>=4. The certificate evaluates the actual stationary witness against independently grounded original-PDDL outcomes.

## Benchmark implication

Top entry supplies a predictable height-dependent cost formula, but it removes the local two-point tradeoff in this width-5 construction. Composing isolated rooms with singleton fronts also produces a singleton: each local optimum minimizes both components. For controllable Pareto-front growth, the [entry-row-2 family](frozenlake-width5-family.md) remains the established option. This result does not rule out other widths or port placements.

## Reproduction and provenance

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.frozenlake_top_entry_probe
.venv/bin/python -m analysis.frozenlake_top_entry_certificate outputs/top-entry/general-certificates.json
PYTHONHASHSEED=0 .venv/bin/python -m unittest tests.test_frozenlake_top_entry tests.test_finite_policy_oracle tests.test_width5_room_certificate tests.test_prp_comparison tests.test_timing_events -v
```

PRP uses seed 0, three repetitions per height, one active job, 30 seconds per invocation and 6,000,000 KB virtual memory. Height order reverses in the middle repetition. Original-PDDL replay follows execution in separate bounded subprocesses and is excluded from timing. Search timing runs from the wrapper search-launch message to the first internal strong-cyclic certification, including executable startup/loading. Independent replay validates the final export, not a saved snapshot at certification. The installed PRP build, source and input hashes were checked unchanged.

Raw evidence: `runs/frozenlake_top_entry/2026-10-15T14-50-36Z/`, including manifests, source snapshots, commands, inputs, exact references/witnesses, all policies, replay, per-repetition timings, extended checks and general certificates. All 19 relevant tests passed. No frozen benchmark or campaign was modified; no full campaign was launched.
