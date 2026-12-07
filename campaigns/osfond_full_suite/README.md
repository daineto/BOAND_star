# Full OS/FOND suite construction

## Approved evaluation selection v2

Current `evaluation-selection-v2.json` supersedes v1: select numeric instance
numbers 1–15 from Icylake (`p01`–`p15`) and Tireworld Truck (`p1`–`p15`),
keep Zenotravel excluded, and keep every other domain unchanged, including
Earth Observation. This yields **159 tasks in 13 domains, 621 distinct normalized
budget queries, and no absolute controls**. Numeric selection avoids taking the
first 15 lexicographically sorted filenames. No planner results determine this
size reduction. The resolver below defaults to v2; v1 remains preserved.

### Historical evaluation selection v1

The evaluation excludes the entire Zenotravel domain (15 tasks) and retains
Earth Observation. The versioned `evaluation-selection-v1.json` pins the frozen
source manifest and explicitly lists selected and excluded identities. It selects
**233 tasks in 13 domains, with 914 distinct normalized budget queries and no
absolute controls**. Utility assignments, reference costs and budgets are unchanged.
Planner configurations for the final comparison remain to be defined.

Zenotravel was absent from the rejected-paper collection and ten of its tasks
lack certified references, while one has a zero reference. Earth Observation,
also absent historically, has positive certified references for all 15 tasks and
remains included despite its low pilot coverage. This is a domain-level decision;
no individual tasks are removed based on OS search completion or heuristic wins.

Resolve the current approved selection for future evaluation manifests with
`campaigns.osfond_full_suite.selection.load_selection()`. Inspect or validate it:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.selection
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.selection --manifest
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.selection --validate
```

The construction commands below retain all 248 sources, including Zenotravel,
for provenance. They do not execute the selected evaluation campaign. The frozen
collection, source inventory, construction smoke and historical pilot runs are
unchanged; do not treat their full inventory as the approved evaluation selection.

## Complete source construction

This user-authorized build constructs all **248 numbered original FOND tasks**:
218 from `fond-domains-orig.zip` and 30 Icylake files from the preserved BOAND*
collection. Keep the one structurally duplicate source, marking its identity.
The motivating example is recorded as excluded, not counted as a numbered task.
Original/ICAPS inputs and historical OS/FOND archives are never overwritten.

## Fixed construction protocol

- Source freeze: `benchmarks/osfond/reference_full_v1/`. Original byte-identical
  PDDL, prepared all-outcome hard-goal tasks, hashes, source lineage and metadata.
- Final suite: `benchmarks/osfond/full_suite_v1/`. Share identical domain content
  by hash, with `instances/`, `metadata/`, `selection.json`, and `files.json`.
- Unit original-action cost; preserve every nondeterministic outcome, including
  no-ops. Reference preparation expands finite forall and static negative equality
  using the same tested compiler as the pilot.
- One primary utility seed (0), same construction version as the pilot. Original
  goal literals have utility 10. Assign random integer 1–5 utility to exactly
  floor(5% of eligible positive non-goal dynamic facts); no forced minimum. The
  pool uses original predicates appearing in grounded effects after all-outcome
  relaxed reachability; exclude static/compiler facts and underlying goal atoms.
- Positive **certified optimal all-outcome classical hard-goal cost** anchors
  budgets at 25/50/100/200%, floor to integers, retain zero and deduplicate, recording
  all represented multipliers. Query budgets are metadata; templates have no
  `:bound`, so the same utility task is shared across budget queries.
- Zero, unresolved and proven classically-unsolvable references are separate
  labeled controls with absolute budgets 0/1/2/4. An unproved feasible reference
  plan remains a diagnostic incumbent and never supplies a normalized budget.

The build first constructs/audits all 248 tasks, then searches missing reference
costs. Reuse 27 pilot optima only after checking prepared input hashes, replay/
optimality flags, cached artifact/report hashes, search/compiler/replay code and
pinned native/translator identity. Cache provenance is part of each anchor.
There are initially 248 construction jobs plus 221 new reference jobs, **469
bounded jobs**, not an OS planner comparison. Definition 1 used native hmax A*; current definition 2 uses native LM-cut A*,
both with independent original-goal plan replay. No robust-policy searches,
heuristic factorial, utility sensitivity or OS search campaign is included.

## Resources, guards and freeze

At most four jobs, 6,000,000 KB virtual memory each, 600 seconds whole/job;
reference cooperative deadline 590 seconds includes grounding/setup/replay.
Construction is bounded externally at 600 seconds and includes all grounding,
utility assignment, independent action/outcome/unit-cost comparison and initial
stopping-policy replay. A construction/audit failure interrupts the build instead
of dropping a task or publishing a partially constructed suite. Reference limits
are recorded and do not establish unsolvability. Construction memory failures
write explicit status after releasing an 8 MiB emergency reserve.

Run alone with fixed source and input hashes. Verify source/input/backend/package
identities after all jobs. Preserve raw requests, execution/resource states,
reference proofs/incumbents and construction audits in `runs/osfond_full_suite/`.
Write references.json before collection metadata so its hash is stable. Copy
actual replayed reference plans/certificates into each domain's references/ folder
so the frozen collection retains them independently of ignored raw runs. Stage and
hash every final file, then rename into a fresh target and validate its inventory.
Never overwrite an existing frozen source collection or final suite.

A successful build does not mean every task has a positive optimal reference.
The final summary separates normalized tasks, zero controls, unresolved controls,
proven-unsolvable controls, query counts and tasks without incidental rewards.
Do not exclude tasks based on resource outcomes or which planner benefits.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.freeze \
  --archive /media/datos/aineto/fond_multiobjective/fond-domains-orig.zip
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.run --validate
```

