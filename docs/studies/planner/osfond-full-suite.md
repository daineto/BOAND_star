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

## Interrupted reference stage and LM-cut recovery (definition 2)

The first controller stopped after Blocksworld p14's reference process received
SIGKILL, exit -9 after 121.10 seconds, with recorded peak child RSS 4,141,604 KB.
No planner remained running when the user checked. The signal does not establish
an out-of-memory cause; concurrent server Java processes occupied about 10 GB
when inspected, so memory pressure is plausible. All 248 construction audits and
11 newly certified references survived, giving 38 certified costs with the pilot
reuses. The old interrupted run is preserved without rewriting its status.

The user asked why reference generation was using hmax instead of LM-cut.
Definition 2 selects the existing pinned native LM-cut for unfinished classical
references, with identical all-outcome problems, unit costs, A*, hard goals and
plan replay. A* explicitly reopens improved g-values; an inconsistent admissible
heuristic is supported. Existing certified hmax optima remain mathematically
valid. The known legacy reference worker hash is retained as explicit proof
provenance; search/compiler/replay implementation and backend checks remain.
No OS/FOND bound or heuristic comparison default is changed.

Definition 2 additionally imports verified artifacts from stopped runs and
records an externally killed reference as unresolved, never unsolvable. It
retains errors for actual worker/numerical failures. The recovery uses two
workers to leave room for other server processes; job memory and time limits
remain unchanged. Source collection and utility/budget construction are still
version 1. Recovery reuses all 248 constructions and 38 certified costs and
schedules only 210 remaining references. Cached and recovered files are checked
again at completion. Frozen reference records preserve per-certificate heuristic
provenance, so hmax reuses and new LM-cut proofs remain distinguishable.

A first recovery smoke exposed duplicate identity fields when serializing reused
reference entries; no collection was published. That staging-only issue was fixed
by preserving identity once. The failed smoke and raw traceback remain under
`outputs/osfond-full-suite/recovery/smoke-recovered.log` and its run directory.
Further validation and the restarted execution are recorded below.

Recovery validation: all 334 tests pass without skips (58.552 seconds) in
`outputs/osfond-full-suite/recovery/tests-host.log`; 37 affected compiler/native/
reference/construction tests also pass (0.962 seconds). A slower optional sandbox
regression rerun was interrupted during filesystem provenance checks, before the
successful host rerun; it is not counted as a passed suite. Native LM-cut matches
independent shortest-path costs on 25 tiny generated tasks and plans replay.
A separate inconsistent-admissible heuristic test verifies an actual state
reopening and optimal cost. External SIGKILL classification is tested without
claiming memory exhaustion or unsolvability.

Fresh two-worker LM-cut smoke: six jobs, exact costs 2/5/0, 1.58 seconds, at
`runs/osfond_full_suite/2026-12-06T19-56-40Z-smoke-eb0e3782/`.
Recovered smoke: zero new jobs, three reused constructions and three certified
costs, with a new validated freeze in 0.66 seconds, at
`runs/osfond_full_suite/2026-12-06T19-59-34Z-smoke-a7f62b11/`.
After journal smoke passes 14 cases/14 replays in 13.99 seconds at
`runs/journal_development/2026-12-06T20-02-48Z-smoke-ca9fb023/`;
after OS/FOND baseline smoke passes 32 queries/40 replays in 4.86 seconds at
`runs/osfond_icaps2027/2026-12-06T20-03-00Z-smoke-06055955/`.
Final dry run verifies exactly 210 LM-cut reference jobs, two workers, 248 verified
recovered constructions, 38 certified costs and unchanged source hashes. No
constructed tasks or original source files were regenerated or altered.

Definition-2 recovery launched from `38b7c8c9f4ffbb21e853b3c45dbe01180dd871ba`
at 20:05:10 UTC, 6 December 2026. Detached PID 1825060; run:
`runs/osfond_full_suite/2026-12-06T20-05-10Z-4a70cb8a/`.
Launch/log: `outputs/osfond-full-suite/recovery/launch.json`, `build.log`.
Host process inspection confirms two active Python `planner.reference_worker`
processes. The first new job (Blocksworld p12) certified an optimum; remaining
jobs continue with native LM-cut. All 248 constructions and 38 prior certified
costs remain reused. Keep source/inputs fixed. Final freeze remains automatic;
this launch record does not claim the full suite's reference stage has finished.

