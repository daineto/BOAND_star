# Positive execution costs, interface version 1

`planner.costs.WeightedTask` and `planner.search.search_grounded` support finite,
strictly positive costs on grounded Boolean STRIPS tasks. Each original grounded
nondeterministic action has one cost shared by all its outcomes. The wrapper
delegates transitions and goal tests and preserves fact-set state identity.
Names use the existing `_detdup_<number>` grouping convention, including any
grounded arguments. Supply exactly the set of grouped names in `task.operators`;
missing assignments, extra assignments and per-outcome assignments fail.

```python
from pyperplan.task import Operator, Task
from planner.costs import WeightedTask
from planner.search import search_grounded

base = Task('retry', {'(s)', '(g)'}, frozenset({'(s)'}), frozenset({'(g)'}), [
    Operator('(retry_detdup_0)', {'(s)'}, set(), set()),
    Operator('(retry_detdup_1)', {'(s)'}, {'(g)'}, {'(s)'}),
    Operator('(safe)', {'(s)'}, {'(g)'}, {'(s)'}),
])
task = WeightedTask(base, {'(retry)': 0.5, '(safe)': 2})
policies = search_grounded(task, 'outputs/weighted-example')
```

Run with the repository's `.venv/bin/python`. This example returns Pareto cost
pairs `(1/2, inf)` and `(2, 2)`. The retry policy is proper under the planner's
existing fair strong-cyclic semantics: all states can reach a goal, although
finite execution lengths have no uniform upper bound.

## Numerical contract

Costs accept Python `int`, finite `float` and `fractions.Fraction`, excluding
`bool`. Zero, negative values, NaN, infinity, strings and other numeric classes
are rejected. Prefer `Fraction(1, 10)` for exact decimal intent: `0.1` denotes
the exact binary rational represented by that float, rather than `1/10`.
Normalization copies assignments into a read-only mapping.

Finite sums and comparisons use arbitrary-precision integers and rationals;
they do not round or overflow to infinity. Memory exhaustion and Python's
integer-to-string digit limit can raise errors for very large inputs. These
errors are not interpreted as unbounded costs or unsolvability.

Weighted policies use `math.inf` for unbounded worst prefix costs. Every finite
number, including `999999` and larger values, retains its numerical meaning.
Best costs are minimum root-to-state execution costs. Worst costs are the
supremum of root-to-state prefix costs: a reachable positive cycle makes itself
and its reachable descendants unbounded; independent branches can stay finite.
Closed proper-policy costs take the minimum best and maximum worst goal costs.
The initially satisfied goal returns the empty policy with costs `(0, 0)`.

## Search and evaluation

Best prefixes use Dijkstra's algorithm. A topological traversal computes maximum
prefixes in the acyclic region; its residue contains exactly the reachable
cycles and their descendants. Incremental extension directly adds an action's
cost only when every outcome is a previously unseen state. If any outcome
touches an existing state, recompute the full reachable graph. This conservative
rule includes dominated merges, self-loops, cycle creation, cycle descendants
and edges to the root. Copied policy bounds isolate siblings.

`search_grounded` defaults to classical guidance `blind`, policy estimators
`Blind`/`Blind`, size estimate `Zero`, selector `bounds`, and metric `bw`.
The classical estimate is identically zero, including at dead ends: no hmax,
LM-cut, unit-cost heuristic or unit-based infinite-h certificate is consulted.
Deadlocks are excluded by structural escape checks and closed-policy properness.
This is complete stationary-policy search on the supplied finite task, rather
than an informed weighted backend.

Both `bw` and `wb` enumerate cost Pareto pairs. Scalar `b` and `w` optimize their
selected component and may return any tied representative. Existing selectors
remain available. `MinSum`/`SumMin` and `MaxSum` can be used with the same zero
classical estimate; they then have blind cost bounds. `Delta` size guidance is
rejected because action execution cost and policy decision count are different
units. Joint-bound evaluation also uses the policy's infinity representation.

An infinite worst bound in a cyclic weighted policy remains eligible for the
queue. It is not a classical dead-end certificate. No-solution initialization
uses the existing `(inf, inf)` threshold in queue coordinates; a cyclic policy
has a finite best component and therefore remains eligible in both bi-objective
orders. The scalar queues likewise admit an unbounded incumbent if no finite
worst-cost solution exists.

## Artifacts and compatibility

Weighted search uses the existing policy text and eight-column statistics
layout. Best/worst columns encode integers, `numerator/denominator`, or `inf`;
the final `-1` row still marks completion. `analysis.results.read_stats` reads
these values exactly. `analysis.validate_policies.validate_policy` independently
replays outcomes with weighted edges and reports weighted costs when given the
same `WeightedTask`. It also accepts a parsed emitted policy.

The `<name>.backend.json` sidecar records `positive-execution-v1`, exact-rational
encoding, `inf`, and every grouped action's normalized cost. Keep this sidecar
with the statistics: `999999` is finite in weighted output. Historical
campaign-specific plots and result comparisons are designed for unit costs and
are not a weighted scientific evaluation interface.

Journal definition 9 and its frozen expectations retain the existing unit-cost
configuration and `999999` cycle marker. ICAPS definitions and published
archives retain their existing formats. `Policy.cycle_cost` makes the explicit
weighted representation task-local; weighted code never treats the historical
marker as infinity. This is a separately versioned, opt-in execution-cost
interface, not a revision of journal benchmark costs or objectives. Mathematical
weighted/unit equivalence uses infinity for cyclic weighted results and the
historical marker for legacy results.

## Scope and limitations

- Weighted input must be an unweighted, non-native, Boolean grounded task.
  The caller supplies complete original-action outcome groups, as in the
  existing all-outcome grounders. Informed/native weighted search fails
  explicitly, including direct attempts to encode a `WeightedTask` as unit SAS.
- PDDL action-cost metrics, functions and numeric effects are rejected by the
  public file-based search before determinization can discard them. There is
  no weighted PDDL parser in this version. Standalone CLI defaults stay unit-cost.
- Grounded-task construction and its preprocessing are the caller's
  responsibility. Its search sidecar reports zero for file-based grounding
  time; time it separately if needed.
- Zero-cost bookkeeping, utility compilation, budget queries, numeric fluents
  and new informed heuristics are outside this interface.

See the [implementation and validation record](studies/planner/positive-execution-costs.md)
and `tests/test_weighted_costs.py` for independent path and policy oracles.
