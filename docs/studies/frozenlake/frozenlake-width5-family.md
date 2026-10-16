# Width-5 open-room family: height and front-size controls

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

For a width-5 room of **any integer height h >= 5**, with its bottom-right tile
blocked, entry on row 2, exit on row 1, and the preserved three-tile horizontal
ports, the complete local Pareto front is

```
(best, worst) = (6,20), (7,15).
```

Rows are numbered from zero at the bottom. The interior remains open except
for that one blocked corner. Increasing height preserves the two-point front;
it does not necessarily increase runtime monotonically. This is a finite
computer-checked certificate plus an analytic extension argument, not a
proof-assistant formalization. It applies to this width and these ports, not
to all entry placements or arbitrary rectangular rooms.

## A simpler independent exact oracle

`analysis.finite_policy_oracle` enumerates simple favorable paths within a
best-cost budget. Fixing the action chosen at every state of such a path
preserves stationary-policy semantics and all nondeterministic outcomes.
For the remaining choices, unit-cost minimax reachability computes the minimum
finite worst cost and a stationary witness.

Every finite policy has a simple shortest path. Enumerating all paths within a
budget therefore finds the minimum worst cost among policies meeting that
best-cost budget. Budgets start at the independently computed minimum proper
best cost and stop when the unrestricted minimum finite worst cost is reached.
Cyclic proper policies contribute at most the minimum proper best cost paired
with infinity. Limits raise an error rather than report an incomplete front.
The oracle was checked against full reachable-policy enumeration on 160 random
six-state tasks, including cycles and dead ends, plus targeted tests.

An initial optional SciPy/HiGHS model agreed on the local fronts and a connected
pair, but a more general formulation hit its bounds on larger rooms. It was
replaced by the simpler dependency-free path oracle; prototype source and
measurements remain in ignored artifacts. No planner algorithm was changed.

## Finite certificate at height 5

`analysis.width5_room_certificate` constructs the original PDDL and grounds its
typed actions independently. It checks these facts:

- The smallest possible favorable-path length, even without properness, is 6.
- There are exactly two shortest favorable paths, both confined to rows 1–2.
- The global minimum finite worst cost is 15.
- Fixing the actions of those two shortest paths gives worst-cost lower bounds
  of 20 and 22, respectively.
- There are strong stationary witnesses attaining (6,20) and (7,15).

The lower bounds are stored as finite state potentials V. At the goal V=0;
for every allowed action at every other state,

```
V(s) <= 1 + max(V(t) for t in outcomes(action)).
```

For a strong policy, repeatedly choosing an outcome that satisfies this bound
must eventually reach the goal. Telescoping the inequalities shows that its
worst cost is at least V(initial). The certificate checks every inequality,
including states outside the witness policy. States without a finite minimax
value receive the finite cap equal to the base task's state count; the
inequalities are checked for that assignment as well.

## Why the certificate extends to every height >= 5

Extend each base potential by assigning every tile above row 4 the potential
of the tile in the same column on row 4. Preserve potentials on the ports and
all lower rows. For the two constrained certificates, preserve the fixed
shortest-path actions, which all lie below row 3.

The potential inequalities survive every possible change of height:

1. Horizontal actions above row 4 have the same column structure as row 4.
2. Vertical actions entirely in the upper region have an outcome with the
   same potential as their source, so their inequality is immediate.
3. A downward action from row 5 has a row-4 outcome with its source's potential.
4. An upward action from row 3 gains at most a row-5 outcome; its potential
   equals that of the already present row-4 outcome.
5. Downward actions from row 4 and all remaining lower actions are unchanged.
   Top-wall stopping outcomes also retain the same clamped potential.

The base witnesses never select an upward action whose outcomes change when
new rows are added. Their exact reachable transition graphs and costs therefore
remain valid. The implementation explicitly checks the lifted inequalities
and original-PDDL witness outcomes at heights 5, 6, 7, 8, 10, 20 and 40. The
case argument above, rather than this finite sample, supplies the extension to
arbitrary height.

