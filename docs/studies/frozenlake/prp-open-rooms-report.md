# PRP on verified open-room FrozenLake instances

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The six-case probe on 2026-10-15 found **6/6 proper PRP policies, all strong
cyclic and none strong**. Every policy attains the minimum best-case cost but
has infinite worst cost. Every result is dominated by a BOAND* strong policy
with the same best cost and finite worst cost. No weak export, timeout, replay
failure or reference discrepancy occurred.

PRP is satisficing and targets strong-cyclic solvability; this configuration
has no BOAND bi-objective optimality guarantee. The results do not establish
that PRP cannot produce strong policies under another configuration.

## Quality

| Input | PRP costs | BOAND same-best strong point | BOAND minimum-worst point | Front size |
|---|---|---|---|---:|
| 1 A room | (5, infinity) | (5,16) | (6,12) | 2 |
| 2 A rooms | (16, infinity) | (16,43) | (18,35) | 3 |
| 3 A rooms | (27, infinity) | (27,70) | (30,58) | 4 |
| 4 A rooms | (38, infinity) | (38,97) | (42,81) | 5 |
| Wider B | (6, infinity) | (6,19) | (7,14) | 2 |
| Mixed AB | (17, infinity) | (17,46) | (19,37) | 3 |

BOAND's **first** policy already provides the same-best finite-worst improvement
in every case, with both native heuristics. Completing its front then adds
safer alternatives with larger best costs. The minimum-worst point can differ
from the same-best point; neither should be presented as one policy having all
component minima. Infinity is never treated as a finite ratio.

![Actual one-room policy graphs](../../figures/prp-open-rooms/policy-comparison.png)

The figure replays the actual exported one-room policies against original PDDL.
Red edges belong to reachable directed cycles. PRP's policy is proper: every
reachable state can reach the goal, so this is a valid strong-cyclic policy,
not a weak policy. Its cycles allow arbitrarily long executions, explaining the
infinite worst cost. The BOAND first policy is acyclic.

## Timing observations

| Input | PRP policy construction s | PRP whole invocation s | BOAND first policy s, hmax / LM-cut | BOAND complete front s, hmax / LM-cut |
|---|---:|---:|---:|---:|
| 1 A room | 0.0153 | 0.318 | 0.0047 / 0.0051 | 0.0060 / 0.0064 |
| 2 A rooms | 0.0171 | 0.106 | 0.0141 / 0.0130 | 0.0470 / 0.0387 |
| 3 A rooms | 0.0243 | 0.155 | 0.1697 / 0.1713 | 1.2984 / 1.2988 |
| 4 A rooms | 0.0312 | 0.193 | 1.3972 / 1.4207 | 4.8026 / 4.8186 |
| Wider B | 0.0114 | 0.079 | 0.1550 / 0.1555 | 0.2253 / 0.2264 |
| Mixed AB | 0.0187 | 0.112 | 1.2076 / 1.2139 | 4.5586 / 4.5762 |

![Construction and search observations](../../figures/prp-open-rooms/construction-times.png)

The larger examples show PRP quickly finding a cyclic policy while BOAND spends
more search effort obtaining a finite-worst policy and the complete front. On
the smallest case BOAND's first strong policy is faster in the recorded runs.
There is **one PRP observation per case**, and BOAND measurements are reused
from their completed, replayed native runs; BOAND was not rerun here.

These are not statistically established speedups or equal-output comparisons.
PRP timing starts at wrapper search launch and ends after final construction,
a conservative bound for the first final closed policy. It excludes translation
but includes internal policy evaluation/repair. Whole invocation includes
translation and startup. BOAND reports internal first-policy and complete-front
search times. PRP ran up to four jobs concurrently; prior BOAND profiles had
the same four-worker cap but two active jobs, so contention also differs.

## Execution, validation and resources

The six existing inputs were frozen in a new manifest without copying or
changing benchmark files. A one-room PRP smoke check preceded the other five.
Each invocation used seed zero, 600 seconds including translation, 6,000,000 KB
virtual memory and at most four workers. Profiles ran sequentially in tmux;
replay used the same time/memory/concurrency bounds after execution.

PRP used the established FF/lazy-greedy repair configuration with
`--random-seed 0 --dump-policy 2 --trials 0 --jic-limit 600`. Only the final
simulator is disabled; internal quality evaluation remains unchanged. The
installation stays outside this repository. Its revision is `7466c606ab8cb53e772c7798e02fab6bc24aec25`,
with local installation changes and exact wrapper/binary/translator hashes
recorded in each manifest. Hashes were checked before and after execution.

Every export was replayed against original PDDL, checking applicability, every
outcome, reverse goal reachability and best/worst costs. PRP success flags alone
were not accepted as validation. BOAND complete fronts, first-policy timings
and prior replay records were checked against pinned hashes. Twelve targeted
selection, replay and quality tests passed. The full ICAPS PRP definitions,
inputs and archives remain unchanged; its dry-run scheduling/configuration
matched before and after adding explicit campaign support to the executor.

Maximum recorded per-invocation child-process RSS was 22.7 MiB. This is
not an aggregate concurrent-process peak. The one-second system monitor missed
all active-job intervals because these runs were so short, so it does not
provide a useful concurrent resource measurement. No memory-limit failure occurred.

## Provenance

Execution/analysis definitions were frozen at `9b6808a`. The
[campaign guide](../../../campaigns/journal_prp_open_rooms/README.md) gives reproduction
commands. The [reference manifest](../../../campaigns/journal_prp_open_rooms/references.json)
pins existing inputs, complete costs, original BOAND runs and replay hashes.

PRP runs:

- `runs/journal_prp_open_rooms/2026-10-15T13-34-36Z-smoke`.
- `runs/journal_prp_open_rooms/2026-10-15T13-34-37Z-probe`.

Each run contains execution logs, exported policies, original-PDDL replay,
source snapshots, installed-planner hashes and `comparison/report.json`.
Ignored summary evidence is in `outputs/prp-open-rooms/`, including the two
profile dry runs, legacy dry-run comparison, `tests.log`, `driver.py`,
`driver.log`, `status.json` and `report/`. The report JSON records all measurements;
`policy-sources.json` records the illustrated export hashes.

Regenerate this report, figures and data:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_prp_open_rooms.report --artifact-root outputs/prp-open-rooms --output outputs/prp-open-rooms/report
```

Reviewed PNG copies and generated-source hashes are registered in the
[figure manifest](../../figures/manifest.json).

For this family, first-proper-policy coverage alone hides the quality difference:
both planners cover every case, but PRP returns no finite-worst policy in this
seed-zero probe. Retain first-strong-policy time and Pareto-front recovery as
quality-sensitive metrics in broader comparisons. No full suite was launched.
