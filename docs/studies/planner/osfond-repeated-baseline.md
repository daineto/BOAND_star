# Repeated constrained OS/FOND baseline

4 December 2026. Parent `3c7aa43df544658c37e55035883addedec9b5db3` on
`codex/osfond-positive-costs`. The user requested an implementation of repeated
constrained optimization as an exact alternative to joint frontier search.
This report specifies the baseline and its correctness validation. It does not
claim a runtime advantage or replace the rejected paper's experimental campaign.

## Algorithm and scope

The API is `repeated_constrained_search(task, RobustQuery(B), ...)`, exported
from `planner.osfond`. The CLI selects it with `--algorithm repeated`; the
default remains `--algorithm joint`. The algorithm version is
`repeated-constrained-v1`; existing joint search is `joint-frontier-v1`.
Both solve the same joint utility query with the same representative guarantee.
Scalar-only queries are rejected by the repeated enumerator.

Work in loss space, where both Lmax and Lmin are minimized. Set e to no threshold
initially. Repeatedly solve:

```
minimize Lmax
tie-break by Lmin, then Cmax, then Cmin
subject to Cmax <= B
           Lmin < e  (except in the first solve)
```

If the scalar solve is optimal, output its policy and replace e with that
policy's Lmin. If the scalar solve proves infeasibility, enumeration is complete.
If interrupted, return only earlier certified points and mark enumeration
incomplete. For k frontier points there are k optimal scalar solves and one
final infeasibility solve. Finding all points without that last result does not
by itself certify complete coverage.

The strict threshold is exact, with no numerical epsilon or integrality
assumption. This works for the supported exact rational costs and utilities.
It also recovers unsupported intermediate Pareto points, unlike a sweep of
positive weighted-sum utility objectives. The regression example has utility
pairs (4,4), (1,7) and (0,10): the middle pair lies below the segment connecting
the endpoints but is still nondominated. Tests include the same construction
scaled by 1/1000003.

## Why enumeration is exact

The shared scalar worker uses the same admissible policy bounds as joint search.
A partial policy is infeasible under the current strict threshold when its
Lmin lower bound is at least e. Otherwise it remains eligible. This constraint
does not introduce a utility-conditioned execution-cost estimate: execution
bounds remain unconditional.

The worker orders OPEN by `(Lmax,Lmin,Cmax,Cmin)` and stops at the first proper
solution removed from OPEN. All queue components lower-bound each completion
and equal its exact vector on solutions. Consequently no feasible completion
with a smaller lexicographic vector can remain behind that solution. This
argument requires admissibility, not consistency, because the shared search
enumerates policy extensions rather than closing states by heuristic values.

The first point has minimum Lmax and, among those, minimum Lmin. Any other
nondominated utility point must have strictly smaller Lmin and larger Lmax;
otherwise it is dominated by that first point or would have won its tie-break.
The same argument applies after every threshold update. Tightening to strict
Lmin improvement therefore discards no remaining nondominated point. There are
finitely many stationary policies over a finite grounded task, so the sequence
ends. Infeasibility under the final threshold establishes complete coverage.
The Cmax/Cmin tie-breakers ensure a four-dimensionally nondominated representative
for each utility point, matching the joint algorithm's specification.

The scalar worker is an early-exit mode of the shared stationary-policy engine;
it does not enumerate a complete joint frontier on each call. Every scalar
round starts a fresh OPEN and policy search. Grounding and successor caches are
shared. One heuristic model is shared across all rounds, including its
state/budget and state/budget/depth caches. The tightening Lmin constraint does
not affect those estimates, so their reuse is safe and avoids an artificially
weak baseline that recomputes identical state estimates at each restart.

## Resources, records and interpretation

One timeout and one expansion allowance apply to the entire sequence. Each
round receives only the remaining allowance. Heuristic model setup is charged
once; heuristic evaluation times accumulate across all rounds. AND/OR's
cooperative callback uses the global enumeration deadline. The external runner
additionally enforces the whole-process timeout and virtual-memory limit.
CLI search timing excludes the one shared preprocessing pass, as for joint
search; campaign job timing includes it. Cooperative search checks can overrun
during atomic grounding/cutoff work, as documented for existing heuristics.

JSON schema 1 adds `algorithm` and `rounds`. Each round records its exact strict
threshold, optimal/infeasible/incomplete status, exact vector, counters, internal
duration, cumulative elapsed time, heuristic setup/evaluation times and cumulative
cache statistics. The first optimal round's elapsed time measures the first
certified frontier point, not just an arbitrary feasible policy. Earlier points
remain valid global nondominated representatives if a later round times out.

