# Supplements to the completed main campaign

Keep the completed main run as the reference. These commands run only the three
additional experiments, using the same 159 tasks and 621 budget queries:

| Supplement | Guidance | Additional jobs |
|---|---|---:|
| Repeated constrained search | Original fixed AND/OR depth 2 | 621 |
| Joint search with hmax sum extension | Utility-sum, without lookahead | 621 |
| Joint search with adaptive lookahead | Per-call completed-depth selection, cap 6 / quota 256 | 621 |

Blind, Katz hmax and the original joint depth-2 control are not rerun. The smaller
utility-sum ablation is still available through `--ablation` (102 jobs);
`--utility-sum` instead covers every main-campaign query.
No benchmark construction, reference search or utility resampling is performed.

Use the complete checkout, local `.venv` and pinned native build described in
[installation](../../README.md#installation). Run from the checkout root and
keep the main campaign's machine, dependencies and limits wherever possible.
Do not run supplements concurrently. The default whole-job limit is 600 seconds,
with 590 cooperative seconds, four workers and 6,000,000 KB virtual memory/job.
The repeated search shares this allowance across all scalar rounds.

## Validate and smoke

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --utility-sum --validate
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --adaptive --validate
campaigns/osfond_repeated_main/launch.sh --validate
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --utility-sum --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --adaptive --smoke
campaigns/osfond_repeated_main/launch.sh --smoke
```

Each smoke executes only 12 cheap supplementary jobs. `--validate` checks inputs
and installation without search; `--dry-run` prints the exact manifest without
executing jobs. The optional baseline `--preflight` schedules fresh paired
controls for local validation only; it is not needed to launch any full
supplement and is not a request to repeat main-campaign measurements.

## Launch the supplements

Use a persistent tmux session and retain the output logs. The following commands
run the supplements sequentially. Run just the desired line if only one is
needed. Adjust limits consistently with the original main run before execution:

```bash
set -euo pipefail
OSFOND_SUPPLEMENT_LIMITS=(--workers 4 --memory-kb 6000000 --time-limit 600 --cooperative-seconds 590)
OSFOND_SUPPLEMENT_LOGS="outputs/osfond-supplements/launch-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OSFOND_SUPPLEMENT_LOGS"
git rev-parse HEAD > "$OSFOND_SUPPLEMENT_LOGS/revision.txt"
git submodule status > "$OSFOND_SUPPLEMENT_LOGS/submodules.txt"

campaigns/osfond_repeated_main/launch.sh "${OSFOND_SUPPLEMENT_LIMITS[@]}" \
  2>&1 | tee "$OSFOND_SUPPLEMENT_LOGS/baseline.log"
PYTHONHASHSEED=0 .venv/bin/python -u -m campaigns.osfond_main.run --utility-sum \
  "${OSFOND_SUPPLEMENT_LIMITS[@]}" 2>&1 | tee "$OSFOND_SUPPLEMENT_LOGS/utility-sum.log"
PYTHONHASHSEED=0 .venv/bin/python -u -m campaigns.osfond_main.run --adaptive \
  "${OSFOND_SUPPLEMENT_LIMITS[@]}" 2>&1 | tee "$OSFOND_SUPPLEMENT_LOGS/adaptive.log"
```

The baseline defaults to fixed depth 2. Its `--andor-lookahead adaptive` option
is an additional optional experiment, not part of the three runs above.
`--adaptive`, `--utility-sum`, `--ablation` and `--preflight` are mutually
exclusive. The adaptive supplement requires the selected adaptive rule.
Invoking the main launcher without a supplement/profile flag
still schedules the full main experiment; do not use that command for supplements.

## Locate and return the results

Each launcher prints the fresh raw run path. Keep the entire run, not only CSVs:

| Run | Raw results | Automatic exports |
|---|---|---|
| Baseline | `runs/osfond_repeated_main/<run-id>/` | `outputs/osfond-repeated-main/analysis/<run-id>/` |
| Utility-sum | `runs/osfond_main/<run-id>/` with profile `utility-sum` | `outputs/osfond-main/utility-sum-analysis/<run-id>/` |
| Adaptive | `runs/osfond_main/<run-id>/` with profile `adaptive` | `outputs/osfond-main/adaptive-analysis/<run-id>/` |

Utility-sum smoke exports use `utility-sum-smoke-analysis/`; adaptive smoke
exports use `adaptive-smoke-analysis/`; baseline smoke exports
use `smoke-analysis/`. Results record the actual mode, depth/quota, source/input
hashes, resource limits, policies, completion statuses and counters. Time/memory
limits are explicit incomplete results, not unsolvability. A finished execution
means all jobs were attempted, not that every front was completed.

Archive the supplementary raw directories, corresponding exports and launch logs using
the [main collection instructions](RUNNING.md#4-package-and-return-the-data)
and [baseline collection script](../osfond_repeated_main/README.md#collect-and-return-results).
The baseline script may include the completed main as its optional third path;
it does not automatically collect the separate joint-search supplements.
Include their raw runs and utility-sum/adaptive export directories in the
delivery archive too. Git push does not transfer ignored raw data or exports.

The completed main is not modified or relabelled. Existing strict matched-join
commands require matching core source hashes and definitions. The adaptive
extension intentionally changes guidance; a baseline built from this newer
integration may also have different source hashes. Preserve both manifests for
an explicit provenance review when analyzing against the historical main run;
do not bypass these checks or infer a need to rerun the main campaign. These
supplements add observations alongside the original results.
