# Repeated constrained baseline, definition 2

This campaign runs the implemented exact repeated constrained search on the same
**159 tasks / 621 budget queries** as the main study, with **original fixed-depth-2 AND/OR guidance**.
It adds **621 runs**, not a new heuristic factorial. Compare them with the 621
completed joint-AND/OR main runs. Blind/hmax main results remain part of the main
heuristic comparison, not duplicated as baseline controls.

The baseline is a shared-engine alternative search strategy, not an independent
external AND* planner. It repeatedly minimizes worst loss, tie-breaking by best
loss and execution costs, then imposes strict improvement in best loss. It shares
grounding, successor and heuristic caches across rounds but restarts policy
search. A final scalar infeasibility proof establishes frontier completion.
The [algorithm and correctness record](../../docs/studies/planner/osfond-repeated-baseline.md)
details exact thresholds, rational arithmetic, representative guarantees and
certified outputs retained when later rounds hit limits.

Main and baseline compute the same robust-budget Umin/Umax frontier and
four-dimensionally nondominated representatives. Utility assignment, reference costs, budget rounding and main selection remain
unchanged. The baseline runs only repeated search; it does not rerun main
controls. Adaptive joint search is a separate 621-job supplement selected with
`campaigns.osfond_main.run --adaptive`; see the [supplement guide](../osfond_main/SUPPLEMENTS.md).
Baseline adaptive guidance remains an explicit optional control through
`--andor-lookahead adaptive`; it is not the default baseline comparison.

## Install on the colleague's machine

