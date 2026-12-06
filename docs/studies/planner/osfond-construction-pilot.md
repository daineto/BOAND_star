# Katz-style FOND construction calibration

6 December 2026. Parent `287f7e4`, branch `codex/osfond-positive-costs`.
The user approved proceeding after reviewing the reference pilot and confirmed
retaining Katz's 10 / 5% / 1–5 utility rule. This is the next construction stage;
the full scientific planner comparison remains separate.

## Frozen protocol

The [campaign protocol](../../../campaigns/osfond_construction_pilot/README.md)
specifies the inherited utility rule and every operational adaptation. All 28
original tasks remain. Seed 0 is primary. A fixed alternating-size subset with
one task per domain has seed 1 at only two budget levels. Selection precedes OS
search and cannot depend on comparative outcomes. All original outcomes and unit
costs survive; original positive/negative hard goals become optional utility-10
literals. Eligible incidental rewards are grounded non-goal dynamic facts of
original predicates; static/compiler facts are excluded. The sample size is
floored with no forced minimum, and sampled weights are integers 1–5.

Twenty-six positive classical anchors use floored multipliers 1/2, 1, 3/2, 2, 3,
4. The zero-reference and unresolved Zenotravel tasks use an explicitly separate
absolute grid 0, 1, 2, 4, 8, 16. The above-reference levels explore the classical
versus robust cost gap; these differ from Katz's original 25/50/75/100% sweep.
No reference cost is silently substituted or selected task removed. None of
these choices constitutes the finalized paper construction or guarantees utility
saturation.

The independent reference supplement uses Pyperplan greedy hFF, not the native
hmax A* from stage 1. Zenotravel p8 reached its 60-second/6,000,000-KB limit with
no plan; this establishes no unsolvability. Request, execution, output and worker
hashes are retained under
`outputs/osfond-construction-pilot/zenotravel-p8-reference/`, with hashes in the
frozen construction manifest. No stronger unbounded follow-up was attempted.

The frozen collection has 42 assignment templates, shared domains by hash and
per-template metadata. Source tasks and the frozen reference collection remain
unchanged. There are 166 distinct primary budget queries, 22 additional sensitivity
queries and six sensitivity cases that reuse primary results because assignments
are identical. Thus 188 jobs cover 194 nominal comparisons after primary budget
deduplication. No full seed-by-budget product is used.

Use joint search with Katz hmax, both utility objectives, direct FD grounding,
four workers, 6,000,000 KB virtual memory and 30 seconds per whole job. A 25-second
cooperative allowance includes preprocessing and heuristic setup and reserves
time for replay/output. Every returned policy is independently replayed, including
its original goal count. Only completed fronts establish exact multiplicity,
utility saturation and budget monotonicity. The feasible stopping policy is
checkpointed before search; absent search answers never establish infeasibility.

## Validation and implementation record

The initial 315-test full suite passes without skips (58.338 s). Eight targeted
construction tests cover utility precedence, exact sampling size, deterministic
generation, negative goals, budget rounding/deduplication, explicit controls,
frozen selection, transition preservation and analysis completeness gates.
Later exact goal-count serialization and reporting changes are exercised by the
final smoke/analysis command. Logs are in `outputs/osfond-construction-pilot/`.

All 42 assignment templates pass the grounded transition audit
(`transition-audit.json`): grouped original actions, outcome preconditions/effects,
initial transition facts and unit costs agree with reference preparation.
Unused negative-hard-goal complements can disappear when goals become optional;
the audit projects away only such compiler effects, keeping all original effects
and every action precondition. Native search and Python replay remain separate.

The first generated collection exposed the frontend's rejection of explicit
root-object types on the generated inequality predicate. The next audit exposed
PDDL declaration ordering after universal expansion. Both were fixed before the
final freeze by equivalent untyped root arguments and canonical section ordering.
Preliminary uncommitted collections remain in `freeze-attempt1/`,
`freeze-attempt2/`, `freeze-attempt3/` under the ignored output directory.
The first audit also treated an unused hard-goal complement as a transition
change; its diagnostic is preserved in `signature-diff.log`.

The journal before smoke passes 14/14 complete, 12/12 solvable solved and 14
policy replays (11.86 s), at
`runs/journal_development/2026-12-06T14-33-28Z-smoke-60a2305f/`.
The existing OS/FOND before smoke passes 32 queries/40 replays (4.79 s), at
`runs/osfond_icaps2027/2026-12-06T14-36-19Z-smoke-48776953/`.
Its first attempt's source guard detected the concurrently added, unused
independent-reference worker. That attempt failed validation and was retained;
the repeat used fixed sources. No success is claimed for the rejected attempt.

The initial five-query construction smoke passes at
`runs/osfond_construction_pilot/2026-12-06T14-46-34Z-18d5a10a/`.
Independent tiny-task reasoning gives Acrobatics utility pairs (10,10) at B=1
and (10,20) at B=2; Doors gives (0,0) at B=1 and (0,10) at B=2. Zenotravel p1 at
B=0 must return its initial pair (20,20). The final smoke enforces these exact
expectations in addition to independent replay.

