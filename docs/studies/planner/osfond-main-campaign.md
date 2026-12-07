# OS/FOND main campaign preparation

Prepared 7 December 2026; no full experimental campaign launched here.
The [campaign guide](../../../campaigns/osfond_main/README.md) contains portable
installation, configurable launch commands and the ablation combination command.

## Fixed selection and configurations

Evaluation selection v2 supplies 159 tasks in 13 domains and 621 distinct
normalized budget queries. Retain Earth Observation, exclude Zenotravel, and use
numeric instances 1–15 from Icylake and Tireworld Truck. Preserve the complete
248-task construction and all historical selections/runs. No reference costs,
utility assignments, input files or budget rounding rules change.

The main profile executes blind, Katz hmax and depth-two AND/OR with utility-sum
cutoffs: 1,863 independent joint-frontier searches. To reduce cost, utility-sum
alone executes on a supplementary fixed 26-task/102-query subset, selecting the
first and upper-median numbered task within each domain's approved selection.
Combine those results with matching Katz/AND/OR main-run controls for the nested
aggregation/lookahead ablation. This costs 1,965 jobs rather than 2,484. The
supplement subset is chosen before the main campaign, not from its results.
Repeated constrained solving is not included in this requested definition.

Defaults remain four workers, 6,000,000 KB virtual memory/job, 600 whole-job and
590 cooperative seconds. The destination launcher exposes workers, memory,
whole-job and cooperative time. Installation/input validation and dry runs do
not perform reference or planner searches. Commands are generated using the
actual interpreter and checkout on the destination machine; original source
ZIPs and ignored runs are unnecessary. Build the pinned native backend there.

Reports include machine identity, exact limits, source/input/backend/package
hashes, durable replayed incumbents and explicit completion/resource status.
The ablation join rejects unmatched machines, resource conditions, inputs,
planner/execution sources, native dependencies or incomplete job inventories.
Completed numerical outputs must agree; partial policies cannot contradict a
completed front. It exports provenance hashes and the matched per-query data.
Timing is single-run evidence; no repeatable speedup claim is implied.

## Validation and limitations

- Before: journal smoke 14 instances/14 replayed policies, 13.97 seconds;
  `runs/journal_development/2026-12-07T09-29-04Z-smoke-78971e29/`.
- Before: analytical OS/FOND heuristic smoke 48 queries/52 replayed policies,
  4.23 seconds; `runs/osfond_icaps2027/2026-12-07T09-29-34Z-smoke-d22a7b82/`.
- After: journal smoke 14 instances/14 replayed policies, 14.64 seconds;
  `runs/journal_development/2026-12-07T09-36-54Z-smoke-7ae5cee3/`.
- After: analytical OS/FOND heuristic smoke 48 queries/52 replayed policies,
  4.81 seconds; `runs/osfond_icaps2027/2026-12-07T09-37-41Z-smoke-d58b646c/`.
- 44 relevant tests pass: main selection/limits, blind control completeness,
  matched ablation joining and rejection of changed limits, prior heuristic
  pilot/matched behavior, final-validation status handling, and independent
  small-task heuristic tests.
- Final main smoke: 36/36 complete jobs across 12 queries, 3.58 seconds;
  `runs/osfond_main/2026-12-07T09-38-54Z-2e495095/`.
- Final supplement smoke: 12/12 complete jobs, 1.11 seconds;
  `runs/osfond_main/2026-12-07T09-38-58Z-578bf238/`.
- Main/supplement/custom-limit dry-run manifests verify query/configuration
  counts, commands and unchanged scientific settings. Installation validation
  checks selected input hashes and pinned native/translator identity.

The first proposed smoke included Icylake p01 at all four budgets. At B=8,
all three methods reached the 25-second cooperative allowance, so that smoke
correctly failed its completion gate. Preserve its artifacts at
`runs/osfond_main/2026-12-07T09-34-58Z-dba76082/`; this does not establish
unsolvability. This new campaign's smoke was then fixed to the three quick tasks
Acrobatics p1, Doors p1 and Truck p1, at every selected budget (36 main/12
supplement jobs). Icylake and every budget remain in the main campaign. The
existing journal/analytical correctness selections were unchanged.

