# OS/FOND utility-bound candidates

4 December 2026. Parent `cea0b916b5328c6677c8177b02390e128b1b48d6` on
`codex/osfond-positive-costs`. The user requested exploration of the archived
per-variable utility bound and bounded AND/OR lookahead. Both ideas can strengthen
the implemented Katz–Keyder hmax within the finite robust-budget scope. This
study provides exact-arithmetic diagnostic implementations and admissibility
arguments, not production integration or performance measurements.

Subsequent status: the user then authorized production integration. The
[integration record](osfond-heuristic-integration.md) documents that later work.
The analysis command now delegates to the shared production implementations;
this section's measurements and description of the original diagnostic commit
remain historical evidence.

The production planner, queue, campaign versions, frozen inputs and archived
extBOAND code are unchanged. The candidates are in
[`analysis/osfond_heuristic_candidates.py`](../../../analysis/osfond_heuristic_candidates.py)
and have no production imports or CLI selectors. These are reimplementations
against current task semantics; the results do not certify every detail of the
archived implementation.

## Independent per-variable utility bounds

Let variable i have maximum utility Mi. Use execution-cost hmax on the current
all-outcome dual-rail relaxation. For each value v, define di(v) as the maximum
hmax distance of its required positive/negative literals. For remaining robust
capacity b, set

```
Ui_upper(s,b) = max { utility_i(v) : di(v) <= b }
Hsum(s,b) = sum_i [Mi - Ui_upper(s,b)]
```

Stopping is always available, so the current value is in the candidate set.
Every terminal value reached by a real suffix of execution cost at most b has
all its condition literals reachable at relaxed distance at most b. Consequently
Ui_upper bounds that terminal variable's utility from above. Summing these
bounds gives an upper bound on total utility, even when the independently chosen
values cannot coexist. Equivalently, Hsum lower-bounds the loss of **every**
feasible terminal trajectory, so it is suitable for both best and worst loss.

This sum does not assume additive action achievement costs. It sums distinct
terminal loss components that the actual compilation also sums. That is why the
usual danger of summing hmax goal distances does not apply here.

In the current heuristic compilation, all original actions have zero loss,
stop has zero loss and each independent accounting action incurs exactly one
variable's loss. Values with di(v) <= b have relaxed achiever witnesses whose
execution labels fit b; those witnesses survive Katz's achiever filter. Its
primary-cost recurrence therefore computes the **maximum** of these independent
minimum losses, whereas Hsum takes their sum. Nonnegative losses imply
`Hsum >= H_Katz` in this compilation. This is specific to this terminal-loss
structure, not a dominance claim about arbitrary two-cost planning tasks.

Example: two unreachable soft goals, each worth one, yield Katz loss 1,
Hsum loss 2 and exact loss 2. A frozen accounting suffix is evaluated exactly,
including only variables that have not yet been charged. No utility variables
gives zero loss.

## Bounded AND/OR lookahead

Use Hsum as the depth-zero cutoff. Let D(s) be the exact loss of stopping now.
For affordable original actions a, with successors Succ(s,a), define two
different recurrences:

```
W0(s,b) = E0(s,b) = Hsum(s,b)
Wd(s,b) = max(Hsum(s,b), min(D(s), min_a max_t W[d-1](t,b-c(a))))
Ed(s,b) = max(Hsum(s,b), min(D(s), min_a min_t E[d-1](t,b-c(a))))
```

Here W is a lower bound on worst terminal loss; E is a lower bound on best
terminal loss. If no action is affordable, the inner choice is just stopping.
The accounting phase has an exact frozen suffix, so it needs no lookahead.

Admissibility follows by induction on depth. Every feasible stationary
completion either stops or selects an affordable action. Apply the induction
hypothesis to every outcome's continuation, then use maximum for worst loss
and minimum for best loss. Minimizing over available actions can only lower
the bound. Taking maximum with the independently admissible Hsum is safe.
The backup is monotone, so increasing depth cannot weaken either bound.

The relaxed lookahead may choose differently after different histories or with
different residual budgets at the same state. This enlarges the policy class
relative to stationary search, which preserves lower bounds. It can remain
optimistic about stationary feasibility, especially around retry cycles.
Cache keys include state, exact residual budget and depth. Depth is explicit,
not an archived task-dependent default. Depths 0 through 3 were compared.