After checks: journal smoke passes the same 14 cases/14 replays (12.42 s), at
`runs/journal_development/2026-12-06T14-47-49Z-smoke-e860b71f/`. Existing OS/FOND
smoke passes 32 queries/40 replays (4.34 s), at
`runs/osfond_icaps2027/2026-12-06T14-48-30Z-smoke-96d9a915/`. These single-run
suite times are correctness diagnostics, not comparative performance evidence.
Final construction smoke passes all five exact checks at
`runs/osfond_construction_pilot/2026-12-06T14-48-42Z-ce9c2541/`. Its analysis export
has five CSV rows and a complete summary (`outputs/osfond-construction-pilot/smoke-analysis/`).
Final dry-run manifest confirms 188 distinct jobs, six reuses and fixed limits.
Every final PDDL file is byte-identical to the successfully audited collection.
After the pilot and final analysis/export implementation, the complete suite
passes again: 315 tests, no skips, 58.632 seconds
(`outputs/osfond-construction-pilot/tests-postpilot.log`). Report totals, input
hashes, all 188 CSV rows, 28 sensitivity comparisons and local links were checked.

## Calibration execution

Run `runs/osfond_construction_pilot/2026-12-06T14-49-37Z-9152cdac/` at implementation
`6ae0603d20336913d30af8ad4726f8bb48d3e6a0`. All 188 workers exited zero; every
input/source/backend identity check passed. There were no execution errors,
memory failures or external timeouts. Ninety-nine searches returned incomplete
at their cooperative allowance. These are execution successes with incomplete
searches, not solved queries or unsolvability proofs.

| Profile | Executed queries | Complete fronts | Incomplete searches | Complete multiple-point fronts |
|---|---:|---:|---:|---:|
| Primary seed 0 | 166 | 81 | 85 | 20 |
| Additional sensitivity seed 1 | 22 | 8 | 14 | 4 |
| Total | 188 | 89 | 99 | 24 |

All 188 stopping-policy checkpoints replayed, and all 141 reported search policies
passed independent cost/utility replay. Twenty-five incomplete searches returned
additional feasible policies; 74 returned no search answers beyond the separately
recorded stopping policy. Completed fronts pass 58 adjacent-budget monotonicity
checks. No incomplete case enters exact frontier/saturation counts.

Execution/reporting took 673.29 seconds (11.22 minutes). Maximum reported child
peak RSS was 1,328,348 KB. Raw per-query preprocessing/search/heuristic timings,
expansions/generations, memory and policy outputs remain in the run and exported
CSV. These are descriptive single-run measurements, not performance comparisons.

| Domain | Primary complete / queries | Complete multiple-point fronts | Complete upper-bound attainment | Sensitivity complete / extra queries |
|---|---:|---:|---:|---:|
| acrobatics | 7/12 | 1 | 0 | 0/0 |
| beam-walk | 7/12 | 6 | 0 | 0/2 |
| blocksworld | 3/12 | 3 | 0 | 1/2 |
| chain-of-rooms | 5/12 | 2 | 3 | 0/2 |
| doors | 7/12 | 0 | 4 | 0/0 |
| earth-observation | 1/12 | 0 | 0 | 0/2 |
| elevators | 1/12 | 0 | 0 | 0/2 |
| first-responders | 7/12 | 0 | 0 | 0/2 |
| icylake | 5/12 | 2 | 0 | 1/2 |
| islands | 8/10 | 4 | 2 | 2/2 |
| miner | 4/12 | 2 | 0 | 1/2 |
| tireworld | 11/12 | 0 | 0 | 2/2 |
| tireworld-truck | 7/12 | 0 | 1 | 0/0 |
| zenotravel | 8/12 | 0 | 0 | 1/2 |

Twenty-five of 28 tasks have at least one completed primary query; eight have
all their primary budgets complete. Primary multiple-point fronts occur in seven
domains. The 20/81 count is conditional on completion and includes repeated
budgets on the same tasks; it is not an estimate of the prevalence of trade-offs
across all source instances. The remaining cases are retained, not filtered.
Ten completed primary queries reach the additive utility upper bound M; failure
to reach M does not prove a task lacks a full-original-goal policy, since M also
includes incidental rewards that may conflict or be unreachable.

### Budget evidence

The pilot demonstrates why above-classical budgets are relevant, without claiming
a common difficulty interpretation for each multiplier. Tireworld Truck p1 has
classical reference 3, robust full-goal reference 10 and no incidental rewards.
Its complete fronts are (0,0) at B=1; (0,10) at B=3,4,6,9; and (10,10) at B=12.
Restricting budgets to at most the classical reference would never show guaranteed
goal achievement here. This conclusion agrees with the independent reference
stage, rather than relying only on OS search behavior.

