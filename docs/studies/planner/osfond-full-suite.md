# Full OS/FOND benchmark construction

6 December 2026. Parent `4ffee78`, branch `codex/osfond-positive-costs`.
The user explicitly requested building the full suite after reviewing the
reference, utility and budget pilots. This stage builds benchmark inputs and
missing reference costs; it does not launch the final paper planner comparison.

## Frozen protocol and inputs

The [build protocol](../../../campaigns/osfond_full_suite/README.md) keeps all
248 numbered sources from 14 domains, with one known duplicate retained and
marked. The archive has 218 tasks; the BOAND* Icylake source contributes 30.
Originals and prepared all-outcome hard-goal references are frozen separately at
`benchmarks/osfond/reference_full_v1/`, with byte-identical original hashes and
per-task lineage. Every task passes the existing reference PDDL preparation.
The illustrative Icylake motivating example is outside the numbered collection.

One primary seed-0 utility assignment per task uses the tested pilot construction:
original goals 10, exactly floor(5% of eligible non-goal positive dynamic facts)
uniform integer utility 1–5, excluding static/compiler facts. Dynamic eligibility
uses all-outcome relaxed-reachability grounding. No minimum reward count is forced.
Grounded transitions/outcomes and original unit costs are independently compared,
and every initial stopping policy is replayed before accepting a template.

The final target is `benchmarks/osfond/full_suite_v1/`. Positive proven optimal
classical references give the agreed 25/50/100/200% grid, floored and deduplicated
without clamping zero to one. Zero/unresolved/proven-unsolvable references are
explicit separate absolute 0/1/2/4 controls. Incumbent reference plans without
optimality certificates never replace an optimal anchor. Budget is query metadata,
with shared utility PDDL across the grid.

The builder reuses 27 certified/replayed pilot references after prepared-input,
artifact/report, relevant source and pinned backend checks; the remaining 221
get fresh classical A* searches. All 248 construction jobs run before these
reference jobs. Four workers, 6,000,000 KB virtual memory/job, 600 seconds/job;
new reference search has a 590-second cooperative whole-job deadline. Source,
inputs, native/translator and packages stay fixed and are checked at completion.
Construction failures stop the build rather than remove tasks. A completed build
can retain unresolved reference controls and must report their number honestly.

All final files are staged with hashes and renamed into a fresh target after
construction/reference reporting. The inventory and budget/utility rules are
validated after freeze. Raw progress/proofs/audits remain in ignored runs;
frozen source and final collection files are intended for version control.

## Validation and execution record

Before journal smoke passes 14 cases/14 policy replays in 31.48 seconds at
`runs/journal_development/2026-12-06T19-33-01Z-smoke-85ee4a5e/`.
Before OS/FOND baseline smoke passes 32 queries/40 replays in 4.29 seconds at
`runs/osfond_icaps2027/2026-12-06T19-33-46Z-smoke-62e9893b/`.
These are correctness checks, not performance baselines.

The first new smoke completed all construction/reference jobs but failed while
creating metadata directories in final staging; no suite was published. Failure
provenance is retained at
`runs/osfond_full_suite/2026-12-06T19-37-21Z-smoke-9ac995e6/` and
`outputs/osfond-full-suite/smoke.log`. Creating the metadata directory fixes the
infrastructure error. The next smoke builds and validates three tasks with
exact reference costs 2/5/0 at
`runs/osfond_full_suite/2026-12-06T19-38-24Z-smoke-40f41bb6/`.
Thirteen targeted tests pass (0.641 seconds): full inventory preservation,
27 certified reuses/221 missing costs, fixed resources, rounded/control budgets,
incumbent-versus-optimal classification and original construction oracles.
Further regression checks, launch and final results are recorded below.

Full regression suite: 330 tests pass, no skips, 64.598 seconds. After journal
smoke passes the same 14 cases/14 replays in 15.41 seconds at
`runs/journal_development/2026-12-06T19-41-02Z-smoke-dd79719b/`; after OS/FOND
baseline smoke passes 32 queries/40 replays in 2.98 seconds at
`runs/osfond_icaps2027/2026-12-06T19-41-15Z-smoke-2173fc8b/`.
The final freeze additionally preserves raw replayed reference plans alongside
the suite (including diagnostics for unproved incumbents), rather than relying
only on ignored artifact paths. After that metadata enhancement, all 13 targeted
tests pass (0.663 seconds) and the final six-job build smoke passes in 0.81 seconds:
`runs/osfond_full_suite/2026-12-06T19-41-58Z-smoke-43b1de7e/`.
It freezes three independently audited utility tasks, preserves their reference
plans/certificates, and validates eight normalized plus four control queries.
Final dry run confirms 248 construction jobs, 221 new reference jobs, 27 certified
reuses, fixed memory/time/concurrency and unchanged source hashes. Frozen source
inventory has 787 files; source byte hashes match the earlier complete audit.
No planner algorithm or heuristic recurrence was changed.

## Persistent full-build launch and completed construction audits

Launched from `618767c8b965cb0e2978b818cac78d79a6f522bd` at 19:44:02 UTC,
6 December 2026. Detached controller PID 1804145; run:
`runs/osfond_full_suite/2026-12-06T19-44-02Z-3e7326c1/`.
Launch record and log: `outputs/osfond-full-suite/launch.json`, `build.log`.
Source/inputs remain fixed until execution ends. The process survives VPN/SSH/chat
disconnection; it automatically freezes the final collection after reference
searches and integrity checks, without launching any OS comparison campaign.

All 248 utility assignments/templates have been constructed successfully. Every
task passes independent grounded action/outcome/unit-cost comparison and initial
stopping-policy replay. The full generation exactly reproduces all 28 primary
pilot utility assignments and pool metadata. The known source duplicate remains
marked. Twenty-seven of 248 assignments have no incidental rewards under the
fixed floor rule; this is reported, not repaired by adding rewards. Per-domain
counts: `outputs/osfond-full-suite/construction-summary.json`.

Missing reference searches are still running at this launch record. Final
normalized/control counts and the finalized collection are not yet claimed.
The target will be `benchmarks/osfond/full_suite_v1/`, with shared domains,
problem templates, per-task construction records, copied reference records,
selection manifest and file inventory. The controller's final report and
`python -m campaigns.osfond_full_suite.run --validate` distinguish a completed
freeze from this running build. Raw constructed payloads are already durable in
each task's `construction/payload/` directory within the run.
