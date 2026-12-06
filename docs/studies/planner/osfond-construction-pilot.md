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

## Calibration execution

The authorized 188-query pilot follows the validated implementation commit.
Results and construction implications will be recorded here. Keep this study's
coverage and sensitivity limitations explicit before fixing the main comparison.
