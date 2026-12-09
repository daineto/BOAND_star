# Exploratory AND/OR depth study, definition 1

User-requested diagnostic study of depth 0, 1, 2, 3 and 4. It does not change the
main campaign's depth two, benchmark selection, heuristic recurrence or solver.
Depth zero is utility-sum without lookahead, not Katz hmax. Every positive depth
uses the same utility-sum cutoff and separate best/worst-loss recurrences.

Two complementary measurements:

- 100 seeded four-state tasks (seed 2910), every original stationary decision
  map independently replayed, five budgets per task. Check bounds against exact
  feasible-policy optima, nondecreasing bound strength, remaining gaps, exact
  bounds and strict improvements at each depth. These are small-task root-bound
  diagnostics, not representative benchmark coverage or timing evidence.
- Eight explicit benchmark queries in `campaign.py`, five depths and three
  repetitions: 120 jobs, four workers, 6,000,000 KB virtual memory/job,
  ten seconds **search** allowance and fifteen seconds external whole-job limit.
  Order rotates by case and repetition. Grounding and caches start afresh for
  every job. All queries belong to approved main selection v2; this deliberately
  chosen diagnostic sample is not a replacement paper selection.

The queries cover previously observed inexpensive fronts, interactions and
resource-limited searches. These are existing prepared PDDL inputs and budget
queries. Repetitions use PYTHONHASHSEED=0 and identical resource conditions.
CLI independently replays each saved policy before writing its result.
Completed fronts/representative costs must agree across depths and repetitions;
partial points cannot contradict a complete front. No incomplete case counts
as solved or enters an exact-front speedup average.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_study --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_study --smoke
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_study
```

Smoke uses two cheap queries, depths 0/2/4, one repetition and ten oracle tasks.
The real study has a roughly 7m30s all-jobs-at-limit scheduling ceiling plus
startup/output/termination and oracle overhead. Run it alone. Do not edit source
or inputs while running. The controller checks hashes, dependency identities and
packages at completion, and cancels worker sessions on errors.

Raw data live in `runs/osfond_depth_study/<timestamp>-<id>/`: manifest, progress,
status, oracle rows, final report and per-job results/logs/execution records.
Sources, input hashes, native/translator/package identities, revision, Python,
hash seed and machine are recorded. The report preserves all repetitions and
per-case medians, coverage, expansions, bound time, search/whole time, memory,
returned points and caches. Atomic cutoff work may overrun a search deadline;
external limits remain separate. A hard timeout may prevent final CLI output,
so its work/policy data remain unavailable rather than being invented. Unlike
the main matched worker, this diagnostic CLI does not save intermediate policy
checkpoints before a hard termination.

This is parameter sensitivity, not an algorithm optimization attempt. Stronger
bounds need not reduce runtime, and fewer expansions in a time-limited job can
simply mean more expensive expansions. Use completed paired work/timing and
incumbents alongside coverage, retain variation across repetitions, and treat
short or near-limit measurements cautiously. No default depth is selected by
this study automatically. The study also does not execute the archived
adaptive-depth heuristic: only current fixed-depth variants are compared.
