# Local validation profile, version 2

This is a short execution check before the main campaign, not an additional
scientific comparison or a guarantee of error-free long searches. It samples
26 of the 159 selected tasks: the same first and upper-median numbered instance
from each of the 13 domains used by the ablation supplement. It does not choose
tasks based on planner success, and does not change any frozen selection.

Each task runs at its existing 1× and 2× reference-cost budgets under blind,
Katz hmax, utility-sum and adaptive AND/OR (cap 6, quota 256): **52 queries / 208 jobs**. These
budgets test more search than the tightest levels while retaining a bounded
validation cost. It does not exercise every input, every budget, or the deeper
search that a 600-second job could reach.

Defaults are four workers, 6,000,000 KB virtual memory/job, 10 seconds whole-job
and 8 seconds cooperative. The scheduling ceiling is approximately 8m40s plus
startup/termination/output overhead if every job uses its full allowance.
Run it alone; the main and ablation campaigns must not run concurrently with it.

## Commands

From the repository root, after installation and the usual smokes:

```bash
# Only inspect the definition and limits; no searches.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --preflight --dry-run

# Only check selected input hashes and the native installation.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --preflight --validate

# Execute the complete 208-job local validation.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --preflight

# Optional longer checks or different destination-machine resources.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --preflight \
  --workers 2 --memory-kb 6000000 --time-limit 30 --cooperative-seconds 25
```

`--preflight --smoke` tests the new profile's execution/export path on the three
usual quick tasks at both budgets (24 jobs), with the same 10/8-second per-job
limits and a 60-second suite deadline. That short smoke requires all fronts to
complete. The full preflight does **not** require all fronts to complete.
`--preflight` and `--ablation` cannot be combined. If changing `--time-limit`,
use an explicit cooperative allowance when a particular margin is desired.

## What to inspect

The launcher prints a raw directory under `runs/osfond_main/<run-id>/`.
The manifest records `profile: preflight` and `preflight_version: 1`.
Successful execution produces `status.json` with `state: finished` and a
`report.json` covering all 208 jobs. Resource limits remain explicit observations;
they do not imply unsolvability or complete Pareto coverage.

Exports are in `outputs/osfond-main/preflight-analysis/<run-id>/`:

- `summary.json`: completions and execution statuses by method.
- `queries.csv`: individual jobs, timings, memory, work counts and saved policies.
- `comparisons.json`: matched queries; completed fronts and representative costs
  must agree, and partial feasible points cannot contradict a complete front.
- `validation.json`: initial stopping-policy replay counts and any jobs that
  ended before that replay, so incomplete preprocessing is visible.

Review the raw stderr/stdout/worker logs for unexpected failures. Every exported
search policy must have passed independent replay. Worker crashes, invalid
policies, provenance changes and numerical contradictions fail execution.
Cooperative/time/memory limits are expected with these short allowances.

In `validation.json`, `all_inputs_replayed: true` means every job completed
preprocessing and the initial stop replay; it does not mean every search
completed. If false, inspect `jobs_without_initial_replay`: those jobs have not
fully exercised their input preprocessing and need investigation or a longer
validation allowance. A short run with resource outcomes is useful evidence,
but cannot certify unseen inputs or deeper search paths.

The preflight is not included in the main/ablation analysis join, and no existing
pilot or preflight result replaces a matched main or supplementary observation.
Reuse the [collection instructions](RUNNING.md#4-package-and-return-the-data)
to preserve its raw run as well if reporting a validation failure. The archive's
explicit raw-run path list must include the preflight directory; its exports
are already inside `outputs/osfond-main`.