Clone the complete `codex/osfond-positive-costs` checkout and submodules, not
just this directory. Follow the [repository installation](../../README.md#installation)
and [pinned native build](../../README.md#run-an-experimental-campaign) guides.
Launch/collection scripts require Bash, GNU timeout/coreutils (including realpath
and sha256sum), tar and Git on Linux.
Build the backend and `.venv` on that machine. Original ZIPs and historical raw
runs are unnecessary. Before running, keep the same core planner, dependencies
and input hashes used for the main campaign where possible. Update source only after an active
main run finishes. The comparison checks core source identity even when campaign
wrappers/docs have different Git revisions.

The launcher resolves its checkout and uses its local `.venv`; no server address
or fixed checkout path is embedded. From any working directory:

```bash
/path/to/BOAND_star/campaigns/osfond_repeated_main/launch.sh --validate
/path/to/BOAND_star/campaigns/osfond_repeated_main/launch.sh --dry-run
/path/to/BOAND_star/campaigns/osfond_repeated_main/launch.sh --smoke
```

Validation checks hashes and native installation without searches. Dry run prints
all 621 commands and resource settings. Smoke executes 12 cheap repeated jobs
(all budgets on Acrobatics p1, Doors p1 and Truck p1), requires completion/replay,
and uses 30 whole/25 cooperative seconds per job with a 60-second suite deadline.

## Run the paired preflight first

```bash
campaigns/osfond_repeated_main/launch.sh --preflight --validate
campaigns/osfond_repeated_main/launch.sh --preflight --smoke
campaigns/osfond_repeated_main/launch.sh --preflight
```

The preflight uses the fixed 26-task sample (first and upper-median numbered task
in each domain) at 1×/2× budgets: 52 queries, **104 fresh jobs**, alternating joint
and repeated search with identical fixed-depth-2 AND/OR guidance. Defaults: four
workers, 6,000,000 KB virtual memory/job, ten seconds whole/eight cooperative.
Its approximate all-jobs-at-limit schedule is 4m20s plus overhead. It is not a
main-run measurement and cannot certify deeper or omitted execution paths.

Resource-limited searches remain explicit partial results. The validator checks
certified repeated scalar-round traces and independently replayed checkpoints.
Completed paired fronts and representative vectors must agree; partial feasible
points must not contradict a complete front. Inspect `validation.json` for any
jobs missing preprocessing/initial replay. The full preflight allows resource
limits; its 12-job smoke requires completion on the quick sample.

## Launch the full baseline with configurable limits

Use the **same limits and worker count as the main campaign**. Defaults are
four workers, 6,000,000 KB virtual memory **per job**, 600 seconds whole and 590
cooperative. The whole sequence of scalar solves shares this single allowance;
it is not 600 seconds for each round. Preprocessing, heuristic work, replay and
checkpoint output are charged. Run the baseline alone, after main execution.

For persistent execution, start tmux, enter the checkout and run:

```bash
tmux new -s osfond-repeated
```

Inside tmux, from the checkout root:

```bash
set -euo pipefail
OSFOND_BASELINE_LIMITS=(--workers 4 --memory-kb 6000000 --time-limit 600 --cooperative-seconds 590)
OSFOND_BASELINE_LOGS="outputs/osfond-repeated-main/launch-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OSFOND_BASELINE_LOGS"
git rev-parse HEAD > "$OSFOND_BASELINE_LOGS/revision.txt"
git submodule status > "$OSFOND_BASELINE_LOGS/submodules.txt"
campaigns/osfond_repeated_main/launch.sh "${OSFOND_BASELINE_LIMITS[@]}" --dry-run \
  > "$OSFOND_BASELINE_LOGS/manifest.json"
campaigns/osfond_repeated_main/launch.sh "${OSFOND_BASELINE_LIMITS[@]}" \
  2>&1 | tee "$OSFOND_BASELINE_LOGS/run.log"
```

Detach with Ctrl-b then d; reattach using `tmux attach -t osfond-repeated`.
The Python equivalent is `PYTHONHASHSEED=0 .venv/bin/python -m
campaigns.osfond_repeated_main.run` with the same options. There is no resume
option; interrupted attempts remain preserved and a new invocation starts fresh.
The all-jobs-at-limit ceiling for 621 jobs at these settings is approximately
26 hours plus startup/termination/output overhead, not a runtime prediction.

## Results and comparison

Each invocation prints its raw directory under `runs/osfond_repeated_main/`.
It contains `manifest.json`, `status.json`, `progress.json`, final `report.json`
and per-query algorithm folders with policies, certified scalar rounds, logs,
execution status, timings and memory. `state: finished` means all jobs executed,
not that every frontier completed. Never treat a time/memory limit as unsolvability.

Exports appear in `outputs/osfond-repeated-main/analysis/<run-id>/` (paper),
`preflight-analysis/<run-id>/` (paired validation) or the corresponding smoke
folders. They include `queries.csv`, summary, comparisons and initial-replay
validation. Raw partial counters are explicitly scoped as last-checkpoint values.
Do not sum cumulative round cache snapshots as if they were independent counts.

For runs with matching core sources, join the finished full main and baseline
runs without rerunning controls:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_repeated_comparison \
  runs/osfond_main/MAIN_ID runs/osfond_repeated_main/BASELINE_ID \
  --output outputs/osfond-repeated-main/comparison
```

The completed historical main run may have different core source hashes from
this integration. The strict command below does not silently bypass that check.
Preserve the old run and both provenance manifests for a reviewed supplementary
comparison; this is not an instruction to rerun the main campaign.

Choose a fresh output directory. It requires equal limits, machines, dependencies,
core planner/execution/replay sources, inputs and the complete AND/OR configuration (mode, depth and quota). Different
wrapper/doc revisions are permitted when these core conditions match. It checks
complete inventories, matched outputs and feasible partial points, then exports
paired coverage, raw timing/work and round evidence with source report hashes.
Performance analysis must distinguish search from preprocessing/total job time,
coverage from successful-case timings, and single observations from repeated
performance evidence. This comparison does not imply results for an external
AND* implementation or arbitrary scalar planners.

Re-export an existing baseline/preflight run to a fresh directory:

```bash
.venv/bin/python -m analysis.osfond_repeated_main \
  runs/osfond_repeated_main/RUN_ID --output outputs/osfond-repeated-main/reexport
```

## Collect and return results

Return the complete raw baseline run and exports, not just a CSV. From the
checkout root, after successful execution:

```bash
campaigns/osfond_repeated_main/collect.sh \
  runs/osfond_repeated_main/BASELINE_ID outputs/osfond-repeated-delivery
```

If the colleague also holds the main run, include it as the optional third argument:

```bash
campaigns/osfond_repeated_main/collect.sh \
  runs/osfond_repeated_main/BASELINE_ID outputs/osfond-repeated-delivery \
  runs/osfond_main/MAIN_ID
```

The delivery directory must be fresh and outside the input run/export trees.
The script checks execution completion, creates `results.tar.gz` with raw runs,
baseline exports/logs and revision records, writes its SHA-256 checksum and an
archive inventory, and leaves original data intact. It also works on a finished
paired preflight run. Return the delivery directory; verify the checksum at the
receiver with `sha256sum -c results.tar.gz.sha256` before extraction into a separate
folder. Git ignores `runs/` and `outputs/`, so pushing code does not transfer data.
If execution failed, preserve and manually archive the failed run and error log
for diagnosis; the finished-run collection script intentionally rejects it.
