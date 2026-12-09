# Main OS/FOND comparison, definition 2

For a colleague running this on another machine, follow the
[launch and results handoff checklist](RUNNING.md). It includes persistent
execution, configurable limits, completion checks and an archive to return.

The main campaign has already run. Use the [supplement-only guide](SUPPLEMENTS.md)
for the repeated baseline, full utility-sum extension and adaptive extension. Full-main commands below are
retained for reproducibility; no replacement main run is needed. All three methods compute the same robust-budget
Umin/Umax frontier with the same four-dimensional representative guarantee.

| Profile | Fixed inputs | Methods executed | Jobs |
| --- | --- | --- | ---: |
| Main (`paper`) | 159 tasks, 13 domains, 621 distinct budget queries | blind, Katz hmax, depth-two AND/OR | 1,863 |
| Full utility-sum supplement (`--utility-sum`) | All 159 tasks / 621 existing queries | utility-sum without lookahead only | 621 |
| Adaptive supplement (`--adaptive`) | All 159 tasks / 621 existing queries | adaptive AND/OR only | 621 |
| Adaptive smoke (`--adaptive --smoke`) | Same three quick tasks / 12 queries | adaptive AND/OR only | 12 |
| Supplement (`--ablation`) | First and upper-median numbered task in each selected domain: 26 tasks, 102 budget queries | utility-sum only | 102 |
| Smoke | Acrobatics p1, Doors p1, Truck p1; all 12 budget queries | same three main methods | 36 |
| Supplement smoke | Same three tasks/12 queries | utility-sum | 12 |
| Local validation (`--preflight`, version 2) | Same fixed 26-task subset, 1× and 2× budgets | all four methods | 208 |

For a broader but bounded local check before the long runs, see the
[preflight validation profile](PREFLIGHT.md). It uses 10 whole-job/8 cooperative
seconds by default, keeps resource-limited results, and does not replace any
main or supplementary observations.

## Fixed scientific choices

`instances.json` pins evaluation selection v2 and the complete construction
manifest by SHA-256. It retains Earth Observation, excludes Zenotravel, and uses
only Icylake p01–p15 and Tireworld Truck p1–p15. Every other domain is unchanged.
All 159 tasks have positive proven optimal all-outcome classical hard-goal
reference costs. Those costs scale budgets; they are not robust-policy optima.
The utility seed is 0; original goals have utility 10, and floor(5% of eligible
non-goal dynamic facts) receive seeded weights 1–5. Construction and references
are reused unchanged; no preparation, reference search or utility resampling is
performed by this campaign.

Use the frozen 1/4, 1/2, 1, 2 sweep, floor to integer budgets, retain zero and
execute each distinct budget once, retaining merged multiplier labels. Each job
uses direct Fast Downward grounding, positive unit original-action costs, joint
frontier search, budget-aware admissible estimates and independent policy replay.
Main AND/OR retains fixed depth 2 with utility-sum cutoff bounds. The opt-in
`--adaptive` supplement uses cap 6, quota 256 and the last fully completed depth
for each state/budget call. Each job builds its own caches; no factorial or
main-control rerun is added. See [integration validation](../../docs/studies/planner/osfond-adaptive-launcher.md).

The supplement selects the first and upper-median numeric instance *within the
main selection*, before the main results. For an even domain size n, upper median
means zero-based position n//2. It executes only the missing utility-sum method.
Reuse matching Katz hmax and AND/OR records from the main run to form the three-way
nested ablation; do not repeat those controls. Compare Katz vs sum for aggregation
and sum vs AND/OR for added lookahead. No repeated-constrained baseline is included
in this definition; that comparison remains separate.

## Install on the experiment machine