Smoke constructs Acrobatics p1, Miner p1 and Zenotravel p1, searches all three
references afresh (2/5/0 expected), validates transitions/stop policies and freezes
an ignored three-task collection inside its run. Six jobs, 30 seconds whole/25
cooperative, four workers, same memory and 60-second suite deadline. It does not
publish to the full-suite target. The long controller may run detached; its PID,
source revision and log must be recorded so it survives VPN/SSH disconnects.

## Definition 2: LM-cut reference searches and verified recovery

Definition 2 keeps source collection version 1 and the construction/budget rules
unchanged. Following the user's request, unfinished classical references now use
native LM-cut with the same A* engine, unit costs, goal test and independent plan
replay. A* reopens on cheaper g-values, so consistency is not assumed. Legacy
worker calls still default to hmax; this option is restricted to deterministic
references. Certified hmax optima remain valid anchors and retain their original
heuristic/worker provenance. The source/compiler/search/replay and pinned backend
checks still apply; the known legacy hmax worker hash is explicitly compatible.

The first full build stopped after a worker received SIGKILL (-9). Its cause is
not certified as out-of-memory. Definition 2 records such a worker as
`unresolved-external-kill` instead of inferring unsolvability or stopping the entire
build. Other execution or numerical errors still interrupt it. Use fewer workers
when other server processes consume memory; the recovery uses two rather than
four, retaining 6,000,000 KB/job and the same whole/cooperative deadlines.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_full_suite.run \
  --workers 2 --recover-from runs/osfond_full_suite/2026-12-06T19-44-02Z-3e7326c1
```

Recovery requires a stopped run, matching frozen inputs, unchanged planning/
construction/replay code (with the explicit legacy-worker compatibility above),
matching backend/packages and valid artifact hashes. It imports the 248 audited
constructions and 11 new certified optima from the interrupted run, plus the 27
pilot optima. Only the remaining 210 references run afresh. Recovery artifacts
are included in the new run's input-integrity guards. Prior raw run/status records
remain intact. Progress counts new jobs and reports recovered constructions
separately. Smoke recovery can freeze a new ignored smoke collection entirely
from a completed three-task smoke, verifying that no searches are repeated.
