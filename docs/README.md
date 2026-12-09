# Documentation

Start with the milestone summaries for the current conclusions. Supporting
studies preserve individual experiments, proofs and measurement details; they
remain useful evidence but are not all recommended starting points.

## Milestone summaries

| Read this for… | Summary |
|---|---|
| Retained planner improvements, backend migration and full ICAPS results | [Performance retrospective](milestones/performance-report.md) |
| BOAND* versus PRP on the historical suite: first-policy coverage and quality | [PRP comparison](milestones/prp-comparison-report.md) |
| Developed FrozenLake families, what they evaluate, maps and generators | [FrozenLake family catalog](milestones/frozenlake-family-catalog.md) |
| The approved first mixed FrozenLake suite and its validated comparison | [FrozenLake diversity suite](milestones/frozenlake-diversity-suite.md) |

These summarize different milestones; a later FrozenLake study does not replace
the earlier full-suite planner comparison. The family catalog and fixed-suite
report describe the current FrozenLake benchmark work. They link to the studies
that justify particular claims.

## Guides, plans and audit trail

- [OS/FOND adaptive launcher](studies/planner/osfond-adaptive-launcher.md): production integration and validation; [supplement-only launch guide](../campaigns/osfond_main/SUPPLEMENTS.md).

- [Deferred algorithm work](algorithm-roadmap.md): candidates to revisit when optimization resumes.
- [Backend guide](fast-downward-backend.md): native dependency and backend details.
- [Positive execution costs](weighted-costs.md): opt-in grounded weighted search, exact arithmetic and scope.
- [OS/FOND development plan](osfond-development-plan.md): compilation, budget queries and the published bound-sensitive hmax target.
- [Grounded OS/FOND interface](osfond-grounded.md): execution/loss measures and canonical terminal compilation.
- [OS/FOND heuristic exploration](studies/planner/osfond-heuristic-candidates.md): stronger utility bounds and bounded AND/OR lookahead, with links to their subsequent production integration and validation.
- [OS/FOND depth choice](studies/planner/osfond-depth-decision.md): broader fixed/adaptive lookahead measurements, memory failures, regressions and the next-campaign recommendation.
- [OS/FOND repeated constrained baseline](studies/planner/osfond-repeated-baseline.md): exact alternative enumeration and a matched analytical comparison with joint search.
- [OS/FOND reference-cost pilot](studies/planner/osfond-reference-pilot.md): original-task audit and reference-cost calibration before rebuilding the scientific collection.
- [OS/FOND construction pilot](studies/planner/osfond-construction-pilot.md): Katz-style utility assignments, fixed budget calibration and limited utility sensitivity.
- [OS/FOND matched pilot](studies/planner/osfond-matched-pilot.md): fixed joint/repeated comparison on the 28-task construction pilot with longer limits and durable policy checkpoints.
- [Full OS/FOND suite construction](studies/planner/osfond-full-suite.md): all 248 original tasks, uniform utilities, certified reference costs and agreed budget sweep.
- [OS/FOND main campaign preparation](studies/planner/osfond-main-campaign.md): selected 159-task evaluation, three main methods, small ablation and portable launch commands.
- [OS/FOND lookahead depth](studies/planner/osfond-lookahead-depth.md): exact bound-strength checks and repeated depth 0–4 guidance/overhead diagnostics.
- [OS/FOND adaptive depth](studies/planner/osfond-adaptive-depth.md): per-call scheduling safety and measured guidance/overhead trade-offs.
- [OS/FOND repeated baseline campaign](studies/planner/osfond-repeated-main.md): matched 621-query baseline, portable scripts and completed paired preflight.
- [OS/FOND hmax variant pilot](studies/planner/osfond-heuristic-pilot.md): Katz, utility-sum and combined AND/OR comparison using the agreed tighter budget sweep.
- [Historical OS/FOND bounds](studies/planner/osfond-bound-comparison.md): direct comparison of archived bounds with current pilot budgets on structurally matched tasks.
- [OS/FOND memory diagnostics](studies/planner/osfond-memory-diagnostics.md): sampled frontier storage and a compact queued-evaluation candidate.
- [Campaign guide](campaigns.md): organization, versioning and adding evaluations.
- [Performance log](performance-log.md): attempt-by-attempt evidence and keep/revert decisions.
- [Supporting-study index](studies/README.md): intermediate evaluations and technical arguments, grouped by purpose.
- [Figure policy and manifest](figures/README.md): reviewed report images and provenance.

Setup and researcher commands remain in the repository [README](../README.md).
Campaign-specific commands and frozen selection rules remain with each campaign.

## Keeping reports organized

Put a consolidated, reviewed milestone summary in `milestones/`. It should
explain the resulting state and link to supporting evidence. Do not promote
every experimental round into a new milestone.

Put individual experiments, calibration rounds, diagnostics and specialized
proofs under `studies/`, grouped by topic. Keep their dates, limitations and raw
artifact paths. “Supporting” does not mean obsolete: a proof or diagnostic can
remain authoritative for its specific claim. Add both kinds to the appropriate
index; keep only the main summaries in the repository README.

Keep reviewed images in their existing report-specific `figures/` folders,
with relative report links and entries in the figure manifest. Do not move raw
measurements out of ignored `runs/` and `outputs/`.

The [report relocation map](report-relocations.json) maps former top-level
report paths to their current locations. Historical source snapshots, frozen
benchmark metadata and archived references can contain the old paths; those
provenance records are preserved rather than rewritten. No measured values,
benchmark inputs or published archives changed during this reorganization.