Copy or check out this repository revision with its submodules and committed
benchmark collections. Historical ignored runs and the original uploaded ZIPs
are not needed. Use Linux with GNU timeout; follow the repository
[installation instructions](../../README.md#installation) for the virtual
environment and the [native backend build](../../README.md#run-an-experimental-campaign).
Build the pinned native dependency on the destination machine; do not copy this
machine's virtual environment or native binary. The launcher resolves paths from
the checkout and uses the destination interpreter. It does not contain this
server's address or installation directory.

Run commands from the repository root. Check installation and every selected
PDDL hash without executing searches:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --validate
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --ablation --smoke
```

Smoke has a fixed 60-second suite deadline, 30 seconds whole/25 cooperative per
job, four workers and the same per-job memory limit. All searches must complete,
all saved policies must replay and all completed fronts/representative costs must
agree across methods. Analytical oracle tests remain a separate correctness gate.

## Launch with configurable resources

Defaults are four workers, **6,000,000 KB virtual memory per job**, and 600 seconds
whole-job time, including preprocessing, heuristic setup, replay and output.
The default cooperative allowance is 590 seconds. Every worker is also externally
bounded by GNU timeout. Resource limits do not establish unsolvability.

```bash
# Inspect all commands and effective limits before launching.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run \
  --workers 4 --memory-kb 6000000 --time-limit 600 --dry-run > main-manifest.json

# Main campaign: choose limits to fit the destination machine.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run \
  --workers 4 --memory-kb 6000000 --time-limit 600

# Run afterwards, under identical conditions, for the matched ablation.
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_main.run --ablation \
  --workers 4 --memory-kb 6000000 --time-limit 600
```

`--cooperative-seconds` can set an explicit cooperative allowance strictly below
`--time-limit`. If only the whole-job limit changes, the allowance becomes
max(90% of the limit, limit minus 10 seconds). Invalid or nonpositive limits fail.
Record different resource choices as different experimental conditions. Use the
same worker/time/memory settings for main and supplement; do not run them
concurrently. Choose concurrency with enough RAM for the configured limits and
other machine activity. This server retains its four-worker cap.

Use tmux on the destination machine for a persistent run, or detach with nohup
and redirect the log. Each invocation prints its fresh UUID run directory under
`runs/osfond_main/`, with its profile, exact commands, Git revision, source and
input hashes, package/native identities, limits, controller PID, progress and
per-job outputs. Source and inputs must remain fixed through both runs for the
matched ablation. Logs/results survive client disconnects when detached.
There is no resume option in this dedicated runner; an interrupted run remains
preserved and a new invocation starts a fresh run.

The separately prepared [repeated constrained baseline](../osfond_repeated_main/README.md)
runs only the 621 repeated queries with original fixed-depth-2 guidance for
comparison with the completed main AND/OR observations for matched comparison. It has its own portable launch/collection
scripts and paired validation preflight; it does not add jobs to this launcher.

At default limits, the main run has an approximately 77h40m all-jobs-at-limit
ceiling plus overhead; the supplement adds 4h20m. These are scheduling ceilings,
not runtime predictions. Tight-budget jobs can finish much sooner. This is
1,965 jobs in total versus 2,484 for running all four methods everywhere.

## Results and checks

After execution the launcher automatically exports per-query CSV, summary and
matched comparisons to `outputs/osfond-main/{analysis,smoke-analysis}/RUN_ID/`.
Raw results, replayed policy checkpoints, whole-job wall time, process peak RSS,
preprocessing/search/checkpoint timings, expansions/generations, heuristic caches,
first search-policy time and effective lookahead depth remain recorded. Memory
failures may expose only last-checkpoint counters, explicitly labeled. Immediate
stopping is tracked separately and is not assumed to have utility (0,0).

Combine the completed main and supplementary runs into a three-method ablation:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_main_ablation \
  runs/osfond_main/MAIN_ID runs/osfond_main/ABLATION_ID \
  --output outputs/osfond-main/ablation-comparison
```

The combination requires equal resource limits, frozen inputs, planner/executor
sources, native/translator/package identities and complete execution inventories.
It checks completed fronts and four-dimensional representative vectors for
agreement and ensures complete fronts dominate saved feasible partial points.
It preserves both source reports and their hashes as provenance. Partial searches
remain partial; they do not contribute certified frontier sizes or completeness.

These exports support coverage and budget-difficulty analyses, nested heuristic
ablations, completed-front structure and endpoint/intermediate utility trade-offs,
and feasible incumbent comparisons for incomplete fronts. Timing observations are
single-run measurements; no repeated speedup claim is implied. Aggregate by task
and domain as well as query, retain all resource failures, and distinguish
completed-case frontier statistics from all-query coverage.

The frozen selection is committed. Reproduction should not rerun `freeze`; it
refuses overwrite. If needed, inspect exports again using
`.venv/bin/python -m analysis.osfond_main RUN --output FRESH_OUTPUT`.
