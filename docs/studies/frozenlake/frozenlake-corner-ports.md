# Height-scalable corner tradeoffs with composable ports

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The retained construction preserves the open **3×h original corner room**
(all ice except its bottom-left wall), adds a separated one-tile outside bypass
on its right, and connects stages through isolated exterior tips. The complete
local front, for integer h>=4, is

```
fast:  (7,                 2h+8)
safe:  (2 ceil(h/2) + 4,   2h+6).
```

Height increases the finite costs and the best-cost sacrifice for the safer
policy; the worst-cost improvement stays two actions. Identical stage count k
controls front size: exactly k+1 distinct finite pairs. This recovers the
original corner family's height-dependent competition while permitting
composition. The outer bypass and separator are part of the construction;
this is not an entirely open five-column rectangle or unchanged port attachment
to the original start/goal.

![Actual BOAND policies, height six](../../figures/frozenlake-corner-ports/policies-h6.png)

Orange outlines the preserved open core; blue outlines the outside bypass.
The circle marks the mandatory decision. Both policies are strong. In the up
policy, favorable horizontal slips reach the exit quickly, while unfavorable
outcomes require descending through the core and returning up its middle
column. The down policy commits to the outside descent before entering the
core from below, reducing worst cost at an increasing best-cost sacrifice.

## Geometry and interfaces

Use local coordinates x=0,...,4, y=0,...,h−1. Columns 0–2 are the original
corner room, with only (0,0) blocked. Column 3 is a separator wall for
1<=y<=h−2, with ice bridges on rows 0 and h−1. Column 4 is the outside bypass.

Entry is a three-tile horizontal port ending at (7,h−2), connected to the
decision at (4,h−2). The separator at (3,h−2) prevents incoming slips from
bypassing that decision. The exit is a three-tile vertical port above (1,h−1),
ending at (1,h+2).

The original core's tile types are preserved. Bridges and ports change some
boundary transitions, so references are recomputed rather than inherited from
the original corner's front.

Identical rooms are translated left by 14 tiles. A connector leaves the exit
tip leftward for 8 tiles, then descends 4 tiles to the next entry tip. Its costs
are always (6,12), independent of h. Bends at both exterior tips prevent slips
across an interface. All other exterior tiles are walls; rooms and connectors
have no additional contacts.

## Local bounds and completeness

Every trajectory from entry to exit crosses the decision. A finite-worst
policy cannot move right back into its entry port: reaching the exit would
require revisiting that decision, producing a cycle. Left is blocked. Thus
its stationary decision is either **up** or **down**.

For each choice, the following potential V bounds worst cost. The goal is at
(1,h+2), with V=0. At every nongoal state and every available action (restricting
only the decision to its chosen branch),

```
V(s) <= 1 + max(V(t) for t in action outcomes).
```

An adversary can decrease V by at most one per action. A strong policy must
reach the goal, so worst cost is at least V(entry).

| Ice region | V for up branch | V for down branch |
|---|---|---|
| Core column 0, y>=1 | h+4+y | same |
| Core column 1, including exit port | h+2−y | same |
| Core column 2 | h+3+y | same |
| Bottom bridge (3,0) | h+4 | same |
| Top bridge (3,h−1) | 2h+3 | same |
| Bypass below decision, y<=h−3 | h+5+y | same |
| Decision (4,h−2) | 2h+5 | 2h+3 |
| Bypass top (4,h−1) | 2h+4 | same |
| Entry port x=5,6,7 | 2h+x+1 | 2h+x−1 |

Substitution checks all move directions, the one-/two-tile outcomes, stopping
walls, and bridge/separator boundaries. Ordinary core regions are affine;
only the displayed fixed boundary types and decision differ. This case
argument is independent of height. `analysis.corner_port_certificate` checks
every inequality against original typed PDDL at heights 4,5,6,7,8,9,12,16,20,40.
The potentials give lower bounds **2h+8** and **2h+6** at the entry.

For the up branch, the best bound is 7: at least two actions to reach the
decision, one to its top, two horizontal actions to the old goal column, then
two to traverse the exit port. A favorable sequence attains this bound.

For the down branch, a strong policy must descend the outside bypass to its
bottom. Any reversal on this one-tile corridor has a one-tile outcome back to
a predecessor, creating a reachable cycle. The separator prevents an earlier
crossing into the room. The best lower bound is therefore

```
2 entry actions
+ ceil((h−2)/2) descending actions
+ 2 horizontal actions
+ ceil((h+2)/2) ascending actions
= 2 ceil(h/2) + 4.
```

