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
