# OS/FOND development plan

This plan follows the supplied `REMOTE_DEVELOPMENT_HANDOFF.md` and the user's
subsequent instructions. The preserved handoff and evidence remain unchanged.

1. **Positive execution costs — implemented.** Exact positive weighted grounded
   tasks and blind search, with independent validation. See the
   [interface](weighted-costs.md) and
   [validation record](studies/planner/positive-execution-costs.md).
2. **Two measures and terminal closure — implemented.** Separate execution-cost
   and utility-loss measures, nonnegative compiled components and canonical
   terminal bookkeeping. See the [grounded interface](osfond-grounded.md) for
   the original/compiled correspondence and independent validation.
3. **Robust-budget queries with blind guidance — implemented.** Finite Cmax
   budgets, query-specific four-dimensional ordering and blind utility-frontier
   search. Retains original-action outcome groups and stationary decisions at
   shared logical states; exhaustive original-policy oracles validate coverage
   and four-dimensional representatives.
4. **Published bound-sensitive hmax and informed integration — implemented for
   the documented grounded/PDDL subset.** The Katz–Keyder recurrence below,
   robust policy-bound integration, restricted constant-cost PDDL parsing and
   Pyperplan/pinned direct-FD grounding are available. General numeric PDDL and
   native C++ evaluation of the new heuristic remain unsupported.
5. **Scientific evaluation — validation scaffold implemented; full study pending.**
   `osfond_icaps2027` definition 1 supplies four analytical inputs and 24 smoke
   jobs, with joint and matched shared-engine scalar queries under both guidance
   modes. It defines no full paper selection or full run. An independent AND*
   baseline, larger supported-input protocol and refreshed manuscript experiments
   still require specification/review and explicit full-run authorization.
6. **Additional utility guidance — implemented as opt-in variants.** The
   user-requested independent utility sum and bounded AND/OR lookahead use a
   generalized separate best/worst suffix-loss interface to MinSum/MaxSum.
   `osfond_icaps2027` definition 2 adds these variants to the same analytical
   inputs, preserving definition 1's default smoke and all expected costs.
   See the [integration record](studies/planner/osfond-heuristic-integration.md).
7. **Repeated constrained baseline — implemented for joint robust queries.**
   Sequential lexicographic scalar optimization with strict best-loss thresholds,
   shared heuristic caches and total resource limits. Definition 3 provides a
   matched analytical smoke under all four heuristics. See the
   [baseline record](studies/planner/osfond-repeated-baseline.md). This is a
   shared-engine baseline; external AND* and full paper evaluation remain pending.

## Stage 4: the intended hmax variant

The requested variant is **bound-sensitive hmax** from Michael Katz and Emil
Keyder, *A\* Search and Bound-Sensitive Heuristics for Oversubscription Planning*,
AAAI 2022, pp. 9813–9820, section “Bound-Sensitive hmax,” Theorem 2.
[Primary source](https://ctpelok77.github.io/papers/aaai2022b.pdf).

On the compiled multiple-cost task, compute primary-cost hmax using only
achievers whose secondary-cost hmax estimate, including the action's own cost,
fits the remaining bound. Aggregate goal estimates by maximum. For the OS/FOND
compilation, primary cost is utility loss and secondary cost is execution cost.

This replaces the plan to adapt the archive's utility-conditioned Cmax estimate.
Do not port that estimate or treat the archive's per-variable utility sum as an
implementation of the cited recurrence. Execution-cost queue bounds need their
own admissibility justification; the published loss estimator does not by itself
provide a utility-conditioned Cmax estimate.

Implementation and validation requirements:

- Start from a transparent deterministic reference of the published recurrence
  on the compiled task, including zero-cost accounting and fixed-point handling.
- Define the nondeterministic relaxation and justify how each resulting state
  estimate contributes to the requested policy/query bounds. The deterministic
  theorem alone does not establish correctness of all four FOND queue dimensions.
- Define remaining-budget semantics at shared states with unequal prefix costs;
  verify the interaction with robust feasibility and canonical terminal closure.
  Include the relevant remaining bounds in heuristic cache keys.
- Compare against independent exact small-task solutions across budgets,
  including equality at the bound, unreachable achievements, multiple utility
  variables, nondeterministic outcomes and merged states.
- Preserve the archive's dominated-representative example as a regression test.
  Also retain the two unreachable unit-utility soft goals: the published compiled
  hmax reference yields loss 1, whereas the archived utility sum yields 2. This
  distinguishes the definitions; it does not by itself prove the archive's
  utility-loss estimate inadmissible.

The bounded AND/OR extension was subsequently explored and implemented at the
user's explicit request. Its cutoff and separate best/worst backups have their
own specification and validation; they are not the published Katz recurrence.
No full campaign or performance claim follows from this integration.

## Benchmark reconstruction pilot

The original-task [reference stage](studies/planner/osfond-reference-pilot.md)
is complete. Following review, the user authorized the Katz-style
[construction calibration](studies/planner/osfond-construction-pilot.md), retaining
the 28 fixed tasks, explicit normalization controls and a limited utility
sensitivity subset. This exploratory stage precedes freezing the main paper
comparison and does not change planner objectives or historical campaigns.
