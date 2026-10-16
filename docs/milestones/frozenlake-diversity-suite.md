# First FrozenLake diversity suite

> Milestone summary · [Documentation index](../README.md).

The approved mixed selection is now frozen as **journal_tradeoffs definition 2**:
16 instances covering varied geometry, quality and difficulty. It is a first
FrozenLake comparison suite, not a dedicated scalability sweep or a finalized
journal-wide benchmark. Future controlled sweeps will use separate collections.
The original 19-candidate definition-1 pilot remains unchanged.

## Fixed composition

| Instance | Family / parameters | Reference front size | Role |
|---|---|---:|---|
| `corner-h4` | corner: height=4 | 2 | Small two-point finite tradeoff |
| `corner-h8` | corner: height=8 | 2 | Harder original corner |
| `recovery-h5-cyclic` | recovery: height=5, tail=cyclic | 3 | Cyclic and two finite alternatives |
| `recovery-h5-pit` | recovery: height=5, tail=pit | 3 | Pit-tail quality control |
| `open-a-k1` | open-rooms: width=3, height=4, stages=1 | 2 | Single open room |
| `open-a-k4` | open-rooms: width=3, height=4, stages=4 | 5 | Open geometry with five-point front |
| `open-w5-h5` | open-rooms: width=5, height=5, stages=1 | 2 | Invariant-cost height control, easier |
| `open-w5-h6` | open-rooms: width=5, height=6, stages=1 | 2 | Invariant-cost height control, harder |
| `bypass-h7-k1` | corner-bypass: height=7, stages=1 | 2 | Intermediate bypass difficulty |
| `bypass-h9-k1` | corner-bypass: height=9, stages=1 | 2 | Difficult solvable bypass |
| `bypass-h4-k2` | corner-bypass: height=4, stages=2 | 3 | Three-point open-core composition |
| `staircase-n6-k3` | staircase: size=6, stages=3 | 4 | Four-point narrow composition |
| `staircase-n6-k10` | staircase: size=6, stages=10 | 11 | Eleven-point front |
| `top-entry-h6` | top-entry: height=6 | 1 | Singleton control |
| `barrier-5x5` | barrier: width=5, height=5 | 0 | Unsolvable control |
| `hard-open-w5-h4-k2` | open-rooms: width=5, height=4, stages=2 | 3 | Known solvable, previously memory-limited |

There are 15 known-solvable inputs and one unsolvable control. The single
resource-limited input remains in the suite; its reference front has three
finite points even when a planner cannot compute it. Completed reference fronts
span one to eleven points. Recovery cases include nondominated cyclic policies;
most other references have finite worst cost.

Inputs and geometry are in `benchmarks/journal_tradeoffs/diversity_v2/`:
one shared `domain.pddl`, problem files in `instances/`, and per-instance
generation JSON in `metadata/`. The consolidation preserved all input and
metadata bytes; [the migration ledger](../../campaigns/journal_tradeoffs/manifest-migrations.json)
records old/new paths and hashes. Existing run paths remain historical provenance.
The [frozen input manifest](../../campaigns/journal_tradeoffs/diversity-instances.json)
pins PDDL hashes, and the [reference/selection manifest](../../campaigns/journal_tradeoffs/diversity-references.json)
records costs, parameters, selection reasons and the hard tier. Generation
metadata records the collection-name transformation. Domain content and movement
semantics are unchanged. The [family catalog](frozenlake-family-catalog.md)
illustrates the constructions and explains what they evaluate.

## Validation run: 2026-10-16

The full comparison ran all 48 selected jobs, with seed/hashseed zero, 600
seconds/invocation, 6,000,000 KB virtual memory/job and four workers. There was
no adaptive skipping and no post-run input substitution. Direct FD/hmax and
FD/LM-cut use BOAND* bw with MinSum/MaxSum, Delta and largestg; PRP uses seed zero,
exported policies and disabled final simulations. Diagnostic sampling was off.

