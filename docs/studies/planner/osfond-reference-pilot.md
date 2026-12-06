# Original-task reference pilot

6 December 2026. Parent `8db39c7`, branch `codex/osfond-positive-costs`.
The user authorized the reference-cost stage of the benchmark reconstruction
pilot. Utility assignment and budget calibration follow review of this stage.
This is a construction feasibility study, not a planner performance comparison.

## Protocol and implementation

Definition 1 audits 248 numbered original tasks in 14 domains: 218 from the
uploaded original-domain archive and 30 Icylake tasks from the preserved ICAPS
collection. The separate Icylake motivating example is recorded but not ranked.
Structural deduplication removes one duplicate. For each domain, rank by object
count and identifier and select the smallest and upper median. All 28 selections
are fixed before search; availability and solvability never filter the selection.
Source hashes, selection ranks and preparation records are frozen in
`benchmarks/osfond/reference_pilot_v1/`. Original files are byte-identical copies.

The reference preparation retains every nondeterministic outcome, including
no-ops and Miner bad-gold outcomes. Historical determinization files are not used.
Finite universal preconditions are expanded over the typed object universe;
problem objects mentioned by the resulting domain become domain constants.
Negative equality becomes an immutable relation containing exactly unequal
object pairs. Original hard goals remain mandatory. Unit cost is charged once
per original action. Unsupported constructs fail explicitly. This preparation
is specific to the reference campaign and does not change existing planner paths.

Each selected task has two jobs under identical limits: four workers,
6,000,000 KB virtual memory and 60 seconds per whole job, with a 58-second
cooperative deadline including grounding. Pinned direct Fast Downward grounding
and native all-outcome hmax are used in both methods.

- The classical reference is unit-cost A*, with reopening and an admissible
  OPEN bound for certifying the best all-outcome deterministic plan.
- The robust reference is worst-cost-first search over partial stationary
  policies, using exact prefix costs plus the MaxSum bound at open states.
  Every cycle is rejected, and every closed leaf must satisfy the original
  hard goals. A complete acyclic policy gives a finite worst-cost reference.

The robust lower bound is admissible: an all-outcome classical hmax lower-bounds
every goal-reaching continuation, so the maximum of prefix cost plus that bound
over open states lower-bounds every completion's worst trajectory. Explicit
cycle rejection is appropriate here because every action has positive cost and
a cycle permits unbounded execution cost. A completed search with no acyclic
policy does not establish absence of strong-cyclic solutions.

Both searches checkpoint incumbents before proving optimality. Independent
Python transitions replay classical plans. Robust replay checks every outcome,
non-goal decision applicability, closure, acyclicity and the longest goal path.
Search uses the native task interface; replay uses the grounded Python task.
Independent finite-state oracles additionally test the search mathematics.

Reports separate proven optima, feasible incumbents, proven acyclic infeasibility,
resource-limited unavailability and execution errors. Ratios are incumbent-cost
ratios unless both values are optimal. An initially satisfied hard goal has
reference zero and is explicitly excluded from division-based normalization.
The frozen smallest Zenotravel task is such a control; it is not replaced.

## Validation before the full reference stage

All 307 tests pass without skips, including 70 generated finite-state examples
compared with exhaustive stationary-policy and classical shortest-path oracles,
initial goals, strong-cyclic-only tasks, interrupted searches, compiler truth
tables and native grounding. Full logs are in
`outputs/osfond-reference-pilot/tests.log`.

The journal smoke passes before/after: 14/14 complete, 12/12 solvable solved,
two unsolvable without policies and 14 replayed policies (12.20/11.99 seconds).
Runs are `runs/journal_development/2026-12-06T14-00-24Z-smoke-ed7096dc/`
and `runs/journal_development/2026-12-06T14-16-09Z-smoke-e72cd63c/`.
These single suite times are correctness diagnostics, not speedup measurements.

Existing OS/FOND definition-3 smoke passes before/after with 32 queries and
40 replayed policies (4.80/4.63 seconds). The after run is
`runs/osfond_icaps2027/2026-12-06T14-16-29Z-smoke-37cbf38e/`.
The final dry-run manifest confirms 56 jobs, fixed selections, four workers,
60 seconds and 6,000,000 KB/job (`outputs/osfond-reference-pilot/manifest-final.json`).

The six-job reference smoke passes at
`runs/osfond_reference_pilot/2026-12-06T14-13-40Z-4645eeb6/`:
Acrobatics p1 has classical optimum 2 and no acyclic full-goal policy;
Miner p1 has classical optimum 5 and robust optimum 16; Zenotravel p1 has
both optima 0. An earlier smoke reached the deadline on Miner robust search;
availability is consequently specific to each bounded attempt.

The first compiler attempt failed native grounding because expanded universal
conditions referenced problem objects from the domain. Promoting those objects
to constants fixed that error without changing the universe. The failed test,
compiler snapshot and preliminary generated files remain under
`outputs/osfond-reference-pilot/` (`targeted-tests.log`,
`reference_pddl-attempt1.py`, `freeze-attempt1/`). No published input was changed.

## Execution and pending review

The authorized 56-job reference run follows the validated implementation commit.
Its results will be recorded here before deciding the utility/budget protocol.
No OS construction, utility assignment or full scientific campaign is launched
by this reference-stage command. Availability measures this implementation and
resource allowance; it is not a general hardness or unsolvability claim.

See [campaign commands and exact protocol](../../../campaigns/osfond_reference_pilot/README.md).
