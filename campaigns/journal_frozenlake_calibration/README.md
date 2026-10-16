# FrozenLake staged-family calibration — definition 1

Authorized exploratory calibration of the width-five, entry-row-two open rooms
and the corner-core/outside-bypass family. No frozen input collection or default
journal profile changes. See [family catalog](../../docs/milestones/frozenlake-family-catalog.md).

There are 14 distinct inputs and at most 42 jobs (one measurement each):

- Open height ladder: h=5,6,7,8, k=1, width=5.
- Open stage ladder: h=5, k=1,2,3,4, width=5.
- Bypass height ladder: h=4,6,8,10, k=1.
- Bypass stage ladder: h=4, k=1,2,3,4.

Each configuration runs its ladders in order and reuses the shared anchor.
After two consecutive timeout or memory failures on an axis, larger inputs on
that axis are skipped for that configuration, explicitly recorded. Other axes
and configurations continue. Unexpected BOAND failures, incorrect completed
fronts and failed BOAND replay fail the study. Worker exceptions are recorded;
other already scheduled configuration workers may finish before shutdown.

Configurations: direct FD/hmax, direct FD/LM-cut (BOAND bw, MinSum/MaxSum,
Delta, largestg), PRP seed 0 with exported policy and final simulations disabled.
Limits: 600 seconds per invocation, 6,000,000 KB virtual memory per job;
three parallel configuration workers. Replay replaces a planner within its
worker, with the same memory limit and a separate 120-second timeout.
Never run alongside another campaign. Input hashes, source snapshots/revision,
PRP provenance and exact commands are saved before execution. No planner source
changes while running. A dry run only generates inputs and a manifest.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_frozenlake_calibration.run \
  --directory outputs/frozenlake-calibration-dry --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_frozenlake_calibration.run \
  --directory runs/journal_frozenlake_calibration/RUN_ID
```

Both commands require a fresh directory. Inspect per-job requests, execution,
statistics, replay and measurement JSON. Per-configuration measurement files
are checkpointed; status.json records running/finished/failed. Final provenance
checks confirm planner sources, PRP and inputs are unchanged.

Expected fronts come from the documented family proofs, not these runs.
All BOAND exports, including timeout incumbents, are independently replayed.
PRP coverage requires a valid original-PDDL replay; weak or incomplete exports
contribute zero. PRP quality is compared to the complete reference front;
infinite worst cost is never a finite ratio. Timing markers are internal first
proper-policy acceptance (BOAND) and first strong-cyclic certification (PRP);
only exported policies are independently replayed, so the PRP certification
snapshot itself is not validated. End-to-end marker times include startup;
BOAND stats additionally expose first and completion search times and work.
PRP has no complete-front timing/optimality claim. Peak child RSS is a sampled
OS high-water metric for a child process, not aggregate memory for a process tree.
Single measurements locate ranges; they do not establish repeatable speedups.

Runner revision 2 recognizes a terminal Python `MemoryError` as an explicit
memory failure while preserving the raw generic return code. The initial run
stopped on this infrastructure classification gap at height seven.
`--reuse-prior-run PATH` imports saved executions into a fresh run only after
checking planner sources, PRP provenance and input hashes. Imported artifacts
retain their original requests/timings and record `reused_from`; policies are
replayed again. This avoids remeasuring completed or memory-limited jobs.

## Definition 2: smaller stages and intermediate heights

Explicitly requested follow-up, using unchanged planners, limits, configurations,
replay rules and adaptive stopping. Run with `--definition 2` and a fresh directory.
Twelve distinct inputs, at most 36 jobs, one observation per configuration:

- Width-five open rooms at height four, stages 1,2,3,4. Their front is
  `(12k−6+j,30k−11−5j)`, j=0,…,k; do not use the height≥5 formula.
- Corner bypass single rooms at heights 5,7,9.
- Narrow staircase size six, stages 3,4,6,8,10. The existing staircase
  composition theorem supplies exact reference fronts of sizes 4,5,7,9,11.

Definition 1 remains the default and retains its input selection and costs.
Definition 2 does not reuse prior executions. The staircase route-size parameter
is recorded as `size`, rather than interpreting it as room height. This is still
calibration, not a finalized paper suite or a repeated timing comparison.

Runner revision 4 uses original-PDDL single-position replay for staircase maps:
`analysis.frozenlake_replay_job`. The generic all-outcome grounder exceeded the
preflight replay deadline despite a completed 0.04-second staircase search.
The specialized replay enumerates applicable original-PDDL moves, follows every
selected outcome, checks properness and best/worst costs, and rejects missing or
inapplicable actions. It agrees with generic replay on the open-room preflight;
strong, cyclic and invalid examples have dedicated tests. Memory/time replay
bounds are unchanged. Definition-1 replay behavior remains unchanged.