| Planner | Completed BOAND searches | Proper solutions on 15 solvable inputs | Unsolvability proofs | Memory failures | Replayed policies |
|---|---:|---:|---:|---:|---:|
| FD/hmax | 15/16 | 14/15 | 1 | 1 | 44 |
| FD/LM-cut | 15/16 | 14/15 | 1 | 1 | 44 |
| PRP | Not applicable | 15/15 | Not claimed | 0 | 15 |

All **103 exported policies passed independent original-PDDL replay**. Both
BOAND configurations match every completed expected front, including the
singleton and cyclic examples. Both prove the barrier unsolvable and exhaust
memory on `hard-open-w5-h4-k2`, without an incumbent. The latter is a failure
to solve within resources, not an unsolvability result. No run timed out.

PRP returns proper cyclic policies with minimum best cost on every solvable
input. Its two recovery policies lie on the reference fronts. The other **13
are dominated** by finite reference policies with the same best cost. Twelve
of those finite alternatives were actually returned by completed BOAND searches
in this run; the thirteenth belongs to the known-solvable resource-limited case
and is supplied by its independent family reference. Infinite worst costs are
not compared as finite ratios.

The suite retains a useful spread: tiny corner cases, five-point open-room
composition, invariant-cost open heights, a singleton requiring substantial
search, a difficult height-nine bypass, and an eleven-point staircase. This
supports varied-instance comparisons; it does not isolate a causal scaling
parameter. Single concurrent measurements characterize the suite and do not
establish repeatable heuristic speedups.

## Reproduction and provenance

See the [definition-2 guide](../../campaigns/journal_tradeoffs/diversity-README.md)
for selection, commands and measurement rules. Run with:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_tradeoffs.diversity_run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_tradeoffs.diversity_run --profile diversity
```

The four-instance preflight completed all 12 jobs, covering a finite tradeoff,
a cyclic/finite front, the singleton and unsolvability. The dry-run manifest
was reviewed for 16 inputs, three configurations, flags and resource limits.
Definition-1 campaign/manifest contents were verified unchanged before freezing.
Tests reproduce every selected PDDL from the recorded generator parameters and
check names, hashes, front inventory, tiers and smoke coverage.

Full raw evidence is in `runs/journal_tradeoffs_diversity/2026-10-16-v2/`, with
sibling execution log `runs/frozenlake-diversity-v2.log`; preflight evidence is
in `runs/journal_tradeoffs_diversity/preflight-v2/`. The fixed execution revision
is `1ff7087`. Source, input/reference hashes and PRP provenance checks passed at
completion. Native build/setup metadata are retained for completed BOAND runs.
Execution used tmux session `frozenlake-diversity` on server `boand-calibration`;
it ended when the run completed. No other campaign ran concurrently. Available
system memory was about 16 GB or more in observed busy-phase spot checks; these
are not continuous whole-system peak measurements.

Reports can be regenerated without running planners:

```bash
.venv/bin/python -m campaigns.journal_tradeoffs.diversity_report \
  runs/journal_tradeoffs_diversity/2026-10-16-v2 outputs/frozenlake-diversity/report.md
