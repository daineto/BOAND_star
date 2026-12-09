# Experimental adaptive lookahead diagnostics

This user-requested analysis asks whether depth can be chosen cheaply and vary
between heuristic calls. It does not expose a new production heuristic or alter
main/baseline depth two. All adapters use the existing complete AND/OR backups,
separate best/worst-loss bounds and utility-sum cutoff.

## Rules and safety

- `fixed2`, `fixed4`: fresh controls under the same adapter/checkpoint machinery.
- `task-branch`: pick depth once at the initial query from its affordable local
  successor count q; choose the largest d<=4 with 1+q+...+q^d<=128.
- `call-branch`: recompute that inexpensive choice at each new state/budget pair.
- `call-quota`: start with the completed depth-zero result, attempt depths 1–4,
  stopping after approximately 256 new lookahead cache misses in the call.
- `call-quota32`: the same iterative rule with a tighter quota of 32.

The quota is a bound on new lookahead work, not wall time, all operation costs or
cache hits. It does not bound atomic relaxed cutoff evaluation. A global deadline
still interrupts search. If a local quota interrupts a deeper backup, return the
last **completed root bound**, never a partial action/outcome aggregation.
Completed descendant cache entries remain valid; interrupted calls are not cached.

Any completed finite-depth pair is admissible and goal-aware. Selecting different
completed depths by state, remaining budget, local branching or available cached
work preserves those properties. This policy-enumeration search requires
admissibility and exact complete-policy keys, not heuristic consistency; varying
depth does not change policy stationarity or the robust-budget semantics. Best
and worst loss retain their distinct outcome backups and policy-level consumers.

Task-local estimate caches are bounded to 65,536 entries, keyed by state and
remaining budget; model lookahead caches additionally key depth. Adaptive choices
are cached as a pair. Selected-depth counts refer to cache-miss evaluations,
not repeated cached calls. Work-quota statistics and aborted deeper attempts are
recorded alongside timings and standard cache counters.

## Experiments

Definition 1 (`a487280`) compared fixed2/fixed4, task/call branching and quota256:
same eight explicit diagnostic queries as the fixed-depth study, three repeats,
120 jobs. Definition 2 (`8994a7e`) compared fresh fixed2/fixed4 against quota32:
72 jobs, same cases/repeats. Definition 3 adds the optional five-repeat Truck
p8/B6 boundary check (15 jobs) after quota32's result proved close to the deadline.
These are exploratory follow-ups, not post-hoc changes to the paper selection.

The current standard invocation reproduces the tighter-quota comparison, with
three configurations. The boundary check is explicitly separate:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_adaptive_depth_study --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_adaptive_depth_study --smoke
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_adaptive_depth_study
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_adaptive_depth_study --boundary-check
```

Four workers, 6,000,000 KB/job, fifteen seconds externally and **ten cooperative
whole-job seconds**, including preprocessing and policy checkpoints. These limits
differ from the original fixed-depth diagnostic CLI's ten search-only seconds;
use the fresh controls within each adaptive study for fair comparisons. All
runs use PYTHONHASHSEED=0. Smoke uses Blocksworld p1 and Miner p1, one repeat,
and requires every query complete within the 60-second suite deadline.

Adapters are injected only inside each experimental worker process, using the
existing search model factory and record serializer. Production files are not
edited. Results declare their experimental rule and rule version; `lookahead_depth`
is the configured maximum for adaptive rules, not a claim that every call used
that depth. The runner checks source/input/backend/package identity, replays all
saved policies and requires agreement on completed fronts/representatives and
compatibility of partial results. Repetition IDs appear in comparison metadata;
`original_instance` always preserves the actual frozen task identity.

Raw results: `runs/osfond_adaptive_depth_study/<run-id>/`. Exports and logs:
`outputs/osfond-adaptive-depth-study/`. Every repetition and per-model selected
depth distribution is retained in the report. The shared CSV contains standard
metrics; additional adaptive details are in raw `adaptive_statistics`.

The [study report](../../docs/studies/planner/osfond-adaptive-depth.md) distinguishes
safe scheduling from demonstrated efficiency. A useful deeper bound can appear
only after a plateau, so stopping merely because depth d did not improve the
root value is not a reliable selector. None of these diagnostics automatically
changes the fixed main or repeated baseline configurations.