The classical anchor solves the original goal conjunction. It is not a plan
known to attain all incidental rewards or the additive utility upper bound M;
calling it a "full-utility cost" would be misleading.

Chain of Rooms p1 (classical reference 18, M=104) has complete fronts
{(40,40),(20,50)} at B=9 and {(100,100),(84,104)} at B=27. At B=36,54,72 it has
the single point (104,104). B=18 is incomplete. Thus the grid spans partial reward,
trade-offs and saturation; computational completion need not vary monotonically
with the budget. The selected cases were not changed to obtain this pattern.

### Utility sensitivity evidence

There are 28 nominal sensitivity comparisons. Six are identical-assignment
controls, all complete, and provide no evidence about resampling. The remaining
22 comparisons use genuine new assignments on 11 tasks. Of these, seven have
both fronts complete, one has only the sensitivity front complete (Islands p6,
B=3), and 14 have both searches incomplete.

Among the seven genuinely resampled complete pairs, three change their numeric
utility points: Islands p6/B=1, Miner p1/B=5 and Zenotravel p8/B=1. Four retain
the same point sets: Blocksworld p1/B=5, Icylake p01/B=4 and Tireworld p8/B=2,6.
All seven retain frontier cardinality. This is a small, completion-conditioned
diagnostic, not a general robustness result or evidence about algorithm rankings.
The sample changes both fact membership and weights, so it cannot isolate their
separate effects. Different total/initial utility also prevents interpreting raw
utility changes as a planner improvement.

For example, Miner p1 at B=5 changes from {(18,18),(4,24)} (initial utility 14,
M=39) to {(13,13),(0,20)} (initial utility 10, M=38). Both fronts are exact. This
shows why the assigned preferences and baseline must be published alongside any
percentage-loss claim. The zero-reference Zenotravel p1 also gains incidental
reward from 20 at B=0 to 24 at B=1 despite already satisfying all original goals;
its zero reference is therefore a real normalization exception, not an empty test.

Seven of the 28 primary tasks have fewer than 20 eligible incidental facts and
therefore no sampled incidental reward under the declared floor rule. Three of
these are in the sensitivity subset, explaining its six identical cases. No
minimum-one reward was introduced to manufacture sensitivity or trade-offs.

### Artifacts and reproduction

The frozen manifest is `benchmarks/osfond/construction_pilot_v1/selection.json`.
The run contains `manifest.json`, `report.json`, `progress.json`, per-query
`result.json` policies and raw execution records. Recreate exported numerical
tables with a fresh output directory:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_calibration \
  runs/osfond_construction_pilot/2026-12-06T14-49-37Z-9152cdac \
  --output outputs/osfond-construction-pilot/analysis-reproduction
```

Current exports: `outputs/osfond-construction-pilot/analysis/queries.csv` (188
rows), `summary.json` and `sensitivity.json` (28 comparisons). Descriptive report
tables and their generator are `report-tables.txt` and `report_tables.py` in the
same parent output directory. Generated artifacts remain ignored; frozen
construction records and this interpretation are committed.

## Reviewer-facing conclusions and remaining decisions

The defensible argument is a published construction rule with a precise FOND
adaptation, references with explicit availability/optimality status, and a fixed
selection/grid chosen before comparative algorithm results. The reference stage
explains why finite robust cost cannot be a universal anchor. This stage confirms
that the resulting tasks can exhibit meaningful trade-offs and explains why a
sweep extending above the classical reference is appropriate. Utilities remain
synthetic preferences, not domain-expert judgments of desirable facts.

The pilot does not establish that six budgets are necessary, that seed effects
are negligible, or that the 30-second coverage is adequate for the paper.
Fifty-one percent of primary queries remain incomplete. Increasing allowance
or evaluating requested heuristic variants may improve coverage, but neither
was silently substituted during calibration. No tasks should be removed because
they time out or have single-point fronts.

For a cheaper main sweep, the principled doubling grid {1/2,1,2,4} is an option
to review before any algorithm comparison. A derived subset of this existing run,
retaining both controls' full absolute grids, has 116 primary queries instead of
166 (50 fewer, 30.1%). It has 62 completed fronts, 15 multiple-point fronts across
the same seven domains, and six upper-bound attainments. This is a subset
analysis, not a new experiment or a change to the frozen six-level pilot.
The 13 primary B=3-reference sensitivity controls would need to remain explicit
if the corresponding secondary assignment is retained in a four-level main sweep;
including those controls and the 22 additional assignment queries would give
151 executed queries rather than 188, a 19.7% reduction for the entire design.
Budget economy must be decided by the protocol and desired range, not by which
planner wins or by maximizing the proportion of nontrivial fronts.

The next review should freeze the main budget grid, per-query allowance and
matched joint/repeated comparison configuration. Keep the primary construction
and small sensitivity study separate in reporting; publish raw utility scales,
initial stopping utilities, theoretical M and replayed goal counts. Claim only
what completed fronts establish. No full scientific comparison was launched.
