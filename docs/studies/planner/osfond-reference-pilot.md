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

## Reference-stage results

Run `runs/osfond_reference_pilot/2026-12-06T14-17-47Z-6f602885/`, implementation
`36760345002d5e2fb074f7721908f8dd5cdff5d4`. All 56 jobs finished with exit code
zero; source, selected original/prepared inputs and backend hashes were verified
unchanged. No execution, language or memory-limit error occurred. Nine searches
returned incomplete at the cooperative deadline; these are not infeasibility
proofs. All 37 available references were independently replayed and optimal.
No run returned only an uncertified incumbent.

| Outcome | Classical | Robust acyclic |
|---|---:|---:|
| Optimal reference | 27 | 10 |
| Proven no full-goal solution in this policy class | 0 | 10 |
| Unavailable at limit | 1 | 8 |
| Execution/language/memory error | 0 | 0 |

The run took 178.72 seconds including execution and final reporting. Maximum
reported child-process peak RSS was 2,870,096 KB. These describe one bounded
construction attempt, not comparative performance estimates. Whole-job limits
include grounding; for example, Zenotravel p8 classical spent approximately
0.18 seconds grounding, 0.06 seconds initializing hmax and 57.75 seconds searching
(208,621 expansions). Its missing reference is search-limited, not a parser error.

All costs below are exact optima where present. “No acyclic policy” is a completed
proof; “limit” means no reference was found within this attempt. Dashes in the
ratio column mean unavailable; the 0/0 control is undefined.

| Domain | Instance | Classical | Robust | Robust outcome | Robust/classical |
|---|---|---:|---:|---|---:|
| acrobatics | p1 | 2 | — | No acyclic policy | — |
| acrobatics | p5 | 17 | — | No acyclic policy | — |
| beam-walk | p1 | 4 | — | No acyclic policy | — |
| beam-walk | p4 | 32 | — | No acyclic policy | — |
| blocksworld | p1 | 5 | — | No acyclic policy | — |
| blocksworld | p7 | 8 | — | No acyclic policy | — |
| chain-of-rooms | p1 | 18 | 27 | Optimal | 3/2 |
| chain-of-rooms | p6 | 118 | — | Limit | — |
| doors | p1 | 2 | 3 | Optimal | 3/2 |
| doors | p8 | 9 | 10 | Optimal | 10/9 |
| earth-observation | p1 | 9 | — | Limit | — |
| earth-observation | p9 | 18 | — | Limit | — |
| elevators | p1 | 13 | 13 | Optimal | 1 |
| elevators | p7 | 22 | — | Limit | — |
| first-responders | p1 | 3 | — | No acyclic policy | — |
| first-responders | p6 | 8 | — | Limit | — |
| icylake | p01 | 4 | — | No acyclic policy | — |
| icylake | p16 | 4 | 8 | Optimal | 2 |
| islands | p1 | 1 | 3 | Optimal | 3 |
| islands | p6 | 1 | 3 | Optimal | 3 |
| miner | p1 | 5 | — | Limit | — |
| miner | p10 | 7 | 12 | Optimal | 12/7 |
| tireworld | p1 | 5 | — | No acyclic policy | — |
| tireworld | p8 | 2 | — | Limit | — |
| tireworld-truck | p1 | 3 | 10 | Optimal | 10/3 |
| tireworld-truck | p38 | 5 | — | Limit | — |
| zenotravel | p1 | 0 | 0 | Optimal | Undefined (0/0) |
| zenotravel | p8 | — | — | No acyclic policy | — |

The nine positive paired references have ratios from 1 to 10/3. Miner p1's
robust optimum 16 was found in the separate final smoke but not within the full
pilot attempt. Its replayed smoke policy establishes feasibility; the full run's
limit remains a limit. The table deliberately does not splice results from
different attempts. Both artifacts remain available for follow-up.

Machine-readable evidence is in the run's `manifest.json`, `report.json`,
`progress.json` and per-job raw output, execution records and `reference.json`.
`outputs/osfond-reference-pilot/paired-results.csv` and `summarize.py` contain a
derived table and its generator; these ignored artifacts do not replace the raw
run. The source audit and per-instance generation records remain committed.

## Construction implications and pending review

A finite robust full-goal reference cannot be the universal normalization anchor
for this source collection: ten selected tasks provably have none, independently
of the eight resource-limited cases. They can still be meaningful oversubscription
tasks when stopping short of all hard goals is allowed. Removing them because
the reference is missing would select on solvability and change domain coverage.

Uniform all-outcome classical references are available more broadly: 27/28 here,
including 26 positive costs. They are useful as a reproducible initial budget
scale, but do not by themselves establish comparable robust difficulty. The
observed ratios already vary substantially. My recommendation for the next stage
is to retain classical cost as the initial scale, keep robust cost as a diagnostic
where available, then examine actual OS utility/budget behavior on the fixed
selection before freezing any sweep. Distinguish the zero-reference control and
the unresolved classical task explicitly; do not silently substitute cost one,
reuse a nonuniform historical plan or drop either task.

Review should decide the treatment of those two normalization exceptions and
the proposed uniform utility schemes before OS task generation/calibration.
No OS construction, utility assignment, budget sweep or full scientific campaign
has been run. Reference availability measures this implementation and resource
allowance; it is not a general hardness or unsolvability claim.

See [campaign commands and exact protocol](../../../campaigns/osfond_reference_pilot/README.md).

Follow-up after review: the user retained Katz's goal-10 / 5%-facts / utility-1–5
construction and authorized the completed
[construction calibration](osfond-construction-pilot.md). Its frozen metadata
and report specify the two normalization controls and limited sensitivity sample.
