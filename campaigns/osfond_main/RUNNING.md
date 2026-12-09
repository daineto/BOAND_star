# Launch and collect the OS/FOND campaign

Run all commands from the repository root on the experiment machine. Use the
same checkout, native build, Python environment and resource settings for both
the main campaign and supplement. Do not edit planner sources or benchmark
inputs between them, and do not run the two profiles concurrently.

Definition 2 uses adaptive AND/OR by default: depth cap 6, work quota 256,
with the last completed depth selected separately for each state/budget call.
Task selection, budgets, utilities, limits and job counts remain unchanged.
The same setting applies to the repeated baseline and preflight profiles.

For fixed-depth controls, append the following to **every** related launch,
validation and dry-run command (including the supplement and baseline):

```bash
--andor-lookahead fixed --lookahead-depth 2
```

Depth 6 is another available fixed control. Adaptive mode accepts only cap 6;
its quota is the selected tested rule, not an additional tuning option.
Manifests/results record the mode, cap, quota and rule version; results also
record selected-depth counts and cache statistics. Exports retain these fields.
Old definition-1 depth-2 runs remain readable, but cannot be joined with new
runs. Comparisons require matching configurations and core source hashes: even
new fixed-depth runs require fresh matching controls under the new revision.
Do not update code while a campaign is running.

## 1. Install and check

