# FrozenLake diversity suite — journal_tradeoffs definition 2

This fixed mixed suite is the explicitly approved first FrozenLake instance
selection. It is intended for overall coverage, policy quality and performance
comparisons across varied constructions. It is not a controlled parameter sweep
or a finalized journal-wide benchmark. Dedicated future scalability collections
will be separate. Definition 1 and its 19-instance pilot manifest remain intact.

The selected inputs are frozen in `benchmarks/journal_tradeoffs/diversity_v2/`.
The collection uses one shared domain:

```text
diversity_v2/
├── domain.pddl
├── instances/     # 16 problem files
└── metadata/      # one generation JSON per instance
```

`diversity-instances.json` pins all 16 domain/problem hashes;
`diversity-references.json` records costs, geometry, parameters, selection reasons,
solvability and the resource-limited tier. Collection names replace generator
names in the PDDL problem declaration and filename; this authoring-only transform
is recorded in each generation metadata file. Original movement semantics and
domain contents are unchanged. The one-time authoring command is
`python -m campaigns.journal_tradeoffs.freeze_diversity`; it refuses overwrite.

| Family | Fixed cases | Evaluation role |
|---|---|---|
| Original corner | 3×4, 3×8 | Two finite tradeoffs; contrasting difficulty |
| Recovery | h5, cyclic and pit tails | Cyclic alternative and two finite policies |
| Open rooms | 3×4, one and four stages | Open geometry, fronts of two and five points |
| Width-five rooms | h5, h6, one stage | More search with invariant optimal costs |
| Corner bypass | h7/k1, h9/k1, h4/k2 | Cost scaling, intermediate/hard search and composition |
| Staircase | size 6, three and ten stages | Fronts of four and eleven points |
| Top entry | width 5, h6 | Singleton control |
| Barrier | 5×5 | Unsolvability control |
| Resource-limited tier | width 5, h4, two stages | Known solvable; previously exhausts 6 GB |

There are 15 known-solvable instances and one unsolvable input. Fourteen solvable
instances are expected to complete based on prior checks/preflight, emitting 44
policies per BOAND configuration. The resource-limited case has a three-point
reference front; failure to compute it is not unsolvability. Keep every selected
case regardless of the result. Definition changes require explicit versioning.

## Execution

Build the pinned native backend first. The dedicated runner executes direct
FD/hmax, direct FD/LM-cut and installed PRP seed zero: 48 jobs, 600 seconds per
invocation, 6,000,000 KB virtual memory/job, four workers and hashseed zero.
No other campaign runs concurrently. This is a single observation per input and
planner, not a repeated timing experiment. Diagnostics are disabled for timing.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_tradeoffs.diversity_run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_tradeoffs.diversity_run --profile smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_tradeoffs.diversity_run --profile diversity
```

`smoke` checks corner-h4, recovery-h5-pit, top-entry-h6 and barrier-5x5 (12 jobs)
with all the same limits. It has no 60-second suite deadline. Dry runs validate
input hashes, selection, configurations and scheduling but not planner success.
Use this dedicated command to include PRP; the definition-1 generic runner
continues to mean the original pilot.

Each worker runs independent original-PDDL policy replay after its planner,
with the same memory limit and a separate 120-second deadline. BOAND replay
follows all selected move outcomes and checks properness and both costs. PRP
uses its existing original-task interpreter. Incorrect completed BOAND fronts,
replay failures and unexpected BOAND crashes fail execution; resource failures
are retained as measurements. All selected jobs remain scheduled. A complete
no-policy search counts as an unsolvability proof only for BOAND. PRP weak,
incomplete or missing exports never count as proper solutions or establish
unsolvability. Valid timeout incumbents may contribute first-policy coverage.

Raw source snapshots, revision, exact commands, input hashes, PRP revision and
executable hashes, stdout/stderr, execution timings, peak child RSS, statistics
and replay outcomes are saved under `runs/journal_tradeoffs_diversity/`.
Per-job `measurement.json` files checkpoint completed jobs even if ordered
collection waits for a slower earlier job. Final source/input/provenance checks
run before marking the campaign finished. Do not modify planner source during
execution. Backend setup/translation timings are retained where emitted.

```bash
.venv/bin/python -m campaigns.journal_tradeoffs.diversity_report \
  runs/journal_tradeoffs_diversity/RUN_ID outputs/frozenlake-diversity/report.md
```

Report proper-policy coverage on the 15 solvable inputs; report unsolvability
separately. Completed-front coverage and costs are additional BOAND metrics.
Keep the hard tier visible in totals and separate in interpretation. Infinite
worst cost is never a finite quality ratio. PRP internal certification markers
are not independently saved policy snapshots; only the exported policy is
replayed. End-to-end first markers include startup, while BOAND completion
search time excludes preprocessing. No selection is revised after viewing these
results. See the [family catalog](../../docs/milestones/frozenlake-family-catalog.md) for
visualizations, generators and scientific limits.

## Verified layout migration

The former per-instance folders each held an identical domain. They were
consolidated into the shared layout without changing any problem, domain or
metadata bytes. `manifest-migrations.json` records the exact old/new manifest
hashes and all 48 old-to-new file mappings, including the sixteen identical
domain copies. There are now 33 payload files: one domain, sixteen problems and
sixteen metadata files. Instance order, names, selection, expected costs, profiles
and resource limits are unchanged; definition 2 remains the same scientific suite.

Original metadata retains its authoring hashes and original generated names.
Historical runs and source snapshots retain their old paths; the migration
record supports interpretation, not resuming an old execution under changed
paths. The analysis of the completed 48-job run is byte-identical after this
move. No planners were rerun. New freezes use the shared-domain layout directly;
exploratory generators may continue to emit self-contained folders.
