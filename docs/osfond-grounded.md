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

## Repeated constrained baseline

`repeated_constrained_search` is an alternative exact algorithm for the same
joint utility-frontier query, with identifier `repeated-constrained-v1`:

```python
from planner.osfond import RobustQuery, repeated_constrained_search

result = repeated_constrained_search(task, RobustQuery(10),
                                     heuristic='utility-sum', timeout=30)
```

It solves a sequence of constrained scalar subproblems. Each minimizes worst
loss Lmax, breaking ties by Lmin, Cmax and Cmin. After a certified optimum with
best loss e, the next solve requires **Lmin < e**, equivalently strictly better
optimistic utility. This exact strict comparison handles rational utilities
without an epsilon step. A final solve proving no feasible policy under the
threshold establishes frontier completion. It is not weighted-sum optimization
and can recover unsupported intermediate Pareto points.

The scalar worker shares the existing stationary-policy engine, compilation,
budget tests, estimates and full-dimensional representative guarantee. It
prunes when the best-loss lower bound is at least the strict threshold, and
stops at the first proper solution removed from OPEN. It does not first compute
a joint frontier and then extract an endpoint. This is a matched shared-engine
baseline, not a separately validated external AND* planner. The additional
lexicographic criteria are explicit tie-breakers for each scalar objective.

Every round restarts OPEN and policy search. Grounding, task successor caches
and budget-sensitive heuristic caches are shared across rounds. The estimates
are independent of the tightening loss threshold, so that reuse is safe. Timeout
and expansion caps apply to the **whole sequence**. Interrupted enumeration
returns only earlier certified points, with `complete=False`; even finding all
points without completing the final infeasibility solve does not certify
coverage. Only joint `('umin','umax')` queries are accepted.

The result records `algorithm`, aggregate counters and a `rounds` list containing
strict thresholds, optimal/infeasible/incomplete status, exact objective vectors,
per-round times/work and cumulative cache snapshots. `elapsed_seconds` in each
round measures from the start of enumeration, including heuristic setup; the
first optimal round gives time to the first certified frontier point. Aggregate
maximum open size is the maximum across sequential rounds, not their sum.
Shared caches' final statistics are reported once in `heuristic_cache`; summing
their cumulative round snapshots would double count. The final infeasible round
means no further frontier point exists, not that the original OS/FOND task is
unsolvable. The original joint algorithm is identified as `joint-frontier-v1`
and remains the default.