Explicit stationary witnesses attain both branch bounds. The up witness moves
left across the top into core column 2, descends that column, moves left at the
bottom and ascends core column 1. Favorable slips can instead reach column 1
at the top immediately. The down witness descends the outside bypass, crosses
the bottom bridges and ascends column 1. Every selected outcome strictly
decreases the branch potential. All witnesses are independently evaluated
against original PDDL.

Thus each branch has a policy simultaneously attaining its best and worst
lower bounds; every other strong policy is dominated by one of the two pairs.
The shortest favorable path even with unrestricted actions is 7: entering the
core through the top requires the up-route segments above; entering through
the bottom costs at least the larger down-route bound. Returns add positive
cost. Cyclic proper policies therefore cannot have best cost below 7 and are
dominated by the strong fast policy. The two finite pairs are the complete
front under strong and strong-cyclic semantics.

This is an analytic argument with executable finite certificates, not a
proof-assistant formalization or an extrapolation from measured fronts.

## Composition

As in the [existing composition argument](open-room-composition.md), every
trajectory must cross the exterior tips in order. A strong policy cannot
return across a tip without a cycle. Its restriction to each room is therefore
a local strong policy; forward connector decisions are forced. Local extrema
and connector extrema can be realized independently, so both costs add.

Choosing the safe policy in j of k identical stages gives

```
best  = 13k − 6 + j (2 ceil(h/2) − 3)
worst = (2h+20)k − 12 − 2j,              j=0,...,k.
```

The best increment is positive for h>=4, while worst strictly decreases.
Hence all k+1 points are distinct and nondominated. The local bounds cover
all strong policies. Mandatory interfaces also bound every favorable cyclic
trajectory below by the all-fast best cost; all-fast is strong and dominates
cyclic policies. This establishes the complete composed front.

![Height and stage controls](../../figures/frozenlake-corner-ports/scaling-fronts.png)

## Checks and measured difficulty

Independent path/minimax enumeration completed for single rooms at heights
4–10,12,16 and for h=4 with two and three stages. It agreed with the formula.
Enumeration at h=5/6 with two stages exceeded its 20-second bound; no partial
front was accepted. Their constructed witnesses and composition argument
supply separate evidence, recorded explicitly in `certificates.json`.

| Height | Stages | Front | BOAND FD/hmax search | Expansions |
|---:|---:|---|---:|---:|
| 4 | 1 | (7,16), (8,14) | 0.013 s | 329 |
| 6 | 1 | (7,20), (10,18) | 0.254 s | 4,926 |
| 8 | 1 | (7,24), (12,22) | 19.724 s | 232,747 |
| 4 | 2 | (20,44), (21,42), (22,40) | 1.110 s | 16,110 |
| 4 | 3 | (33,72), (34,70), (35,68), (36,66) | 30 s invocation timeout; no policy | — |

Four of five native checks completed; all nine emitted policies independently
replayed with exact costs. The three-stage front above is independently
complete, despite BOAND's timeout. Measurements used seed 0, one planner at a
time, 6,000,000 KB virtual memory and a 30-second whole-invocation limit.
Search times exclude preprocessing. These are single observations, not a
monotonic runtime theorem or repeated performance comparison. Native metadata
and all raw errors/termination receipts are retained. No planner code changed.

## Generator and reproducibility

Generate an exploratory candidate with an analytic expected front; numerical
`front` remains null unless the independent oracle completes:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_corner_ports --height 6 --stages 2 outputs/generated-corner-ports/h6-k2
```

For a bounded independently verified reference:

```bash
.venv/bin/python -m experiment_support.benchmark_generators.frozenlake_corner_ports --height 4 --stages 2 --verify outputs/generated-corner-ports/h4-k2-verified
.venv/bin/python -m analysis.corner_port_certificate outputs/generated-corner-ports/certificates.json
PYTHONHASHSEED=0 .venv/bin/python -m unittest tests.test_corner_ports tests.test_finite_policy_oracle tests.test_frozenlake_rooms -v
```

Verification limits are explicit; a limit failure publishes no output folder.
Existing output folders cannot be overwritten. Domain/input/source hashes,
geometry, analytic expectations and independent-reference status are recorded.
No frozen benchmark or campaign is changed; no full campaign was launched.

Discovery evidence is in `outputs/corner-port-discovery/`. Initial direct-port
screens collapsed the competition. Some four-column fixtures scaled absolute
costs but kept the best-cost gap bounded; those secondary candidates and their
checks are retained under `outputs/corner-port-validation/`, including source
snapshots, rather than confused with this retained family. Primary references,
native runs, replay checks, certificates and figures are under
`outputs/corner-bypass-validation/`. Reviewed PNG copies are registered in the
figure manifest. This remains an exploratory benchmark, not a paper selection.
