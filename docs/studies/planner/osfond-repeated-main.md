# Repeated constrained baseline campaign preparation

9 December 2026. The user requested a portable experimental baseline and a local
preflight. The [campaign guide](../../../campaigns/osfond_repeated_main/README.md)
contains installation, configurable launch commands, comparison and collection.
The [algorithm record](osfond-repeated-baseline.md) documents exact constrained
scalar enumeration, strict thresholds and its correctness checks.

## Frozen comparison

Definition 1 runs **621 repeated constrained searches** on the same 159 tasks,
13 domains, seed-zero utility assignments and rounded budget queries as the main
campaign. Use AND/OR depth two, matching the existing main AND/OR configuration.
Reuse those 621 main observations for the comparison rather than rerunning joint
controls or a blind/hmax baseline factorial. The baseline is a shared-engine
alternative exact enumeration strategy, not an independent external AND* solver.

Defaults match main: four workers, 6,000,000 KB virtual memory/job, 600 whole-job
and 590 cooperative seconds, direct FD grounding. One allowance covers the entire
scalar sequence, including shared preprocessing, heuristic work, replay and
checkpoints; it is not renewed each round. Completed scalar rounds retain their
certified points if a later round stops. Round traces and final infeasibility
proof status remain available in raw JSON.

No planner implementation, heuristic recurrence/default, main runtime definition,
reference/utility construction or frozen input is changed. Experimental adaptive
rules run only in separate diagnostic workers. Main depth remains two.

The comparison join requires equal resource limits, machine and dependencies,
core planner/execution/replay sources, input hashes, effective heuristic/depth and
complete job inventories. Different wrapper/doc revisions can be compatible when
core conditions match. It checks completed fronts and four-dimensional cost
representatives, and verifies that completed fronts dominate saved partial points.

## Portable delivery

- `campaigns/osfond_repeated_main/launch.sh`: checkout-relative `.venv`, hash seed
  zero, unbuffered output, configurable workers/memory/whole/cooperative limits.
- `collect.sh`: checks a finished run, archives complete raw data and baseline
  exports/logs with optional main raw controls, and adds revision/submodule records,
  SHA-256 checksum and inventory. Original data are retained.
- Scripts are explicitly recorded executable in Git (100755), despite this host's
  filemode configuration, so direct invocation works after cloning.
- Dry run/installation validation and a 12-job repeated smoke are documented.
  The full paired preflight uses 26 fixed tasks, 1×/2× budgets, both algorithms:
  104 jobs with ten whole/eight cooperative seconds.
- Archive tests use an isolated fixture checkout and verify contents, metadata,
  checksum and absence of self-inclusion; unsafe delivery placement is rejected.
  The collection script also successfully packaged the actual preflight below.

Generated results stay Git-ignored. The new source is committed locally; no push
or full 621-job baseline campaign is performed by this preparation task.

## Completed local preflight

The actual documented command was
`campaigns/osfond_repeated_main/launch.sh --preflight`.
It finished in **115.04 seconds**:

| Check | Outcome |
| --- | --- |
| Executed jobs | 104/104 across 26 tasks and 52 queries |
| Preprocessing/initial stop replay | 104/104; none unchecked |
| Joint completed fronts | 26/52 |
| Repeated completed fronts | 26/52 |
| Both complete / neither complete | 26 / 26 |
| Saved search policies independently replayed | 98 |
| Worker/crash/invalid-policy/numerical errors | 0 |
| External timeouts / memory-limit failures | 0 / 0 |
| Cooperative-limit results | 52, retained as incomplete |
| Maximum measured child RSS | 375,540 KB |

Every completed pair has the same utility front and representative cost set.
Certified repeated-round traces pass the existing validator; no partial incumbent
contradicts a completed front. Source/input/native/translator/package guards pass.
This is validation, not a representative performance comparison or proof of
absence of errors on omitted/deeper executions. It does not replace full runs.

Raw run: `runs/osfond_repeated_main/2026-12-09T13-52-59Z-4754a7ce/`.
Exports: `outputs/osfond-repeated-main/preflight-analysis/2026-12-09T13-52-59Z-4754a7ce/`.
An actual result archive/checksum is retained in
`outputs/osfond-repeated-delivery-preflight-2026-12-09/`; checksum verification passes.

Both portable-launch smokes pass, with 12 completed jobs each (repeated-only
and paired preflight smoke). Final paired smoke:
`runs/osfond_repeated_main/2026-12-09T13-51-43Z-1c84d167/`.
Final combined focused suite: 65 tests pass, including exact repeated-search
oracles, manifest/limit contracts, comparison rejection cases, adaptive-depth
safety and collection fixtures. Journal smoke: 14 instances/14 replayed policies,
11.92 seconds at `runs/journal_development/2026-12-09T13-58-37Z-smoke-cead9ae3/`.
Analytical OS/FOND smoke: 48 queries/52 replayed policies, 6.68 seconds at
`runs/osfond_icaps2027/2026-12-09T13-58-48Z-smoke-ba734b9c/`.
Final checks/logs: `outputs/osfond-followup-validation/` and
`outputs/osfond-repeated-main/preparation/`.