Use Linux with Bash, Git, GNU timeout and the dependencies described in the
[repository installation guide](../../README.md#installation). Initialize the
submodules, create the local `.venv`, and [build the pinned native backend](../../README.md#run-an-experimental-campaign)
on this machine. Do not copy another machine's virtual environment or native
binary. The committed benchmarks are sufficient; original ZIPs, reference
searches and historical ignored runs are not needed.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --validate
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --ablation --validate
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --ablation --smoke
```

Validation should report 159 tasks/1,863 main jobs and 26 tasks/102 supplementary
jobs. The short smoke executions must finish successfully (36 main jobs and
12 supplementary jobs). A dry run checks scheduling; it does not replace these
installation checks and smoke searches.

Before committing to the long experiment, the optional
[local validation profile](PREFLIGHT.md) exercises two instances per domain,
all four heuristics and the 1×/2× budgets with short limits:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --preflight
```

This is 208 jobs with a default 10-second whole-job limit, approximately nine
minutes plus overhead at the limit with four workers. Inspect its errors,
replays and resource statuses as described in the profile guide. Repeat it on
the destination machine if practical. Preflight results remain separate from
paper results and must not be used as substitute main-run measurements.

## 2. Launch both profiles in a persistent session

For example, start a tmux session, change to this checkout inside it, and execute
the following Bash block. Adjust the limits once for the destination machine.
Memory is **virtual memory per job in KB**, not the whole campaign's RAM limit.
Defaults shown below permit up to four concurrent jobs with 6,000,000 KB each.
Whole-job time includes preprocessing, heuristics, search and policy replay.

```bash
tmux new -s osfond
```

Inside tmux, from the repository root:

```bash
set -euo pipefail
OSFOND_LIMITS=(--workers 4 --memory-kb 6000000 --time-limit 600 --cooperative-seconds 590)
OSFOND_SESSION_DIR="outputs/osfond-main/launch-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OSFOND_SESSION_DIR"
git rev-parse HEAD > "$OSFOND_SESSION_DIR/revision.txt"
git status --short > "$OSFOND_SESSION_DIR/working-tree.txt"
git submodule status > "$OSFOND_SESSION_DIR/submodules.txt"

PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run \
  "${OSFOND_LIMITS[@]}" --dry-run > "$OSFOND_SESSION_DIR/main-manifest.json"
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --ablation \
  "${OSFOND_LIMITS[@]}" --dry-run > "$OSFOND_SESSION_DIR/ablation-manifest.json"

PYTHONHASHSEED=0 .venv/bin/python -u -m campaigns.osfond_main.run \
  "${OSFOND_LIMITS[@]}" 2>&1 | tee "$OSFOND_SESSION_DIR/main.log"
PYTHONHASHSEED=0 .venv/bin/python -u -m campaigns.osfond_main.run --ablation \
  "${OSFOND_LIMITS[@]}" 2>&1 | tee "$OSFOND_SESSION_DIR/ablation.log"
```

`pipefail` preserves a failing launcher's exit status even though output passes
through tee. Detach with Ctrl-b then d; reconnect with `tmux attach -t osfond`.
Closing the SSH/VPN connection does not stop a detached server-side session.
If execution fails, retain its log and run directory. There is no resume option;
a new invocation starts a fresh run. Do not delete incomplete results or relabel
them as successful. At these limits the all-jobs-at-limit scheduling ceiling is
about 82 hours plus overhead for both profiles; actual runtime can be much lower.

Each invocation prints `Run: .../runs/osfond_main/<timestamp>-<id>` at startup
and `Report: .../report.json` after successful execution. Keep the two full-run
IDs from the launch logs; do not accidentally choose a smoke run or an earlier
failed attempt.

## 3. Locate and check the results

All paths are relative to the experiment checkout:

| Location | Contents |
| --- | --- |
| `runs/osfond_main/<run-id>/` | Essential raw run, including manifest, status, progress and final report |
| `runs/osfond_main/<run-id>/<domain>/<instance>/budget<bound>/<heuristic>/` | Per-job results, policy checkpoints, execution/resource record, status and logs |
| `outputs/osfond-main/analysis/<run-id>/` | Automatically exported `queries.csv`, `summary.json` and `comparisons.json` |
| `outputs/osfond-main/smoke-analysis/<run-id>/` | Smoke exports; these are not the main experimental results |
| `outputs/osfond-main/launch-.../` | Launch logs, inspected command manifests and revision records created above |

Set these Bash variables to the **relative paths printed by the actual runs**:

```bash
OSFOND_MAIN_RUN='runs/osfond_main/REPLACE_WITH_MAIN_RUN_ID'
OSFOND_ABLATION_RUN='runs/osfond_main/REPLACE_WITH_ABLATION_RUN_ID'
```

Check completion without rerunning planners:

```bash
.venv/bin/python - "$OSFOND_MAIN_RUN" "$OSFOND_ABLATION_RUN" <<'PY'
import json
from pathlib import Path
import sys

for name, profile, count in zip(sys.argv[1:], ('paper', 'ablation'), (1863, 102)):
    folder = Path(name)
    manifest = json.loads((folder/'manifest.json').read_text())
    status = json.loads((folder/'status.json').read_text())
    report = json.loads((folder/'report.json').read_text())
    assert manifest['campaign'] == report['campaign'] == 'osfond_main'
    assert manifest['profile'] == profile
    assert status['state'] == 'finished', (name, status)
    assert len(manifest['jobs']) == len(report['records']) == count
    print(name, profile, count, 'executed jobs; summary:', report['summary'])
PY
```

Here `finished` means the campaign executed and collected every job, not that
every planner search completed its frontier. Time/memory limits are retained
outcomes; their feasible checkpoints must stay in the returned data.

If automatic exports are missing but the raw run is finished, regenerate them
to a **fresh** output directory without rerunning searches:

```bash
.venv/bin/python -m analysis.osfond_main "$OSFOND_MAIN_RUN" \
  --output outputs/osfond-main/reexport-main
.venv/bin/python -m analysis.osfond_main "$OSFOND_ABLATION_RUN" \
  --output outputs/osfond-main/reexport-ablation
```

Create the matched heuristic-ablation tables, also without new searches:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_main_ablation \
  "$OSFOND_MAIN_RUN" "$OSFOND_ABLATION_RUN" \
  --output outputs/osfond-main/ablation-comparison
```

This command requires a fresh output directory and checks matched resources,
machine/dependency identities, planner sources, inputs and numerical outputs.
If it fails, return the original runs and error log rather than changing data
or limits to force agreement.

## 4. Package and return the data

Return **both complete raw run directories**, not only the CSVs or final report.
The raw directories contain the policy/checkpoint and provenance evidence needed
for validation and further analysis. Include the analysis exports and launch
logs as well. If a run failed, package its directory too when reporting the issue.
Do not delete results after creating the archive.

With the same run-path variables set, create a compressed archive and checksum:

```bash
OSFOND_DELIVERY_DIR="outputs/osfond-delivery-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OSFOND_DELIVERY_DIR"
git rev-parse HEAD > "$OSFOND_DELIVERY_DIR/revision.txt"
git submodule status > "$OSFOND_DELIVERY_DIR/submodules.txt"
tar -czf "$OSFOND_DELIVERY_DIR/results.tar.gz" \
  "$OSFOND_MAIN_RUN" "$OSFOND_ABLATION_RUN" outputs/osfond-main \
  "$OSFOND_DELIVERY_DIR/revision.txt" "$OSFOND_DELIVERY_DIR/submodules.txt"
(cd "$OSFOND_DELIVERY_DIR" && sha256sum results.tar.gz > results.tar.gz.sha256)
tar -tzf "$OSFOND_DELIVERY_DIR/results.tar.gz" > "$OSFOND_DELIVERY_DIR/archive-contents.txt"
```

The archive is outside `outputs/osfond-main`, so it does not include itself.
Transfer `results.tar.gz` and `results.tar.gz.sha256` using your agreed file
transfer method. At the receiver, place them together and run
`sha256sum -c results.tar.gz.sha256` before extraction into a separate directory.
The archive preserves checkout-relative paths, so the two raw runs can be
identified and their exports regenerated from the matching repository revision.

`runs/` and `outputs/` are Git-ignored. **A Git commit or push does not transfer
experimental results.** Do not include `.venv`, native build trees or the entire
repository in the results archive; use the recorded revision to identify code.