A path of cost 6 requires five horizontal actions to cover the ten-column
start-to-goal displacement and one downward action. It cannot visit upper
rows. Thus the two certified shortest routes remain exhaustive at every
height. Any policy with best cost 6 has worst cost at least 20. Every other
finite policy has integer best cost at least 7 and worst cost at least 15.
The two witnesses dominate all these possibilities except their own pairs.
Cyclic policies cannot have best cost below 6 and are dominated by (6,20).
This establishes completeness of the displayed front.

## Composition and front size

The [existing interface argument](open-room-composition.md) applies unchanged:
port tips are mandatory even under slips; attaching bent connectors changes
no interior transition; a strong policy cannot return across a tip without
forming a cycle. Best and worst costs add independently. Each connector costs
(6,11).

For k identical width-5 rooms of height h >= 5, choosing the safer local policy
in j rooms gives the complete front

```
best  = 12k - 6 + j
worst = 31k - 11 - 5j,       j = 0,...,k.
```

There are exactly **k+1 distinct finite cost pairs**. All-fast attains the
minimum possible favorable cost, so cyclic policies add no Pareto point.
Height 4 is a separate verified local case with (6,19),(7,14), yielding
`worst = 30k - 11 - 5j` with the same best-cost formula.

## Targeted results and difficulty limitations

| Room / composition | Complete independent front | BOAND* FD/hmax observation |
|---|---|---|
| 5×4, one room | (6,19), (7,14) | 0.214 s; 4,293 expansions |
| 5×5, one room | (6,20), (7,15) | 5.600 s; 73,963 expansions |
| 5×6, one room | (6,20), (7,15) | No policy before 30 s invocation timeout |
| 5×4, two rooms | (18,49), (19,44), (20,39) | No policy before 30 s invocation timeout |
| 5×5, two rooms | (18,51), (19,46), (20,41) | BOAND* not run |

All timings are single observations and search excludes preprocessing. The
30-second limits apply to whole planner invocations, not just search. A timeout
is not unsolvability. Earlier emitted policies were independently replayed;
connected oracle witnesses are evaluated against original-PDDL action outcomes.
The dependency-free oracle independently checks single rooms at heights
4–10, 12, 16, 20 and 40, and both connected pairs. Its two-room checks take
less than a second in these observations, but these are reference-generation
times, not a comparison against an equivalent general planner.

The family supplies separate height and stage-count parameters. Its quality
structure is established; a monotonic or quantitative law for BOAND* difficulty
is not. No frozen benchmark collection or campaign has been changed, and no
full experiment campaign was launched.

Subsequent [PRP checks at heights 4–10](prp-width5-report.md) found approximately
12–13 ms search intervals and identical cyclic policy graphs across all sizes.
Thus the observed BOAND* difficulty increase does not generalize to PRP's
satisficing search on this family.

## Reproduction and evidence

```
PYTHONHASHSEED=0 .venv/bin/python -m analysis.width5_room_certificate outputs/frozenlake-width5-path-checks/general-certificate.json
PYTHONHASHSEED=0 .venv/bin/python -m unittest tests.test_finite_policy_oracle tests.test_width5_room_certificate tests.test_frozenlake_rooms tests.test_open_room_followup -v
```

Generate candidates with the existing room generator using `--width 5`,
`--height h`, and `--stages k`. Its `--verify` option still uses the older
reachable-policy enumerator and may reach its limit on these harder rooms;
it has not been silently switched to the new oracle.

Raw inputs, commands, outputs, independent references, witnesses and source
hashes are in `outputs/frozenlake-width5/`,
`outputs/frozenlake-width5-structure/` (initial prototype),
`outputs/frozenlake-width5-refined/`, and
`outputs/frozenlake-width5-path-checks/`. The latter includes the general
certificate, per-size exact results and validation log. Historical source
snapshots of the optional solver prototype are preserved in the prototype
folder; the retained implementation requires no new runtime dependency.
