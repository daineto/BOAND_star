# PRP on the height-scalable width-5 room family

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

PRP remains fast as height increases from 4 through 10. Across three repetitions per height, first-certification search time stays around 12–13 ms. Whole invocation grows from about 77 ms to 112 ms, predominantly outside that search interval. Every export is proper strong cyclic with costs (6, infinity); all 21 reachable outcome graphs are identical and use only local rows 0–2. These measurements give no evidence of a substantial PRP search-difficulty increase over the tested heights.

| Height | Proper exports | Median certification search ms | Search range ms | Median whole invocation ms |
|---:|---:|---:|---:|---:|
| 4 | 3/3 | 12.16 | 12.10–12.54 | 77.30 |
| 5 | 3/3 | 12.35 | 12.12–12.83 | 83.99 |
| 6 | 3/3 | 12.63 | 12.09–13.00 | 88.07 |
| 7 | 3/3 | 12.65 | 12.51–12.74 | 91.93 |
| 8 | 3/3 | 12.59 | 12.21–12.80 | 104.66 |
| 9 | 3/3 | 12.88 | 12.60–12.89 | 105.91 |
| 10 | 3/3 | 12.74 | 12.54–12.91 | 112.30 |

## Interpretation

The additional upper rows never enter the returned policy graph. This explains why increasing room height need not challenge a satisficing strong-cyclic planner even though it increased observed BOAND* effort substantially. The identical 14 reachable states are a policy-size measurement, not a search expansion count; no standardized PRP search-work count was collected. A small timing increase is compatible with task-loading overhead, and three repetitions do not establish a general scaling law.

Every PRP result is dominated by a finite-worst BOAND* policy with the same best cost: (6,19) at height 4 and (6,20) for heights at least 5. These are valid strong-cyclic policies, not weak policies. They have infinite worst cost because of reachable cycles. The [certified family](frozenlake-width5-family.md) supplies the independent complete fronts. PRP is not required to find a strong policy or prove Pareto optimality. These runs therefore compare different guarantees.

Height is currently supported as an observed difficulty control for BOAND* on some adjacent sizes, not as a universal planner-difficulty parameter or a monotonic runtime guarantee. The PRP result sharpens that limitation.

## Settings, validation and reproduction

Seed 0, three repetitions, one active planner, 30 seconds per invocation and 6,000,000 KB virtual memory. Height order reverses in the middle repetition. The unchanged original FrozenLake domain and the existing width-5 generator define all inputs. No frozen benchmark or campaign changed. PRP uses the installed pinned build and established flags, with repair and invocation budgets both set to 30 seconds. Executable/source provenance and all input hashes were checked unchanged after execution.

First-certification timestamps use PRP’s flushed internal strong-cyclic message; search starts at its wrapper search-launch message and includes search-executable startup/loading. Certification remains an internal claim: independent original-PDDL replay checks the final export, not a snapshot at that earlier event. Whole invocation consistently includes translation, startup and final processing. Replay is excluded from both timing intervals and runs afterward in bounded subprocesses. All 21 final policies passed replay. A further original-PDDL graph comparison confirmed identical reachable outcome edges across all heights/repetitions.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m analysis.prp_width5_probe
```

Raw evidence: `runs/journal_prp_width5/2026-10-15T14-45-57Z/`, including source snapshots, manifests, commands, stdout, policy exports, execution receipts, replay outcomes, per-repetition measurements, min/median/max summaries and `graph-equivalence.json`. These are new bounded probes, not the historical full PRP campaign.
