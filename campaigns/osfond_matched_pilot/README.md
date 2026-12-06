# Matched OS/FOND pilot, definition 1

The user explicitly authorized this 112-job follow-up to construction calibration.
It does not expand to all 248 source tasks or add utility seeds/heuristics.
`instances.json` fixes the same 28 primary seed-0 assignments from 14 domains,
referencing byte-identical frozen construction PDDL and its manifest hash.

Each positive classical reference uses budgets 1x and 4x. Zenotravel p1 (zero
reference) and p8 (unresolved reference) use absolute budgets 1 and 16 and remain
separate from reference-normalized analyses. Every task-budget pair runs both
`joint-frontier-v1` and `repeated-constrained-v1` with published Katz hmax, pinned
direct FD grounding, both utility objectives and robust Cmax feasibility.

The full pilot is **112 jobs / 56 matched pairs**, four workers, 6,000,000 KB
virtual memory per job, **600 seconds per whole job**. A 590-second cooperative
allowance includes grounding, heuristic setup, search and callback replay/output;
approximately ten seconds remain for final output and cleanup. Worst-case job
waves total approximately 4 hours 40 minutes, plus controller overhead. No
global 60-second suite deadline applies to the pilot.

Each job independently loads its task/heuristic. No caches cross algorithms,
budgets or jobs. The repeated algorithm shares its own grounding/successor/
heuristic caches across scalar rounds, with a single total job allowance.
Pairs are interleaved; the first algorithm alternates by task and budget index.
Keep source fixed for the entire execution and run no other campaigns alongside.

## Durable output and validation

`replayed-frontier-v1` checkpoints the empty stopping policy after grounding and
each newly returned search policy before continuing. Independent Python/NetworkX
replay checks cost, utility, budget and original-goal counts. Each answer is
serialized/replayed once and reused in later checkpoints. Checkpoints always
mark frontier coverage incomplete; a final result establishes coverage only when
the search certifies completion. Repeated checkpoints contain only completed
optimal scalar rounds; coverage requires the final infeasibility round.

Callbacks are opt-in. Existing search callers and historical campaign definitions
remain unchanged. Both algorithms use the same callback procedure, and callback
work consumes the same whole-job allowance. `search_including_heuristic_seconds`
includes callback time; `search_excluding_checkpoint_seconds` subtracts measured
callback replay/output time. The latter still includes heuristic work. Record
preprocessing, heuristic setup/evaluation, callback time and total job wall time
separately. Final prewrite/output work is not included in callback time. No prior
30-second timing baseline is reused as a comparative performance baseline.

An 8-MB emergency reserve, charged within each job's memory limit, allows a small
status write after MemoryError. Preserve the most recent valid policy checkpoint
on resource failure. Memory limits, cooperative limits, external timeouts and
worker/execution errors are distinct; none establishes unsolvability. Missing
search answers differ from missing feasible policies: the stopping checkpoint is
reported separately. An individual feasible incumbent does not certify coverage.
If a resource failure prevents a final search result, counters describe only the
last replayed checkpoint and are lower bounds on actual work. Mark their scope
explicitly and leave final search-time CSV fields empty; total job wall time and
peak RSS still come from the execution record. Do not compare checkpoint times
as if they were complete search measurements.

Completed pairs must agree in both utility fronts and representative cost vectors.
A completed frontier must dominate every feasible incumbent of the other run.
Repeated round traces, strict thresholds and final certification are checked.
Numerical contradictions and infrastructure errors stop the controller and cancel
pending work; resource limits remain recorded observations, not exceptions.
Source/input/backend hashes are verified after execution.

## Commands

The pinned native dependency must already be built. Freeze refuses overwrite:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_matched_pilot.freeze
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_matched_pilot.run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_matched_pilot.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_matched_pilot.run
```

The smoke is 12 jobs: smallest Acrobatics, Doors and Zenotravel, both selected
budgets and both algorithms. It uses 30 seconds/job, a 25-second cooperative
allowance, the same memory/concurrency envelope, and a 60-second suite deadline.
Every smoke query must complete, replay and match independent tiny-task utility
expectations. Smoke limits do not silently replace the authorized pilot limits.

Runs are ignored fresh `runs/osfond_matched_pilot/` directories with manifest,
progress, controller status, raw job logs/execution records, policy checkpoints,
worker resource status and final paired report. A detached controller may be
used for the multi-hour execution; record its PID and keep its log.

After execution, export to a fresh directory:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_matched \
  runs/osfond_matched_pilot/RUN_ID --output outputs/osfond-matched-pilot/analysis
```

Report complete coverage, resource-limited feasible policies, per-query work/time/
memory, paired correctness and controls separately. A single matched pilot does
not establish repeatable timing superiority. Do not select instances based on
which algorithm wins. See the [study](../../docs/studies/planner/osfond-matched-pilot.md).
