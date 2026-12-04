# Grounded OS/FOND interface

This opt-in interface is separate from the fixed journal and published ICAPS
definitions. It uses exact integer/rational arithmetic with the same float
interpretation as [positive execution costs](weighted-costs.md). No manuscript
or historical benchmark data is imported into the planner.

## Two measures and canonical closure

Construct a positive-cost `WeightedTask`, then wrap it in
`planner.osfond.OSFONDTask(original, variables)`. Unlike a classical FOND task,
OS/FOND has no original hard goal. `original.goal_reached` is deliberately not
used to stop original execution.

`UtilityVariable.boolean(fact, true_utility, false_utility=0)` represents a
Boolean variable. `UtilityVariable.one_hot(name, {fact: utility, ...})`
represents mutually exclusive fact values. The general constructor accepts
`UtilityValue(name, utility, requires=..., forbids=...)` conditions. Each variable
must have exactly one matching value in every reachable original state.
Conditions that can overlap are rejected; missing coverage fails when reached.
Utilities must be finite and nonnegative. Variables and value names must be
unique. Boolean complements and one-hot exclusions are explicit conditions.

Every compiled action exposes `(execution, loss)` through `action.costs`:

| Kind | Execution | Utility loss | Successors |
|---|---:|---:|---|
| Original | Original positive action cost | 0 | All original outcomes, grouped as before |
| Stop | 0 | 0 | Accounting phase 0, with frozen original facts |
| Account variable v | 0 | maximum(v) minus frozen utility(v) | Next accounting phase |

Accounting has one deterministic action per phase in caller-supplied variable
order. It never changes original facts or returns to original execution. The
hard goal is completion of all accounting phases. Even with no utility
variables, stopping enters a distinct goal state. `terminal_extension` returns
a copied policy with the full unique suffix assigned.

`evaluate_policy(task, strategy)` validates reachable selected actions, checks
closedness/properness and computes exact reachable graph bounds. The vector is
`(Cmin, Cmax, Lmax, Lmin)`, and terminal utility is recovered as
`Umin = M - Lmax`, `Umax = M - Lmin`, where `M` sums variable maxima.
Utility fields on partial policies are bound-derived values, not completed
policy guarantees. Inspect `closed` and `proper` before treating them as results.
`project_policy(strategy)` removes stop and accounting assignments to recover
the original partial policy; absence of an assignment denotes stopping.

The shared `planner.policy_metrics.prefix_bounds` computes exact shortest
prefixes with Dijkstra and longest prefixes on the SCC condensation graph.
A cycle is unbounded in a measure only if its SCC contains a positive edge in
that measure. A zero-cost cycle is bounded; positive-cycle effects propagate to
descendants and leave independent branches unchanged. SCC passes are iterative.
Thus original retry cycles are unbounded in execution cost but cannot repeatedly
accumulate terminal utility loss. Infinity never uses a finite sentinel here.

The original/compiled correspondence extends each terminal original trajectory
with the unique deterministic suffix, preserving original execution cost and
adding exactly `M - utility(original terminal state)` loss. Removing the finite
suffix recovers the original trajectory. Zero-cost original cycles do not arise:
original action costs remain strictly positive. Every proper compiled cycle is
an original cycle, so fairness/properness is preserved by adding/removing the
finite accounting suffix.

Validation commands:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m unittest tests.test_osfond_compilation -v
```

These tests use independent simple-path/cycle and original-terminal-value
oracles, including random graphs and original/compiled policy comparisons.

## Current integration boundary

The interface consumes Boolean fact-set grounded tasks with complete original
outcome grouping. It does not interpret numeric fluents or turn accumulated
costs into logical state. New compilation and query semantics use their own
version identifiers; the journal suite continues to use definition 9.
See the [development plan](osfond-development-plan.md) for subsequent stages.