```

Normal statistics do not save final generated/expanded counts after MemoryError
when progress diagnostics are disabled. Those table entries remain unknown;
the [separate memory diagnosis](../studies/frozenlake/frozenlake-memory-diagnostics.md) records counts
for targeted diagnostic repeats. Peak RSS is distinct from virtual memory and
is not aggregate process-tree memory. Replay is separately bounded to 120 seconds
and 6,000,000 KB within a worker. The PRP first-certification snapshot is not
independently saved; validation concerns the final exported policy.

## Detailed measurements

Fixed revision `1ff7087612bfceb6e0a3747655e1e50821ff5a3b`. Raw run: `runs/journal_tradeoffs_diversity/2026-10-16-v2`.

One run per planner/input; 600 seconds/invocation, 6,000,000 KB/job, four workers. No selected instance is dropped after execution.

| Planner | Attempted | Completed searches | Solvable inputs with proper exports | Unsolvability proofs | Memory failures |
|---|---:|---:|---:|---:|---:|
| hmax | 16 | 15 | 14 | 1 | 1 |
| lmcut | 16 | 15 | 14 | 1 | 1 |
| PRP | 16 | n/a | 15 | n/a | 0 |

## Per-instance measurements

| Instance | Planner | Status | First proper marker, total s | Completion search s | Expansions | Generations | Peak child RSS MiB | Costs |
|---|---|---|---:|---:|---:|---:|---:|---|
| corner-h4 | hmax | complete | 0.219 | 0.002 | 47 | 127 | 56.0 | (1,9); (5,7) |
| corner-h4 | lmcut | complete | 0.218 | 0.002 | 47 | 127 | 56.5 | (1,9); (5,7) |
| corner-h4 | PRP | proper export | 0.053 | — | — | — | 13.5 | (1,∞) |
| corner-h8 | hmax | complete | 1.000 | 2.389 | 42244 | 114876 | 94.6 | (1,17); (9,15) |
| corner-h8 | lmcut | complete | 1.115 | 2.548 | 42244 | 114876 | 94.9 | (1,17); (9,15) |
| corner-h8 | PRP | proper export | 0.073 | — | — | — | 14.2 | (1,∞) |
| recovery-h5-cyclic | hmax | complete | 0.217 | 0.001 | 22 | 54 | 56.7 | (1,∞); (3,9); (5,7) |
| recovery-h5-cyclic | lmcut | complete | 0.275 | 0.002 | 22 | 54 | 56.7 | (1,∞); (3,9); (5,7) |
| recovery-h5-cyclic | PRP | proper export | 0.053 | — | — | — | 13.7 | (1,∞) |
| recovery-h5-pit | hmax | complete | 0.216 | 0.001 | 22 | 55 | 56.4 | (2,∞); (3,9); (5,7) |
| recovery-h5-pit | lmcut | complete | 0.212 | 0.001 | 22 | 55 | 57.1 | (2,∞); (3,9); (5,7) |
| recovery-h5-pit | PRP | proper export | 0.061 | — | — | — | 13.7 | (2,∞) |
| open-a-k1 | hmax | complete | 0.288 | 0.006 | 168 | 413 | 57.3 | (5,16); (6,12) |
| open-a-k1 | lmcut | complete | 0.276 | 0.006 | 168 | 413 | 57.9 | (5,16); (6,12) |
| open-a-k1 | PRP | proper export | 0.217 | — | — | — | 14.4 | (5,∞) |
| open-a-k4 | hmax | complete | 1.740 | 4.991 | 44284 | 103405 | 250.0 | (38,97); (39,93); (40,89); (41,85); (42,81) |
| open-a-k4 | lmcut | complete | 1.751 | 4.981 | 44284 | 103405 | 250.1 | (38,97); (39,93); (40,89); (41,85); (42,81) |
| open-a-k4 | PRP | proper export | 0.182 | — | — | — | 23.1 | (38,∞) |
| open-w5-h5 | hmax | complete | 3.857 | 6.185 | 73963 | 210921 | 369.2 | (6,20); (7,15) |
| open-w5-h5 | lmcut | complete | 3.883 | 6.222 | 73963 | 210921 | 369.1 | (6,20); (7,15) |
| open-w5-h5 | PRP | proper export | 0.092 | — | — | — | 15.2 | (6,∞) |
| open-w5-h6 | hmax | complete | 46.999 | 55.086 | 523898 | 1563314 | 3905.2 | (6,20); (7,15) |
| open-w5-h6 | lmcut | complete | 46.911 | 55.076 | 523898 | 1563314 | 3905.3 | (6,20); (7,15) |
| open-w5-h6 | PRP | proper export | 0.090 | — | — | — | 16.1 | (6,∞) |
| bypass-h7-k1 | hmax | complete | 1.629 | 3.274 | 49540 | 135147 | 165.7 | (7,22); (12,20) |
| bypass-h7-k1 | lmcut | complete | 1.625 | 3.270 | 49540 | 135147 | 165.6 | (7,22); (12,20) |
| bypass-h7-k1 | PRP | proper export | 0.101 | — | — | — | 16.3 | (7,∞) |
| bypass-h9-k1 | hmax | complete | 69.305 | 129.767 | 1206550 | 3284065 | 5152.5 | (7,26); (14,24) |
| bypass-h9-k1 | lmcut | complete | 69.591 | 130.139 | 1206550 | 3284065 | 5152.3 | (7,26); (14,24) |
| bypass-h9-k1 | PRP | proper export | 0.098 | — | — | — | 16.9 | (7,∞) |
| bypass-h4-k2 | hmax | complete | 0.518 | 1.212 | 16110 | 40524 | 88.2 | (20,44); (21,42); (22,40) |
| bypass-h4-k2 | lmcut | complete | 0.513 | 1.215 | 16110 | 40524 | 87.6 | (20,44); (21,42); (22,40) |
| bypass-h4-k2 | PRP | proper export | 0.117 | — | — | — | 18.8 | (20,∞) |
| staircase-n6-k3 | hmax | complete | 0.415 | 0.034 | 551 | 1116 | 65.6 | (44,88); (46,80); (48,72); (50,64) |
| staircase-n6-k3 | lmcut | complete | 0.460 | 0.043 | 551 | 1116 | 67.3 | (44,88); (46,80); (48,72); (50,64) |
| staircase-n6-k3 | PRP | proper export | 0.268 | — | — | — | 32.1 | (44,∞) |
| staircase-n6-k10 | hmax | complete | 15.907 | 58.197 | 203544 | 413185 | 1349.8 | (163,326); (165,318); (167,310); (169,302); (171,294); (173,286); (175,278); (177,270); (179,262); (181,254); (183,246) |
| staircase-n6-k10 | lmcut | complete | 16.268 | 58.725 | 203544 | 413185 | 1349.0 | (163,326); (165,318); (167,310); (169,302); (171,294); (173,286); (175,278); (177,270); (179,262); (181,254); (183,246) |
| staircase-n6-k10 | PRP | proper export | 2.248 | — | — | — | 167.0 | (163,∞) |
| top-entry-h6 | hmax | complete | 12.206 | 37.211 | 367020 | 1087978 | 1854.5 | (7,15) |
| top-entry-h6 | lmcut | complete | 12.197 | 37.206 | 367020 | 1087978 | 1854.4 | (7,15) |
| top-entry-h6 | PRP | proper export | 0.088 | — | — | — | 16.1 | (7,∞) |
| barrier-5x5 | hmax | unsolvable | — | 0.000 | 1 | 2 | 57.1 | — |
| barrier-5x5 | lmcut | unsolvable | — | 0.000 | 1 | 2 | 56.7 | — |
| barrier-5x5 | PRP | no_policy | — | — | — | — | 14.1 | — |
| hard-open-w5-h4-k2 | hmax | memory_error | — | — | — | — | 5844.7 | — |
| hard-open-w5-h4-k2 | lmcut | memory_error | — | — | — | — | 5844.7 | — |
| hard-open-w5-h4-k2 | PRP | proper export | 0.121 | — | — | — | 18.9 | (18,∞) |

## PRP quality

15 proper exports; 13 dominated by reference fronts. Reference fronts remain valid for known-solvable resource-limited cases; they are not claimed as completed BOAND runs.

Infinity denotes an unbounded worst cost, never a finite quality ratio. PRP is satisficing, and a proper export is not a front-completion or unsolvability proof. First-policy coverage excludes unsolvable inputs and counts only independently replayed proper exports. PRP marker times refer to internal strong-cyclic certification, while only its final export is replayed; the earlier policy snapshot is not independently validated. BOAND marker times refer to first proper-policy acceptance. Both markers include invocation startup. Completion search times exclude preprocessing. Peak child RSS is not aggregate process-tree memory. Single concurrent measurements are not repeated speedup comparisons.
