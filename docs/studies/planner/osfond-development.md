# OS/FOND development validation

4 December 2026. Development starts from `823e2a3` on
`codex/osfond-positive-costs`, with user authorization to implement subsequent
stages and commit validated milestones. These are feature/correctness changes,
not performance claims. No full campaign, merge or push is authorized here.
See the [plan](../../osfond-development-plan.md) and
[grounded interface](../../osfond-grounded.md).

## Stage 2: two measures and canonical closure

`canonical-terminal-v1` is an opt-in compilation with no original hard goal,
positive original execution costs, zero original utility loss and deterministic
accounting suffixes. Every variable charges maximum-minus-frozen-value once.
Original transitions and logical state identity are preserved. Accounting phase
is explicit logical state; accumulated numerical costs are not logical state.

The shared multi-measure evaluator distinguishes zero-cost SCCs from positive
cycles independently in each measure. Its result is checked against an
independent simple-path/cycle oracle on 200 random graphs with three measures.
Compilation is checked on 120 random original policies using original terminal
utilities and trajectories, plus analytical cyclic, fractional, empty and
invalid-input cases. It preserves `Lmin=M-Umax` and `Lmax=M-Umin`.

Before implementation the first baseline command timed out at the configured
60-second suite deadline before writing a manifest. Its log is retained at
`outputs/osfond-stages/before-smoke.log`; it is a failed baseline attempt.
The unchanged retry passed and is the usable correctness baseline.
Host process inspection found no other planner campaign (an unrelated existing
sampler was left running).

| Check | Result | Artifact |
|---|---|---|
| Before smoke retry | 14/14 complete, 12/12 solvable solved, 14 policies replayed; 13.40 s | `runs/journal_development/2026-12-04T09-56-52Z-smoke-36df3f10/` |
| Stage 2 relevant tests | 46 passed | `outputs/osfond-stages/stage2-tests.log` |
| Stage 2 smoke | 14/14 complete, 12/12 solvable solved, 14 policies replayed; 14.78 s | `runs/journal_development/2026-12-04T10-01-16Z-smoke-d8747f96/` |

Both successful smoke runs use `PYTHONHASHSEED=0`, the fixed journal definition-9
smoke selection, direct FD/hmax, four workers and 6,000,000 KB/job. The pinned
native dependency and bridge are unchanged. Expected Pareto sets match and the
two unsolvable controls complete without policies. Source stays fixed during
each run. Raw smoke logs are in `outputs/osfond-stages/`.

No frozen benchmark, campaign definition, archive or packaged evidence changes.

## Stage 3: finite robust-budget query search

Stage 2 parent: `684868a`. Query definition `robust-utility-v1` supports finite
robust execution budgets with guaranteed, potential or joint utility objectives.
It uses exact full recomputation, one stationary action per logical state,
canonical suffix assignment and the manuscript's full four-dimensional keys.
It rejects optimistic/infinite budgets and reports resource-limited searches as
explicitly incomplete. No unit-cost classical heuristic is consulted.

The eight new query tests enumerate all original stationary decision maps on
35 random small tasks across all three query types, plus analytical cases.
They compare original trajectory/terminal-value query fronts and verify that
every returned representative is nondominated in the full four dimensions.
The archived dominated-representative example returns the cheap policy with
`(Cmin,Cmax,Umin,Umax)=(1,1,10,100)`. Shared-state and boundary-budget tests guard
against treating differing histories as separate decisions.

| Check | Result | Artifact |
|---|---|---|
| Stage 3 relevant tests | 35 passed | `outputs/osfond-stages/stage3-tests.log` |
| Stage 3 smoke | 14/14 complete, 12/12 solvable solved, 14 policies replayed; 13.56 s | `runs/journal_development/2026-12-04T10-05-02Z-smoke-95a430a3/` |

The unchanged stage-2 smoke is the before gate. Smoke settings, expected cost
sets, native build and scientific selections remain unchanged. No timing
improvement is claimed.

## Stage 4: published hmax, restricted PDDL and original replay

Parent: `0cb6f96`. Implemented the published single-secondary-bound hmax
recurrence as `katz-keyder-hmax-v1`, with all-outcome/dual-rail relaxation and
independent bookkeeping goals. The real compilation remains canonical; relaxing
the accounting order preserves the cited max aggregation. Robust remaining
capacity uses the worst incoming execution prefix. Only loss estimates are
budget-sensitive; execution-cost estimates are unconditional. See the interface
guide for the FOND lower-bound argument rather than applying the deterministic
theorem to all queue components without justification.

`osfond-pddl-v1` supports the documented Boolean/constant-action-cost subset,
grounded positive/negative utilities and exact fractional bounds. It explicitly
rejects outcome-dependent costs, general numeric constructs and nonempty original
hard goals. Static utility-only true facts are retained. The parser-only empty
goal/no-op representation adds a fresh immutable identity atom to work around an
ambiguity in the pinned PDDL frontend. Original outcomes and utility are unchanged.
Pyperplan and pinned direct-FD grounding are supported; the new heuristic is
Python, not native unit hmax. Direct grounder output includes pinned translator
provenance. Source input hashes preserve raw Windows line endings.

CLI output includes exact metric strings, version identifiers, preprocessing,
heuristic setup and bound-evaluation timings, explicit completion and independent
original-task replay. `analysis.osfond_replay` evaluates original positive-cost
trajectories and terminal utilities with NetworkX, without the compiled loss
graph or prefix evaluator. CLI search deadlines exclude preprocessing; external
job limits must include it.