CLI selection is `--algorithm repeated --utilities both`; it accepts the same
heuristic and grounder flags. A matched analytical comparison is available via:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --repeated-baseline
```

See the [baseline specification and validation](studies/planner/osfond-repeated-baseline.md).

## Published bound-sensitive hmax

Select `search(task, query, heuristic='hmax')`. Model version
`katz-keyder-hmax-v1` implements Katz and Keyder's published budget-filtered
achiever recurrence. It is not the archived conditioned-Cmax estimator.
[Primary source, section “Bound-Sensitive hmax,” Theorem 2](https://ctpelok77.github.io/papers/aaai2022b.pdf).

The model uses loss as primary cost and execution as secondary cost. First
compute ordinary secondary-cost hmax fact estimates. An action is eligible as
an achiever only when its own secondary cost plus the maximum secondary
precondition estimate fits the remaining budget. Compute primary-cost hmax over
these eligible achievers, using minimum over achievers and maximum over
preconditions/goals. Nonnegative costs, including zero components, reach a
fixed point. No sum of per-variable utility bounds replaces this recurrence.

The compiled relaxation uses all original deterministic outcomes, dual rails
for Boolean conditions, a stop marker, and independent utility-accounting
goals. It removes bookkeeping order from the heuristic model while real search
retains the canonical accounting order. This is a delete relaxation of the
implemented compilation. In particular two unreachable unit-utility soft goals
give hmax loss 1 although their exact combined loss is 2. Canonical accounting
would otherwise introduce a sequential additive chain into that example.

For a pending state s, the available capacity is `B - g_execution_max(s)`.
Every suffix of a robust stationary completion must fit this capacity after
every incoming history. Positive original cycles are already infeasible under
a finite robust budget. A real feasible suffix therefore has no action filtered
out by its admissible secondary estimate, and its loss is at least the relaxed
primary hmax estimate. Removing accounting order only enlarges the relaxation.
This establishes a lower bound on each real suffix loss, rather than assuming
the deterministic theorem establishes all FOND queue dimensions automatically.

Combine these state estimates with minimum/maximum accumulated losses on the
outgoing frontier using MinSum/MaxSum. The minimum combination lower-bounds the
best terminal loss; the maximum combination lower-bounds the worst loss because
every outgoing state must be handled. Completed goals contribute estimate zero,
so both are exact on solutions. Execution bounds stay unconditional. Cache keys
include logical state and remaining capacity. Tests check all four partial bounds
against known robust completions, exact query fronts, and full-vector
nondominance independently of compiled loss evaluation.

## Independent utility sum and AND/OR lookahead

The opt-in variants use their own names and versions; neither changes the Katz
recurrence or enables the archived utility-conditioned execution-cost estimate.

| `heuristic` | Version | Suffix estimates |
|---|---|---|
| `blind` (default) | `blind-v1` | Zero future loss |
| `hmax` | `katz-keyder-hmax-v1` | Published max aggregation, same estimate for both loss criteria |
| `utility-sum` | `independent-utility-sum-v1` | Sum independent terminal-variable loss bounds, same estimate for both criteria |
| `andor` | `andor-utility-loss-v1` | Separate worst/best loss backups, with utility-sum at the cutoff |

`utility-sum` uses execution-cost hmax to upper-bound each variable's independently
reachable utility under the remaining budget, then sums maximum-minus-upper-bound
losses. It is at least as strong as our current Katz model because the compiled
losses occur on independent accounting goals. This does not claim that summing
arbitrary hmax achievement distances is admissible.

`andor` minimizes over stopping and affordable original actions. It maximizes over
outcomes for worst loss, minimizes over outcomes for best loss, and evaluates
every action/outcome at each visited node. A depth cutoff substitutes admissible
utility-sum estimates for further expansion. Depth zero equals utility-sum;
larger depths cannot weaken the estimates. The lookahead relaxes stationary
decisions by allowing history/budget-dependent choices, so its values remain
lower bounds rather than feasibility certificates. Frozen accounting suffixes
are evaluated exactly by both new variants.

```python
result = search(task, RobustQuery(10), heuristic='utility-sum', timeout=30)
result = search(task, RobustQuery(10), heuristic='andor',
                lookahead_depth=2, timeout=30)
print(result.heuristic_cache)
```

The standalone fixed `andor` heuristic defaults to depth 2. Depth must be a
nonnegative integer. The production `andor-adaptive` heuristic selects completed
depths per state/budget call with cap 6 and quota 256; it accepts no other cap.
Use `search(task, RobustQuery(10), heuristic='andor-adaptive')`.
Main/repeated campaign launchers retain fixed depth 2 by default. The main
`--adaptive` option runs only the adaptive supplement
([supplement instructions](../campaigns/osfond_main/SUPPLEMENTS.md)); standalone
defaults remain unchanged. Passing `lookahead_depth` to a non-AND/OR heuristic fails. Prefer shallow
depths: the implementation uses recursive lookahead, and large depths can exhaust
resources. The search deadline is checked between lookahead nodes and actions.
An interrupted evaluation is not cached; the query returns `complete=False`
with any previously found incumbents. Fixed-point cutoff evaluations are atomic
between these checks, so the CLI deadline is cooperative; the campaign runner
additionally enforces its whole-process limit.

The generalized policy-bound callback is
`estimate_losses(state, remaining_budget) -> LossBounds(worst, best)`.
`policy_bounds(evaluation, query, estimate_losses)` feeds the worst estimate to
MaxSum with maximum loss prefixes, and the best estimate to MinSum with minimum
loss prefixes. It uses `B - maximum_execution_prefix(state)` for both. Execution
bounds, query keys, policy semantics and dominance rules are unchanged. Katz and
utility-sum adapt their scalar `evaluate` values via `.estimate`, returning the
same value twice. Custom scalar callbacks must make this adaptation explicitly.
The interface identifier is `separate-suffix-loss-v1`.

Each search owns a single model. Bounded LRU caches retain up to 65,536 entries
per cache: state/budget for Katz or utility-sum; state/budget/depth for every
intermediate AND/OR result, plus a separate cached utility-sum cutoff. Different
partial policies and later lookahead calls reuse these entries within a query.
`result.heuristic_cache` reports hits, misses, limits and retained entries; CLI
JSON also records these statistics and the effective depth. Stronger bounds are
not a runtime improvement claim. See the
[arguments and oracle study](studies/planner/osfond-heuristic-candidates.md)
and [integration validation](studies/planner/osfond-heuristic-integration.md).

## Restricted PDDL adapter and command line

```bash
PYTHONHASHSEED=0 .venv/bin/python -m planner.osfond DOMAIN.pddl PROBLEM.pddl \
  --heuristic hmax --grounder downward-direct --utilities both \
  --output outputs/osfond-answer.json
