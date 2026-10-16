# Bounded non-FrozenLake domain screening — definition 1

Goal: find small two-point fronts in the ten non-FrozenLake ICAPS domains,
without changing a domain's actions, costs or nondeterministic outcomes.
This is exploratory screening, not a final benchmark selection or a full ICAPS
campaign. Domains are copied byte-for-byte from `benchmarks/icaps2025/`;
new problem files stay separate under the run's inputs directory.

`experiment_support.benchmark_generators.domain_tradeoffs` supplies one core
candidate per domain, plus three bounded four-block follow-ups. It uses one
shared domain per domain group and an instances directory. The generator
records problem/domain hashes, scopes and its own source hash. Returned fronts
are not assumptions baked into the generator: the runner computes references.
Some problems deliberately use broader graphs or goals than the historical
instance generators; report their scope rather than call them canonical cases.

The runner first builds original-PDDL reachable graphs using typed action
bindings and the existing independent PDDL interpreter. A favorable-path/minimax
oracle computes exact stationary-policy fronts, merging terminal goals into one
absorbing goal. Limits: five seconds per graph/oracle phase, 2,000 reachable
graph states, 100,000 policy-path nodes and 100,000 candidate action bindings.
Flat types and positive initial atoms are required; unsupported constructs fail.
A bounded-out reference is not an unsolvability result. The core ten cases must
finish this check before planner execution. Initial separate Blocksworld
screening uses forty sampled three-block pairs and twenty four-block pairs,
seed zero, one second per phase, 1,500 states and 10,000 path nodes.

The ten core cases run direct FD/hmax, FD/LM-cut and PRP. The three four-block
follow-ups run only FD/hmax, without claiming an independent exact reference.
Total at most 33 planner jobs, two workers, 30 seconds/invocation and
6,000,000 KB virtual memory/job, seed/hashseed zero. Replay replaces its planner
within the worker and has a separate 120-second bound, same memory limit.
These are single screening observations, not speedup measurements. No other
campaign runs concurrently. Incorrect known BOAND fronts or failed BOAND replay
fail the check; resource failures are recorded. PRP needs proper original-PDDL
replay to count as a solution; weak exports are excluded.

```bash
.venv/bin/python -m experiment_support.benchmark_generators.domain_tradeoffs outputs/domain-screen-candidates
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_domain_screening.run
```

Generated inputs, exact oracle graphs/fronts/witnesses, original action names,
source snapshots, PRP provenance, input hashes, commands, measurements and
replay live under `runs/journal_domain_screening/`. The final check rejects
source, PRP or input changes during execution. Completed fronts on the unknown
four-block cases are planner findings, not independently certified references.
Do not modify the planner while a run is active. Preserve failures and controls.

Runner revision 2 replays BOAND exports through
`analysis.original_pddl_replay_job`: omitted grounded-irrelevant facts do not
have to match the legacy grounder's exact state keys. It interprets exported
positive/complement literals to select an action, then checks its applicability,
all outcomes, goals, properness and costs on full original-PDDL states. The
inactive-truck candidate exposed this difference (`truck-at s` was pruned from
the native export). Its policies matched independent exact costs and passed
original-PDDL replay; no planner bug was demonstrated. Missing/inapplicable
choices or improper regions remain errors.

`--reuse-prior-run PATH` reuses saved executions only after checking original
planner hashes, PRP provenance, input hashes, time limits and expected fronts.
Copied artifacts keep their original requests and record `reused_from`; all
exports are replayed again. Historical failed replay evidence is preserved.