Two strict examples are tested:

- An action leads to utility 0 or 100, with initial utility 0 and budget 1.
  Katz and Hsum give loss 0. Depth-one lookahead gives **W=100, E=0**.
  Reusing W as the best-loss estimate would overestimate and is invalid.
- Two unit-utility goals require consuming the same one-use resource. Delete
  relaxation treats both as available, so Katz and Hsum give zero. After one
  actual action, lookahead sees that the resource is gone and gives loss 1
  for both metrics, matching the exact answer.

For a partial stationary policy, use residual capacity
`B - maximum_execution_prefix(s)`. Combine W with maximum loss prefixes for
the worst-loss dimension, and E with minimum loss prefixes for the best-loss
dimension. Goals contribute zero. This supplies lower bounds in the same
four-dimensional order `(Cmin,Cmax,Lmax,Lmin)`, with unconditional execution
bounds retained. The diagnostic adapter tests this construction against known
robust completions. A single shared suffix callback, as currently used for
Katz's per-trajectory estimate, must not receive W for both dimensions.

## Bounded oracle study

Reproduce the study using a fresh output path:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.osfond_heuristic_candidates \
  --tasks 400 --seed 2910 \
  --output outputs/osfond-heuristic-candidates/study-seed2910.json
.venv/bin/python -m unittest tests.test_osfond_compilation \
  tests.test_osfond_hmax tests.test_osfond_search \
  tests.test_osfond_heuristic_candidates -v
```

The generator creates four original one-hot states, two actions/state, one or
two outcomes/action, positive half-integer execution costs and four additive
Boolean utility variables with nonnegative integer values for both truth
values. Costs, outcomes and utilities are fixed by seed. The budgets are
0, 1/2, 1, 2 and 4. Every one of the 81 stationary decision maps is independently
replayed through original operators and terminal utility, without compiled
loss costs or either candidate recurrence. Unreachable choices can give
duplicate policies; these counts are checks, not unique solution counts.

| Check | Result |
|---|---:|
| Generated tasks | 400 |
| Stationary maps examined | 32,400 |
| Improper maps excluded | 10,049 |
| Task/budget cases | 2,000 |
| Feasible map/budget checks, each against depths 0–3 | 59,564 |
| Hsum strictly stronger than Katz | 653 / 2,000 |
| Depth 1 / 2 / 3 W strictly stronger than Hsum | 493 / 674 / 738 |
| Depth 1 / 2 / 3 E strictly stronger than Hsum | 249 / 384 / 458 |
| Depth 3 W strictly greater than E | 512 / 2,000 |
| Admissibility, dominance or depth-monotonicity violations | 0 |
| Relevant unit tests | 41 passed |

The tests also cover rational thresholds, exact frozen suffixes, deleted
resources, nondeterministic outcome differences, retry cycles, sampled partial
policies, and equality of policy bounds on completed policies. Existing tests
continue to cover current Katz search fronts and representatives. Raw study
data and source/test provenance are under `outputs/osfond-heuristic-candidates/`.

This is a small-task oracle study, not a full campaign. It uses one process and
has no planner timing, memory, node-count or coverage improvement claims. No
planner/execution code changed, so the journal smoke was not rerun. No historical
run, frozen manifest or expected cost was edited. The diagnostic is not imported
by production, so no search optimization is retained without timing evaluation.

## Recommended next step

Hsum is the first integration candidate: it is at least as strong as our current
Katz estimate and requires the same type of relaxed execution-cost computation.
Keep its own name/version; stronger guidance is not the cited Katz recurrence.
AND/OR lookahead is a separate candidate with a configurable depth and separate
best/worst suffix estimates. Its gain must justify generating actual successors,
recursive evaluation and state/budget/depth caching. A depth-three bound can be
stronger without making search faster.

Before enabling either in production, run before/after journal and OS/FOND smoke,
validate full query fronts and nondominated representatives with exact oracles,
and version the opt-in configurations. Evaluate each candidate separately using
fixed inputs and repeated matched measurements under the repository performance
protocol; existing journal baselines are not OS/FOND heuristic baselines. Do not
restore the archived utility-conditioned execution-cost queue estimate.
