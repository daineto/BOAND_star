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

## Finite robust-budget queries

```python
from planner.osfond import RobustQuery, search

result = search(task, RobustQuery(10, utilities=('umin', 'umax')),
                max_expansions=100000, timeout=30)
if result.complete:
    for solution in result.answers:
        e = solution.evaluation
        print(e.c_min, e.c_max, e.u_min, e.u_max)
```

`task` is an `OSFONDTask`. Query version `robust-utility-v1` supports finite,
nonnegative robust `Cmax` budgets and objectives `('umin',)`, `('umax',)`, or
`('umin', 'umax')`. Optimistic cost budgets and infinite budgets fail explicitly.
The original task may already satisfy its classical goal; this still permits
further OS/FOND execution. Budget zero permits stopping with zero execution cost.

The search space consists of partial stationary policies. It expands one pending
original state and assigns either a complete original outcome group or the
canonical terminal suffix. Logical states are independent of accumulated cost.
Every extension recomputes exact execution/loss prefixes. A finite robust budget
prunes any partial policy whose maximum execution prefix exceeds the budget;
positive original cycles therefore cannot survive this query type.

Blind loss bounds are the minimum/maximum accumulated losses on outgoing
states. Original pending states contribute zero future loss, while completed
terminal branches contribute exact losses. Execution bounds are unconditional
minimum outgoing prefixes and maximum reachable prefixes. All components lower
bound every completion and are exact on closed proper policies. Nonnegative
costs ensure a proper policy's maximum prefix equals its maximum goal cost.

The four-dimensional minimization queue keys are:

| Query | Key |
|---|---|
| Umin, Umax | Lmax, Lmin, Cmax, Cmin |
| Umin | Lmax, Cmax, Cmin, Lmin |
| Umax | Lmin, Cmax, Cmin, Lmax |

Completed answers weakly dominating a partial policy's projected loss bounds
prune it. Full-key tie-breaking selects a four-dimensionally nondominated
representative for every nondominated selected utility vector. An answer with
better selected loss, or equal selected loss and a strictly better full key,
must have prefixes with keys no greater than its solution key, so it is explored
before a worse representative can be accepted. This uses admissible bounds and
exact solution keys; it does not depend on a conditioned execution-cost estimate.

`result.complete` is essential: a timeout or expansion cap yields an explicit
incomplete result, with only any valid incumbents already found. It does not
establish complete query coverage. Counters separate expansions, generations,
budget/dominance pruning and queue size. This initial implementation favors
exactness and reproducibility over scalability and has no performance claim.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m unittest tests.test_osfond_search -v
```

The tests exhaustively enumerate all original stationary decision maps on small
tasks, independently evaluate original trajectory costs and terminal utilities,
and check both projected query coverage and full-vector nondominance. They
include the archived cheap-versus-expensive representative counterexample,
budget boundaries, shared states with unequal incoming costs and cycle pruning.