Preparation logs and dry-run manifests remain ignored under
`outputs/osfond-main/preparation/`. Destination-machine installation and timing
have not been tested; run validation and both smokes after building there.

## Local preflight profile, version 1 (7 December 2026)

The requested small local validation reuses the fixed 26-task ablation sample
(two numbered instances per domain), the existing 1× and 2× budgets, and all four
heuristics: 52 queries / 208 jobs. Defaults are 10 whole-job/8 cooperative seconds,
four workers and 6,000,000 KB virtual memory/job, for an approximately nine-minute
at-limit schedule plus overhead. This replaces the initially proposed all-159
input check with a bounded domain sample. Main and ablation selections, reference
costs, utilities, limits and numerical semantics remain unchanged.

The [preflight guide](../../../campaigns/osfond_main/PREFLIGHT.md) documents the
command, separate result/export locations and limitations. Resource outcomes are
retained; they do not prove unsolvability or full-front coverage. `validation.json`
explicitly lists jobs that stopped before initial policy replay, preventing
incomplete preprocessing from being counted as checked input. This sample cannot
guarantee absence of errors on omitted instances or deeper search paths. It is
not accepted as a main/ablation run by the analysis join.

Validation for this addition:

- Before journal smoke: 14 instances/14 replayed policies, 14.15 seconds;
  `runs/journal_development/2026-12-07T09-56-24Z-smoke-39525c5d/`.
- Before analytical OS/FOND smoke: 48 queries/52 replayed policies, 4.24 seconds;
  `runs/osfond_icaps2027/2026-12-07T09-56-58Z-smoke-db3e7a94/`.
- After journal smoke: 14 instances/14 replayed policies, 14.99 seconds;
  `runs/journal_development/2026-12-07T09-59-50Z-smoke-55c6ec1e/`.
- After analytical OS/FOND smoke: 48 queries/52 replayed policies, 4.20 seconds;
  `runs/osfond_icaps2027/2026-12-07T10-00-03Z-smoke-72f66040/`.
- Preflight smoke: all 24 jobs completed, with initial and search-policy replay
  and matching four-method fronts/representatives;
  `runs/osfond_main/2026-12-07T09-59-14Z-3115df48/`.
- Existing main and supplementary smokes pass unchanged, 36 and 12 jobs;
  `runs/osfond_main/2026-12-07T09-59-17Z-28a931d1/` and
  `runs/osfond_main/2026-12-07T09-59-20Z-0ea9c288/`.
- 47 relevant tests pass, including fixed selection/budgets, custom limits,
  preservation of resource-limited partial results, and export diagnostics for
  unchecked preprocessing. Main/supplement manifests retain 1,863/102 jobs;
  the preflight manifest has 208. Documented Bash syntax and links pass checks.

Artifacts are in `outputs/osfond-main/preflight-preparation/`. The complete
208-job preflight has been prepared, but not launched as part of this change.

## Completed local preflight (7 December 2026)

The user subsequently authorized execution. The documented command
`PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --preflight`
finished in 228.62 seconds with the default four workers, 6,000,000 KB/job and
10/8-second whole/cooperative limits. Source/input/backend/package guards passed.

- 208/208 jobs executed across all 26 sampled tasks and 13 domains.
- 208/208 preprocessing and initial stopping-policy replays completed; no jobs
  remain unchecked before initial replay in `validation.json`.
- 104 searches completed and 104 stopped at the cooperative limit: 26 completed
  fronts per heuristic, on the same 26 of 52 queries.
- All completed fronts and four-dimensional representative vectors agree across
  the four methods; no saved partial incumbent contradicts a completed front.
- 190 search policies passed independent replay, in addition to the 208 initial
  stopping-policy checks. No worker errors, invalid policies, external timeouts
  or memory-limit failures occurred. Maximum measured child RSS was 547,024 KB.

Raw results: `runs/osfond_main/2026-12-07T10-01-39Z-59bad8c8/`.
Exports: `outputs/osfond-main/preflight-analysis/2026-12-07T10-01-39Z-59bad8c8/`.
This establishes successful execution of the bounded sample here, not complete
front coverage on resource-limited searches or absence of errors on omitted
inputs/deeper searches. It does not replace destination-machine validation or
any main/supplementary campaign measurements. No full paper campaign was launched.