| Check | Result | Artifact |
|---|---|---|
| Full repository suite | 253 tests passed, 50.41 s | `outputs/osfond-stages/stage4-all-tests.log` |
| Final OS/FOND focused suite, including added outcome-value validation | 45 tests passed, 3.93 s | `outputs/osfond-stages/stage4-final-targeted.log` |
| First stage-4 smoke, sandbox | Deadline failure: 8 finished, 4 interrupted, 2 pending | `runs/journal_development/2026-12-04T10-21-39Z-smoke-89b3d2e5/` |
| Unchanged sandbox retry | Same suite deadline failure after 8 jobs | `runs/journal_development/2026-12-04T10-23-00Z-smoke-c67aa390/` |
| Identical smoke command on host | 14/14 complete, 12/12 solvable solved, 14 policies replayed; 11.96 s | `runs/journal_development/2026-12-04T10-25-37Z-smoke-baa01600/` |

The host run used the same command, selection, four workers, job resource limits,
hash seed and 60-second suite deadline. Interrupted sandbox jobs had no planner
stdout/stderr; generated wrappers copy the source tree before launching timed
search. Inspection found no competing planner campaign or memory shortage.
The host success distinguishes the observed execution-context failure from a
reproduced planner regression; its exact sandbox cause is unresolved. Failed
attempts are retained, not counted as unsolvability or successful measurements.

Heuristic validation includes the published two-unreachable-soft-goal reference
(hmax 1 versus exact loss 2), own-action-cost budget filtering, exact threshold
fractions, zero-cost fixed points, budget-keyed caching, 60 random deterministic
tasks with exact path/budget oracles, and partial four-bound checks against
independently evaluated robust completions. All scalar/joint query oracle tests
also run with hmax, including the dominated-representative example. PDDL tests
cover static utilities, negative utility literals, parameters/negative
preconditions, no-op outcomes, both grounding paths, invalid input and CLI replay.

One final metadata-only addition records direct-FD translation provenance; its
dedicated parser tests are rerun before commit. No scientific timing comparison,
full benchmark result, old-table reproduction or native heuristic acceleration
is claimed.

## Stage 5: analytical campaign scaffold and final gates

Parent: `0d24936`. Added `osfond_icaps2027` definition 1, with only a smoke
profile. The new frozen `benchmarks/osfond/validation_v1/` collection has one
shared domain, four problems differing only in robust budget, and per-instance
manual-construction/hash records. Its Boolean utility encoding and M=163 are
explicit. It contains static utility, a cheap/expensive representative control,
a utility tradeoff, an optional upgrade and a retry cycle excluded by finite
robust budgets. Its [analytical argument](../../../benchmarks/osfond/validation_v1/README.md)
exhausts the relevant policies; tests independently enumerate original stationary
policies for all query expectations.

The 24 jobs combine four inputs, three utility-query modes and two guidance
modes. Scalar queries are matched shared-engine controls, not a separately
validated external AND* implementation. Full-frontier and scalar outputs differ;
their timings must not be interpreted as equal-output speedups. No full paper
profile is defined or run.

The shared dedicated JSON runner enforces four workers, 6,000,000 KB/job,
30-second whole-job deadlines and a 60-second suite deadline, and cancels worker
sessions on timeout. It preserves manifests, exact commands, source/input hashes,
selected runtime package versions, Git base, native/translator provenance, raw
logs, execution/completion states and peak child RSS. It checks hashes again at
completion. All answers are replayed again independently of the CLI's replay
flag before comparing exact metric vectors. Interrupted/incomplete cases fail.

| Final check | Result | Artifact |
|---|---|---|
| Full repository suite | 258 passed, no skips, 51.97 s | `outputs/osfond-stages/final-tests.log` |
| OS/FOND smoke on host | 24/24 completed, 26 policies independently replayed, exact joint/scalar expectations; 3.73 s | `runs/osfond_icaps2027/2026-12-04T10-36-22Z-smoke-b4d53ccc/` |
| Final journal smoke on host | 14/14 completed, 12/12 solvable solved, 14 policies replayed; 12.53 s | `runs/journal_development/2026-12-04T10-37-08Z-smoke-8b196d7a/` |
| Two identical final dry-run manifests | 24 commands, selection/configurations/limits stable | `outputs/osfond-stages/stage5-dry-run-final.json` |

The suites ran separately. All five successful journal gates (baseline, stages
2/3/4 and final) have identical per-instance Pareto sets, iterations, expansions,
generations and maximum open sizes. The full comparison is retained in
`outputs/osfond-stages/journal-comparison.json`. No speedup is claimed. Native
dependency/build and frozen ICAPS inputs remain unchanged. Documentation links,
patch whitespace and all 29 preserved handoff-file hashes are checked at delivery.

The new timeout-cleanup test caught Python 3.10's separate
`concurrent.futures.TimeoutError` type; the runner now converts it to a clear
suite-timeout exception after cleanup. Final tests verify cancellation and a
failed execution status, plus rejection of incomplete artifacts, altered input
hashes, duplicate policy states and a falsely reported cheap policy whose action
actually executes the expensive alternative.

## Remaining work and interpretation limits

The grounded/compiler/query/hmax path and restricted PDDL adapter are implemented
and validated on independent small cases. This is not a full numeric planner,
an audit of all archived inputs, or a reproduced paper evaluation. PDDL Boolean
utilities do not infer SAS finite-domain groups; explicitly grouped utilities
remain programmatic. Only finite robust Cmax queries are supported. Original
positive cycles can be evaluated but cannot satisfy these finite budgets.

A full scientific study still needs supported-input/provenance auditing,
reviewed utility/cost conventions and benchmark selection, a properly specified
independent AND* comparison, and refreshed experiments under explicit full-run
authorization. Native C++ evaluation of the new heuristic is optional future
engineering. The rejected manuscript's old tables and which source generated
them remain unresolved. No manuscript, published archive, historical result,
frozen ICAPS metadata or preserved evidence was modified.
