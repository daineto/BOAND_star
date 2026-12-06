# OS/FOND heuristic pilot, definition 1

User-requested test of the new hmax variants on the existing 28-task primary
construction pilot; not a full 248-source-task campaign. Same frozen PDDL,
seed-0 utilities, joint Umin/Umax, robust Cmax feasibility and direct FD grounding.
Only guidance varies:

- Katz hmax (`katz-keyder-hmax-v1`).
- Utility-sum (`independent-utility-sum-v1`).
- Depth-two AND/OR (`andor-utility-loss-v1`), using utility-sum at its cutoff.

No repeated-constrained algorithm, blind control, extra utility seeds or depth
factorial is added. Each job independently constructs its own caches. Versions,
effective depth and per-model cache statistics are recorded.

## Sweep and resources

The agreed normalized grid is 1/4, 1/2, 1 and 2 times the proven optimal classical
hard-goal cost. Floor to integer costs, retain zero and run each distinct budget
once, recording every multiplier it represents. Zero is a valid stopping-only
budget on these positive-cost tasks; do not silently clamp to one. The two
Zenotravel exceptions (zero and unavailable references) use absolute 0/1/2/4
controls, reported separately. No new reference search is performed.

There are 102 distinct normalized queries plus eight control queries: **110
queries, 330 jobs**. Four workers, 6,000,000 KB virtual memory/job, 600 seconds
whole/job, 590 cooperative seconds including preprocessing and checkpoints.
Worst-case waves take approximately 13 hours 50 minutes plus overhead. Rotate
configuration order by task/budget and interleave matched triples. Run alone,
keep source fixed, and detach the controller for VPN/SSH-independent execution.

## Validation and reporting

Reuse the matched worker's independently replayed stop/answer checkpoints,
emergency reserve and explicit resource-failure states. A memory-failure record
may contain only last-checkpoint counters, labeled as such. It never establishes
complete coverage. Callback replay/output is charged within each job's allowance.
Record preprocessing, heuristic setup/evaluation, search, callback work, whole-job
wall time, RSS, work counts and caches. A single run does not establish repeatable
timing superiority. No prior results replace new matched controls.

Every completed pair of heuristics must agree on utility fronts and representative
cost vectors; completed fronts must dominate every saved partial incumbent from
other configurations. Unknown/duplicate/missing configurations fail analysis.
Wrong heuristic/depth provenance, invalid replay, numerical contradictions and
worker/execution errors fail execution; resource limits are retained observations.
Check source/input/backend/package identities after execution. Exports retain
all selected queries, budget labels, resource status and checkpoint scopes.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_heuristic_pilot.freeze
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_heuristic_pilot.run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_heuristic_pilot.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_heuristic_pilot.run
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_heuristic_pilot RUN --output FRESH_OUTPUT
```

Freeze refuses overwrite. Smoke uses smallest Acrobatics/Doors/Zenotravel, all
selected budgets and heuristics: 36 jobs, 30 seconds whole/25 cooperative, same
memory/workers, a 60-second suite deadline, all queries complete, independently
replayed and numerically matched. Existing analytical OS/FOND smokes and oracle
tests remain correctness gates. Generated runs/exports remain ignored.
