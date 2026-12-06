# OS/FOND construction calibration, definition 1

User-authorized follow-up to the reference pilot. Utility assignments and budgets
are frozen before OS results. This is construction calibration, not the paper's
algorithm comparison. All 28 previously selected tasks from 14 domains remain.

## Utility protocol

Katz et al. (ICAPS 2019) assign original goals utility 10, choose 5% of facts
for uniformly sampled integer utility 1–5, and give remaining facts zero utility.
See the [paper](https://ai.dmi.unibas.ch/papers/katz-et-al-icaps2019.pdf) and
[benchmark release](https://zenodo.org/records/2576024).

Our operational version is `fond-katz-construction-v1`:

- Every original conjunctive goal literal becomes optional, with utility 10.
  Positive and negative original goals are retained as utility literals.
- Eligible incidental rewards are positive atoms of original predicates occurring
  in effects after all-outcome relaxed-reachability grounding, excluding original
  goal atoms. This is an explicit adaptation, not a claim to exactly reproduce
  Katz's generator. Static relations and compiler-generated facts are excluded.
- Choose exactly `floor(eligible_count / 20)` distinct atoms; there is no forced
  minimum. Selected atoms get uniformly sampled integer utility 1–5. Goal
  utilities retain precedence; we do not renormalize utility totals.
- Sorted candidates and independent SHA256-derived per-task random streams for
  selection/weights make generation reproducible. Seed 0 is primary. Seed 1
  provides a fixed sensitivity sample. Package/Python versions are recorded.
- The sensitivity subset uses one task per domain: smallest in even-indexed
  domains and upper median in odd-indexed domains, sorting domains alphabetically.
  This selects seven of each size role before any OS comparison. Assignment
  cannot depend on budgets, algorithms, completion or frontier size.

All original outcomes, including death/no-op outcomes, survive. Finite universal
conditions and static inequality reuse reference preparation. Outcomes are
reassembled under original action names; costs remain one per original action.
The audit compares every grounded action/outcome across reference and OS paths,
ignoring only unused goal-test complements and the adapter's identity fact.
Original applicability, effects, initial transition states and unit costs agree.

## Budgets and limits

Positive classical reference costs use multipliers `1/2, 1, 3/2, 2, 3, 4`.
Budgets are floored; duplicates execute once with all labels preserved. The
above-reference values examine robust cost gaps. This is an exploratory extension
of Katz's original `25%, 50%, 75%, 100%` sweep, not the finalized paper sweep.
It does not guarantee utility saturation.

Zenotravel p1 has reference zero; p8 remains unresolved after an independent
60-second Pyperplan greedy hFF attempt. They remain unnormalized controls at
absolute budgets `0, 1, 2, 4, 8, 16`. No cost-one substitution or historical
determinization is used. Exclude these controls from ratio-normalized analyses.

Sensitivity uses multipliers 1 and 3, or absolute budgets 1 and 8 for controls.
Six identical assignment/budget cases reuse primary results. The frozen schedule
has **166 primary plus 22 additional sensitivity queries**, 188 jobs total.
All 28 nominal sensitivity comparisons remain recorded, including identical ones.

One fixed configuration: joint search, published Katz hmax, pinned direct FD
grounding, both utility objectives, robust Cmax feasibility. No competing
algorithm's results influence construction. Four workers, 6,000,000 KB virtual
memory/job and 30 seconds per whole job follow the existing OS/FOND envelope.
A cooperative deadline of 25 seconds from worker start leaves time for replay
and output; grounding and heuristic setup consume that allowance.

The independently replayed empty stopping policy is checkpointed after grounding.
No-answer limits never establish unsolvability. Missing/incomplete fronts differ
from complete single-point fronts. Only complete fronts establish exact utility
saturation, multiplicity or budget monotonicity. Original goal counts are replayed
for each reported representative; they do not optimize a separate goal objective.

## Commands

The pinned native dependency must already be built. Run suites sequentially:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_construction_pilot.freeze
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_construction_pilot.run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_construction_pilot.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_construction_pilot.run
```

Freeze refuses overwrite and requires the preserved reference run identified in
`freeze.py`. The five-query smoke uses smallest Acrobatics/Doors at budgets 1/2
and Zenotravel p1 at budget zero. Every smoke search must complete and replay.

Fresh ignored runs record commands, input/source hashes, Git revision, pinned
backend provenance, limits, progress, stdout/stderr, timings/work/RSS, replayed
policy outputs and summaries. Source/input/backend identity is verified after
execution. Keep source fixed during each run. Interruption stops active process
groups and cancels pending jobs; failed attempts remain intact.

Interpret this as evidence about construction and bounded solver coverage.
A small sensitivity sample cannot establish robustness over all utility
distributions; one run cannot establish runtime superiority. Preserve limits,
trivial fronts and identical assignments. Review calibration before freezing
a main comparison. See the [study](../../docs/studies/planner/osfond-construction-pilot.md).