```

For the new variants, use `--heuristic utility-sum`, or
`--heuristic andor --lookahead-depth 2`, with a fresh output path.

Use a fresh output file. Optional `--budget` overrides `:bound`, including exact
fractions. The problem extension has this form:

```lisp
(:utility (= (delivered parcel1) 10) (= (not (damaged parcel1)) 3))
(:bound 7.5)
```

Adapter `osfond-pddl-v1` supports typed Boolean STRIPS with conjunctive positive
or negative preconditions, nondeterministic outcomes and constant increments
of scalar `(total-cost)`. All outcomes of a lifted action must have the same
finite positive total increment. Common outer increments and equal increments
inside outcomes are supported. If any cost syntax is present, all original
actions require a positive cost; missing, zero, negative, outcome-dependent or
state-dependent costs fail. Plain PDDL without any cost syntax explicitly uses
the unit-cost convention. Decimal/scientific literals and fraction tokens are
read exactly as rationals.

Utility annotations must refer to declared ground atoms. Positive/negative
annotations for the same atom define its two Boolean utilities, with omitted
values zero. Different atoms are different Boolean utility variables; the
adapter does not infer a finite-domain grouping from one-hot predicates.
Programmatic `UtilityVariable.one_hot` remains available for explicitly grouped
models. The semantics and heuristic strength of this encoding must be recorded
in a future scientific campaign.

Original hard goals must be absent or empty; nonempty goals are rejected rather
than silently ignored. General numeric fluents, cost conditions, nonzero initial
accumulated cost, derived predicates, quantified/conditional effects, disjunction
and logical equality are unsupported. The original source files are never
modified. Stripped Boolean grounding happens in a temporary directory, using
Pyperplan without relevance pruning or the pinned direct-FD grounder before SAS
pruning. True original static facts are restored, including those mentioned only
by utilities. The pinned PDDL frontend's empty-conjunction ambiguity is handled
with a fresh immutable true identity atom for its parser-only goal/no-ops. It
does not change original utility or action choices.

`downward-direct` selects the native dependency's grounder; the new bound-sensitive
heuristic is evaluated by the exact Python implementation. It does not invoke
the native unit hmax or LM-cut. Build the pinned dependency first using the
backend guide. The loader temporarily changes cwd because existing grounding
helpers emit auxiliary files; use separate processes for concurrent loads.

CLI jobs cap virtual memory at 6,000,000 KB. `--timeout` (default 30 seconds)
limits search, excluding preprocessing; an external runner must bound the entire
job. `--max-expansions` can impose an additional search cap. Complete results
exit 0; explicit incomplete results exit 2. Output records exact cost/utility
strings, query/compilation/heuristic versions, raw-input byte hashes, separate
preprocessing/setup/bound-evaluation timings and original policies. Every answer
is independently replayed against original grounded transitions and terminal
utilities before output. Replay does not use compiled loss costs or the shared
prefix evaluator. A valid incumbent in an incomplete run does not establish a
complete frontier.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m unittest \
  tests.test_osfond_hmax tests.test_osfond_parsing -v
```

This is a validated small-task implementation, not evidence that the archived
manuscript benchmarks all fit this parser subset or that their old tables are
reproduced. Native heuristic acceleration and larger-scale evaluation remain
future work.

## Reproducible validation example

The [analytical campaign](../campaigns/osfond_icaps2027/README.md) freezes four
inputs with exact joint/scalar query expectations. For one joint query:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m planner.osfond \
  benchmarks/osfond/validation_v1/domain.pddl \
  benchmarks/osfond/validation_v1/instances/budget2.pddl \
  --heuristic hmax --grounder downward-direct \
  --output outputs/osfond-budget2.json
```

Its terminal utility pairs are `(13,103)` and `(53,53)`, including the static
bonus. To execute all 24 validation jobs with external job/suite limits:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke
```

Run the OS/FOND and journal campaigns separately. See the
[development validation record](studies/planner/osfond-development.md) for all
milestones, independent-oracle coverage, failed sandbox attempts and final gates.
