# Computer-assisted composition proof for identical open rooms

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

For the preserved three-tile-port room A and the declared bent connectors,
`k >= 1` copies have the complete Pareto front

```
(best, worst) = (11k − 6 + j, 27k − 11 − 4j),  j = 0,...,k.
```

Thus there are **k+1 distinct finite cost pairs**. This proof combines an
exhaustively checked finite local lemma with an analytic interface argument.
It is not a claim about arbitrary open maps, other port lengths or arbitrary
corridor placements, and it is not a formal proof checked by a proof assistant.

## Fixed local problem and finite certificate

Room A is the original open 3×4 `verified-03` interior: eleven ice tiles and a
wall at local `(2,0)`. The entry tip is `(5,2)`, connected horizontally to the
right boundary `(2,2)`; the exit tip is `(-3,1)`, connected horizontally to the
left boundary `(0,1)`. Other exterior cells are walls. Only the exit is terminal
in the local problem. All actions and unit costs are those of the preserved
FrozenLake domain.

`analysis.open_room_certificate` grounds the **original PDDL** with type,
precondition and outcome checks. It enumerates all **1,179,648** stationary
assignments at every non-goal ice state, including unreachable assignments and
cyclic policies. This is separate from the reachable-policy enumerator used to
construct the larger benchmark references. It finds:

- All finite cost pairs: **(5,16), (6,12), (6,14)**.
- Complete local Pareto front: **(5,16), (6,12)**.
- Minimum best cost among proper policies: **5**.
- Shortest path when all available actions and favorable outcomes are allowed:
  **5**, independently checked by BFS.

The last bound holds even without requiring properness. The local finite lemma
therefore excludes omitted strong policies and any cyclic policy with best cost
below five. Policy counts over full assignments are not counts of distinct
reachable policies; the reachable-policy oracle separately finds three strong
policies. One of their cost pairs is locally dominated.

Reproduce the certificate without running BOAND*:

```bash
.venv/bin/python -m analysis.open_room_certificate --output outputs/frozenlake-open-composition/base-certificate.json
```

The input is the frozen `open-rooms-k01-p3.pddl` from the preceding study;
the certificate records its content hash and the domain hash. The procedure
uses complete Cartesian enumeration and independent graph cost evaluation.
Its assumptions are explicit: single-position states, positive unit action
costs, stationary policies, all nondeterministic outcomes, and properness as
reverse goal reachability. Code and targeted tests are part of the evidence.

## Why the interfaces isolate the rooms

Copies are translated horizontally by 14 tiles. From one exit to the next
entry, the connector runs down 2, left 6 and up 3 tiles. There are no other
contacts between rooms or connectors. The local entry and exit are at the ends
of horizontal ports, while the connector approaches/leaves vertically.

Each tip is a **cut vertex** of the one-tile ice-neighbor graph. A two-tile slip
also cannot bypass it: the traversable corridor turns at the tip, and the tile
straight beyond the tip is a wall. A slip cannot go around a corner or across
a wall. Hence every trajectory to the final goal visits the entry and exit tips
of every room in order, possibly with returns for cyclic policies.

The connector only adds vertical actions at those tips. It changes no interior
room action or outcome: one-/two-tile movement into a horizontal tip still sees
a wall straight beyond it. The local initial tip gains a backward action into
the preceding connector, and the local goal tip gains continuation actions.
These are precisely the interface actions that the following argument handles.

## Finite-worst policies cannot return across an interface

Suppose a reachable strong policy leaves a tip toward the already traversed
side. To reach the final goal it must return through that same cut vertex.
The policy graph consequently contains a reachable directed cycle, contradicting
finite worst cost. There is no alternate route around a cut vertex.

Likewise, reversing inside a simple connector causes a cycle: actions include
their one-tile outcomes, and progress back to the final goal must cross the
reversing state again. Thus every reachable connector decision is forward.

A global strong policy therefore restricts to a local strong policy from each
room entry to its exit. Conversely, composing local strong policies with forward
connector policies is strong. The port-tip state resets the planning state:
there are no extra facts, resources or history carried across the interface.

## Costs and completeness of the finite front

Connector run lengths are 2, 6 and 3. Its best cost is
`ceil(2/2)+ceil(6/2)+ceil(3/2)=6`; its worst cost is `2+6+3=11`.
Bends separate its runs, and separate the connector from the horizontal room
ports, so no slip combines two segments across an interface.

Every room and connector extremum can be realized independently in sequence.
Best costs therefore add, and worst costs add. Replacing a local (6,14) policy
with a (6,12) policy preserves best cost and improves worst cost, so no global
Pareto policy needs the dominated local option.

Choosing (6,12) in `j` rooms and (5,16) in the other `k−j`, with `k−1`
connectors, yields

```
best  = 5(k−j) + 6j + 6(k−1)  = 11k − 6 + j
worst = 16(k−j) + 12j + 11(k−1) = 27k − 11 − 4j.
```

All `k+1` points exist. Increasing `j` strictly increases best cost and strictly
decreases worst cost, so no point dominates another. Every strong policy is
covered by the local certificate and interface restriction, proving completeness
for finite-worst solutions rather than only constructing candidate points.

## Cyclic proper policies add no point

Every trajectory must cross the same interface tips. Even if favorable outcomes
and arbitrary action choices are allowed, a room requires at least five actions
and a connector requires at least six. Excursions backward across tips cannot
reduce this lower bound because all action costs are positive and interfaces
carry no changing state. Thus any policy has best cost at least `11k−6`.

The all-(5,16) strong policy attains that best cost and has finite worst cost
`27k−11`. Every cyclic proper policy has infinite worst cost and is dominated
by that strong policy. The displayed finite front is the complete front under
both strong and strong-cyclic semantics.

## Heterogeneous rooms

The interface argument explains how to compose certified local fronts, but
**different rooms need not yield four distinct points**. A wider 5×4 room B with
the same ports has verified local front (6,19), (7,14). A and B both sacrifice
one best-case action for their safer option. Their two mixed choices therefore
tie on best cost, and the better worst cost dominates the other mixed choice.
The [bounded follow-up report](open-room-followup-report.md) checks this negative
control and the four-A calibration, with independent complete references and
BOAND policy replay. It makes no impossibility claim about heterogeneous maps.