## Completed full suite (reviewed 7 December 2026)

Definition-2 recovery finished successfully in 3,058.39 seconds (50.97 minutes).
All 210 new LM-cut reference workers exited zero: 200 certified optima and ten
resource-limited unresolved searches. No new external kills, worker errors or
numerical validation failures occurred. With the 38 retained certified costs,
the collection has 238 proven optimal references, including one zero-cost task.
Execution source/input/backend/package integrity checks passed before freeze.

The full collection is now frozen at `benchmarks/osfond/full_suite_v1/`:

| Category | Tasks | Distinct budget queries |
| --- | ---: | ---: |
| Positive proven optimal classical reference | 237 | 930 normalized |
| Zero-reference control | 1 | 4 absolute |
| Unresolved-reference controls | 10 | 40 absolute |
| Total | 248 | 974 |

All ten unresolved tasks are Zenotravel p6–p15. No reference incumbent was found
within those attempts; this does not establish unsolvability. They remain in the
collection with explicit absolute controls, never an invented normalized cost.
The zero-reference control is Zenotravel p1. Twenty-seven assignments have no
incidental rewards under the frozen floor rule, and the one source duplicate
remains marked. No tasks were filtered by reference availability or solver wins.

Every task retains utility/eligibility metadata, independent transition/unit-cost
audit, initial stopping-policy replay, original-source hashes and reference
provenance. Replayed reference plans/certificates or unresolved diagnostic records
are copied into each domain's `references/` directory. The inventory includes
all final collection files; shared domain files preserve identical content.
Budget query metadata preserves merged labels when integer rounding produces
duplicates. No `:bound` is inserted into the shared utility problem templates.

The dedicated `--validate` command passes again after completion, verifying file
hashes, reference records/plan lengths, utility sampling and budget rules. Original
source files and all historical collections remain intact. This is completion of
benchmark construction, not completion or launch of the final planner comparison.
Final comparison configurations and reporting rules still need to be fixed before
running that campaign. The 237 normalized tasks and 11 controls must be reported
separately in such an evaluation.

## Approved evaluation subset (7 December 2026)

After reviewing domain provenance and reference availability, the user excluded
Zenotravel as a whole and retained Earth Observation. Evaluation selection v1
contains **233 tasks / 13 domains / 914 distinct normalized budget queries**;
all selected tasks have positive certified optimal classical references. There
are no absolute controls in this subset. This supersedes the proposed full
248-task evaluation above, without altering the frozen construction inventory.

The exclusion removes 15 Zenotravel tasks (four positive references, one zero,
ten unresolved), comprising 16 normalized and 44 absolute queries. Earth
Observation's 15 tasks remain despite low OS pilot completion: all have positive
certified references and meet the common construction protocol. Selection is at
domain level, not based on individual OS results or heuristic wins.

The versioned [selection definition](../../../campaigns/osfond_full_suite/evaluation-selection-v1.json)
pins the original manifest hash and every selected/excluded identity. The
[campaign instructions](../../../campaigns/osfond_full_suite/README.md)
provide inspection and validation commands. No planners are rerun for this
selection change, and final comparison configurations remain undecided.

## Reduced evaluation subset v2 (7 December 2026)

The user subsequently limited Icylake and Tireworld Truck to their first 15
numbered instances each: Icylake `p01`–`p15`, Truck `p1`–`p15`. This removes
15 Icylake and 59 Truck tasks from v1, leaving **159 tasks in 13 domains and
621 distinct normalized budget queries**, with no absolute controls. All other
domains remain unchanged; Earth Observation stays included and Zenotravel stays
excluded. Numbering is numeric, not filename lexicographic order, and does not
depend on planner outcomes.

[Selection v2](../../../campaigns/osfond_full_suite/evaluation-selection-v2.json)
is now the resolver default. Selection v1 and the complete 248-task construction
remain preserved. No planner execution is needed for this manifest-only change.
