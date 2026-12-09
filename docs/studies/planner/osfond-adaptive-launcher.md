# Adaptive AND/OR in the portable experiment launchers

2026-12-09. Requested integration following the
[depth decision study](osfond-depth-decision.md). Parent revision: `2502d42`.
This adds the selected studied rule to production; it does not claim another
performance improvement or start a full campaign.

## Versioned behavior

`osfond_main` and `osfond_repeated_main` definition 2 select adaptive AND/OR
by default: `call-quota256-max6`, maximum depth 6, work quota 256. The same
rule applies in smoke and preflight. There is no additional heuristic factorial.
The frozen definition-1 input manifest remains byte-for-byte unchanged:
159 tasks, 621 budget queries, 1,863 main jobs, 102 supplementary jobs and
621 repeated-baseline jobs. Budget semantics, references, utility assignment,
representative guarantees, resource limits and interleaving remain unchanged.
The main and paired preflight definitions are versioned with the new guidance.

The shared production implementation is `planner/osfond/adaptive.py`.
The historical diagnostic module re-exports it, preserving the studied rules
and avoiding runtime patches in the production launcher. For each uncached
state/budget estimate, compute depth zero and try deeper completed backups.
If the quota interrupts a depth, return the previous fully completed root
estimate. Global deadline expiry still interrupts search. Cache completed
subproblems, never an interrupted backup. The work quota excludes the initial
cutoff and counts lookahead cache misses; it is not a wall-time or total-memory
bound. Repeated scalar rounds share this heuristic object and its bounded caches.

The standalone API adds `heuristic='andor-adaptive'`. Its result records depth
6 as the cap and separately records the full adaptive configuration and
selected-depth counts. Standalone `andor` retains its fixed depth-2 default.
The portable main/repeated launchers default to adaptive; append
`--andor-lookahead fixed --lookahead-depth 2` (or 6) for fixed controls.
Adaptive accepts only the selected cap 6, with quota 256.

Manifests, raw results and CSV exports record configuration and cache evidence.
Collection checks completed results/checkpoints against their requested rule.
Analyses read historical definition-1 runs, but reject mixing definitions or
adaptive/fixed settings in a matched comparison. Existing source/input/resource
identity checks remain. New fixed-depth runs still need fresh matching controls
under the new core revision; they cannot be joined to old main measurements.
Apply the same flags to main, supplement and baseline launches.

## Validation

Raw artifacts and manifest comparisons live in ignored
`outputs/osfond-adaptive-launcher/` and the run paths listed below.
The before/after journal correctness gates pass with policy replay. Independent
original-policy oracle tests cover adaptive joint/repeated fronts and query
modes; tests also check shared caches, completed-depth fallback, invalid options,
worker metadata and matched-analysis rejection rules.

Dry-run comparison against the parent confirms unchanged inputs, query order,
non-AND/OR command arguments, resource limits and job counts for paper, smoke
and preflight profiles of both launchers. Frozen benchmark hashes are unchanged.
See the [main launch guide](../../../campaigns/osfond_main/RUNNING.md) and
[baseline guide](../../../campaigns/osfond_repeated_main/README.md) for commands,
results locations and collection instructions.

Validation measurements below describe integration and error checks. Short-limit
partial preflight results are not failures, unsolvability proofs, new performance
evidence or guarantees that every full-campaign search path is error free.

| Check | Raw run / artifact | Outcome |
|---|---|---|
| Journal before | `runs/journal_development/2026-12-09T18-46-04Z-smoke-10104e46/` | 14/14 complete; replay passes |
| Journal after | `runs/journal_development/2026-12-09T18-53-18Z-smoke-c0d2f2e8/` | 14/14 complete; replay passes |
| Adaptive main smoke | `runs/osfond_main/2026-12-09T18-53-57Z-b6ef298b/` | 36/36 complete; matched costs and replay pass |
| Supplement smoke | `runs/osfond_main/2026-12-09T18-54-14Z-597fd1eb/` | 12/12 complete; replay passes |
| Adaptive repeated smoke | `runs/osfond_repeated_main/2026-12-09T18-54-16Z-19a43bb1/` | 12/12 complete; certified rounds and replay pass |
| Adaptive paired preflight | `runs/osfond_repeated_main/2026-12-09T18-54-17Z-1ef5de09/` | 104 jobs: 56 complete, 48 cooperative limits; 104 initial replays and 92 search policies |
| Fixed-2 main smoke | `runs/osfond_main/2026-12-09T18-56-05Z-6403ecf3/` | 36/36 complete; matched costs and replay pass |
| Fixed-2 paired smoke | `runs/osfond_repeated_main/2026-12-09T18-56-09Z-df9186a6/` | 12/12 complete; matched costs and replay pass |
| OS/FOND tests | `outputs/osfond-adaptive-launcher/osfond-adaptive-launcher-all-tests.log` | 150 passed |

The full preflight has 28 pairs with both searches complete and 24 with neither
complete; all completed fronts/representatives agree, with no error statuses or
missing initial replay. Source hashes were verified unchanged across every run.
Launcher `--validate` passes for both full definitions. Fixed-2 and fixed-6
manifest tests preserve inventories; the fixed-2 path was also executed above.
No full paper campaign was launched. Runs were sequential, with at most four
workers and 6,000,000 KB per job. Measurements are validation observations,
not repeated timing evidence. The changes are retained as requested functionality.