Aggregate counts sum per-round work; maximum OPEN is the maximum across the
sequential rounds. `scalar_calls` records actual calls. Final cache statistics
are reported once; round snapshots are cumulative and must not be summed.
The final infeasible scalar query is an expected completion result, not a claim
that the original OS/FOND task is unsolvable.

This is a matched shared-engine constrained optimization baseline. It is not an
independent external AND* implementation or a claim about all single-objective
planners. It has explicit lexicographic tie-breakers so it computes comparable
representatives, not just an arbitrary optimum of the primary scalar criterion.

## Validation protocol

Before implementation, both required suites passed:

| Suite | Result | Artifact |
|---|---|---|
| Journal definition 9 | 14/14 complete, 14 policies replayed; 11.69 s | `runs/journal_development/2026-12-04T14-53-27Z-smoke-1a0e6db3/` |
| OS/FOND definition 2 | 48/48 queries, 52 policies replayed; 5.87 s | `runs/osfond_icaps2027/2026-12-04T14-55-24Z-smoke-ac6bb9fb/` |

Final validation passed:

| Check | Result | Artifact |
|---|---|---|
| Full unit suite | 299 passed, no skips; 57.415 s | `outputs/osfond-repeated-baseline/tests.log` |
| Existing OS/FOND definition 2 | 48/48 queries, 52 policy replays; 6.18 s | `runs/osfond_icaps2027/2026-12-04T15-03-53Z-smoke-bd3aec33/` |
| Matched definition 3 | 32/32 queries, 40 policy replays; 4.71 s | `runs/osfond_icaps2027/2026-12-04T15-04-15Z-smoke-df8ebbdb/` |
| Final journal smoke | 14/14 complete, 12/12 solvable solved, two unsolvable with no policies, 14 replays; 11.74 s | `runs/journal_development/2026-12-04T15-04-46Z-smoke-f6f00a37/` |

All 16 matched joint/repeated pairs have identical metric-vector sets. The
repeated half completes 36 scalar solves: 20 optimal points and 16 final
infeasibility results. Raw stderr is empty and every job returns success.
Dedicated validation independently replays all exported policies and checks
frozen exact expectations. Existing OS/FOND and journal solution costs and
search-work counters are unchanged before/after. The unchanged definition-2
dry-run manifest differs only in source hashes; definition 3 preserves its
matched joint jobs, selection, input hashes, grounder and resource limits.
Source/input/pinned-backend hashes were verified at suite completion.

`tests/test_osfond_repeated.py` compares full query fronts and representative
vectors against exhaustive original stationary-policy enumeration and independent
trajectory replay. It checks all four heuristics, AND/OR depths 0 through 3,
unsupported intermediate points, fine rational utilities, duplicate/dominated
representatives, shared-state budgets, positive cycles, zero budgets and very
large utilities. It also checks total expansion allowances, decreasing timeout
allowances, incomplete enumeration with certified points retained, final
infeasibility requirements, shared heuristic caches, exact CLI replay and
explicit incomplete exit codes.

Campaign tests verify matched selection, commands, heuristics, grounding and
resource limits, then reject algorithm mismatches, missing final solves, wrong
thresholds and altered scalar objective vectors. Frozen expected frontiers are
also independently derived by complete original-policy enumeration.

`osfond_icaps2027` definition 3 supplies an opt-in analytical smoke: four frozen
inputs, joint and repeated enumeration, all four heuristics, 32 jobs, 40 expected
policy replays. All jobs request both utility objectives and compute comparable
outputs. Definition 3 reuses the exact input manifest, hashes and metric
expectations from definitions 1/2. Their old definitions and default commands
are preserved. Use:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --repeated-baseline --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --repeated-baseline
```

All suites run separately with four workers, 6,000,000 KB/job, fixed seed/hashseed
zero and the unchanged pinned direct-FD grounder. The analytical job limit is
30 seconds including all scalar rounds; suite limits remain 60 seconds.
Raw logs, manifests, comparisons and provenance are under
`outputs/osfond-repeated-baseline/`. A preliminary full-test invocation was
interrupted after identifying a deadline-test clock mock that needed the newly
used setup timer; its log is retained separately. The mock was corrected before
the final validation. No planner result or expected metric was changed to obtain
agreement.

This smoke is a correctness gate, not evidence for a speedup or a full redesign
of the paper's benchmark selection. A subsequent performance comparison needs
fixed representative OS/FOND tasks, repeated matched timings, full-frontier
coverage, total search work/memory and explicit treatment of timeouts. No full
campaign, merge, push or published/frozen-data modification is performed here.
