# Matched joint/repeated OS/FOND pilot

6 December 2026. Parent `cb06b1b`, branch `codex/osfond-positive-costs`.
The user authorized the proposed matched pilot: the same 28 tasks, primary
utilities only, budgets 1x/4x (absolute 1/16 controls), two algorithms, 600 seconds,
6,000,000 KB and four workers. It has 112 jobs / 56 pairs. It is not the full
248-task evaluation or a utility/heuristic factorial experiment.

## Protocol and instrumentation

The [campaign protocol](../../../campaigns/osfond_matched_pilot/README.md)
specifies fixed selection, limits, interleaved job order and reporting. Inputs
reference the committed construction collection without modification. Classical
normalization controls remain explicit. Katz hmax and direct FD grounding are
shared choices; each job independently constructs its own caches.

New optional checkpoint callbacks in joint and repeated search preserve each
newly returned policy under long-run memory/time limits. Existing callers retain
the same default behavior. Independent replay and serialization happen once per
policy; callback time is charged to both algorithms' total allowance and reported
separately. Checkpoints never assert complete frontier coverage. The repeated
method checkpoints completed scalar optima and requires a final infeasibility
proof for full coverage. Worker MemoryError preserves the last valid checkpoint.
An 8-MB emergency reserve is included in each job's memory allowance.

The independent analysis compares completed utility fronts and representative
cost vectors, checks repeated threshold/certification traces and rejects any
feasible incumbent contradicting a completed front. Limits are not unsolvability.
Preprocessing, search, callback replay/output, heuristic timing, work counts,
memory and first replayed search policy time are recorded. Single-run timing
differences will remain descriptive rather than claimed repeatable speedups.

## Validation and execution record

Before journal smoke: 14/14 complete, 12/12 solvable solved, 14 replayed policies,
12.45 seconds, `runs/journal_development/2026-12-06T15-38-57Z-smoke-f5820c00/`.
Before OS/FOND definition-3 smoke: 32 queries/40 replays, 4.21 seconds,
`runs/osfond_icaps2027/2026-12-06T15-39-37Z-smoke-a0a69ce8/`.
Raw validation logs belong under `outputs/osfond-matched-pilot/`.

Targeted tests check unchanged solution vectors/work counts with callbacks,
immutable incomplete checkpoint prefixes, independent replay, durable policies
after simulated MemoryError in both algorithms, exact 112-job pairing/limits,
explicit controls, complete-front contradictions and repeated certification.
Full suite: 321 tests pass without skips (61.505 s); six targeted tests also
pass after final checkpoint-scope reporting changes (0.259 s). After journal
smoke passes the same 14 cases/14 policy replays (14.31 s), at
`runs/journal_development/2026-12-06T15-46-57Z-smoke-181d8e2c/`. After OS/FOND smoke
passes 32 queries/40 replays (4.56 s), at
`runs/osfond_icaps2027/2026-12-06T15-48-10Z-smoke-05912131/`. These are correctness
diagnostics, not repeated performance comparisons.

New matched smoke passes 12/12 complete queries and 12 replayed policies, six
exact matching pairs including representative costs, at
`runs/osfond_matched_pilot/2026-12-06T15-48-54Z-a9fff425/`. Repeated certification
traces and independent tiny-task utility expectations pass. Its analysis export
has 12 CSV rows and six paired records under
`outputs/osfond-matched-pilot/smoke-analysis/`. Final dry-run manifest confirms
112 jobs, 28 tasks and the authorized pilot limits, not the shorter smoke limits.

If memory exhaustion prevents a final search result, only the last checkpoint's
work counters are available. They are labeled partial lower bounds; final search
time fields are blank. Execution wall time and peak RSS remain available.

The authorized long run launched from `bb73fa14e3af6958ab3c0f5afbcad3e64f705162`:
`runs/osfond_matched_pilot/2026-12-06T15-50-18Z-fe524dd1/`. Detached controller PID
1651304, launch record `outputs/osfond-matched-pilot/launch.json`, controller log
`outputs/osfond-matched-pilot/pilot.log`. Keep planner/execution/analysis source
fixed until execution ends. Progress and worker memory/certification records are
durable in that run. Results will be recorded here after completion.

Automatic postprocessing is also detached (PID 1654124). Its recorded script and
SHA256 are in `outputs/osfond-matched-pilot/postprocess-launch.json`; its log is
`postprocess.log` in the same folder. On successful campaign completion it
verifies source hashes and exports paired analysis, per-query CSV and domain
summaries into `outputs/osfond-matched-pilot/analysis/`, without launching more
planner jobs. `postprocess-status.json` records completion or an interrupted run.
The campaign and analysis continue independently of this chat turn. No completed
long-run outcome is claimed by this launch record.
