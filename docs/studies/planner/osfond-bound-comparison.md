# Historical versus current OS/FOND budgets

6 December 2026. Comparison at revision `4537f93`; no planner jobs run.

## Sources and matching

Historical budgets are read directly from `:bound` in all four archived folders
`extBoand/fond-domains/bound{25,50,75,100}/` in
`/media/datos/aineto/fond_multiobjective/OSFOND/evidence/sources/extBoand_original.zip`.
Current budgets/references come from
`campaigns/osfond_matched_pilot/instances.json`; original pilot tasks come from
`benchmarks/osfond/reference_pilot_v1/selection.json`.

Match within each domain by exact typed object set and Boolean initial literals,
ignoring numerical total-cost initialization. Check that the match persists at
all four historical levels. For each match, named action parameters,
preconditions and effects also agree structurally after removing total-cost
increases, normalizing conjunction/outcome order and singleton conjunctions.
All 21 matches pass. This does not claim goal/utility equivalence, a complete
historical provenance audit, or equality of the old and new optimization tasks.
The current references solve original hard goals, while utilities were rebuilt.

No match exists for seven pilot tasks: both Earth Observation and Zenotravel
instances (domains absent from the archived collection), Icylake p01/p16, and
Tireworld Truck p38. The Icylake files have different layouts/object sets from
current pilot files; same domain/number is not evidence of correspondence.
Tireworld Truck p38 has no exact object/init match in the historical collection.

## Encoded action-cost bounds

Old columns are actual encoded bounds, including rounding, not reconstructed
percentages. Current columns are 1x and 4x the optimal all-outcome classical
reference. The two unnormalized Zenotravel controls are outside this table.

| Domain / instance | Old 25% | Old 50% | Old 75% | Old 100% | Current 1x | Current 4x |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| acrobatics / p1 | 1 | 2 | 3 | 4 | 2 | 8 |
| acrobatics / p5 | 4 | 8 | 12 | 17 | 17 | 68 |
| beam-walk / p1 | 1 | 2 | 3 | 4 | 4 | 16 |
| beam-walk / p4 | 8 | 16 | 24 | 32 | 32 | 128 |
| blocksworld / p1 | 1 | 2 | 3 | 5 | 5 | 20 |
| blocksworld / p7 | 2 | 4 | 6 | 8 | 8 | 32 |
| chain-of-rooms / p1 | 4 | 9 | 13 | 18 | 18 | 72 |
| chain-of-rooms / p6 | 29 | 59 | 88 | 118 | 118 | 472 |
| doors / p1 | 1 | 2 | 3 | 4 | 2 | 8 |
| doors / p8 | 2 | 4 | 6 | 9 | 9 | 36 |
| elevators / p1 | 3 | 6 | 9 | 13 | 13 | 52 |
| elevators / p7 | 5 | 11 | 16 | 22 | 22 | 88 |
| first-responders / p1 | 1 | 2 | 3 | 4 | 3 | 12 |
| first-responders / p6 | 2 | 4 | 6 | 8 | 8 | 32 |
| islands / p1 | 1 | 2 | 3 | 4 | 1 | 4 |
| islands / p6 | 1 | 2 | 3 | 4 | 1 | 4 |
| miner / p1 | 4 | 8 | 12 | 16 | 5 | 20 |
| miner / p10 | 3 | 6 | 9 | 12 | 7 | 28 |
| tireworld / p1 | 1 | 2 | 3 | 5 | 5 | 20 |
| tireworld / p8 | 1 | 2 | 3 | 4 | 2 | 8 |
| tireworld-truck / p1 | 2 | 5 | 7 | 10 | 3 | 12 |

## Interpretation for benchmark design

For 12/21 matched tasks, current 1x equals the historical 100% bound. For the
other nine it is smaller; historical maximum divided by current reference ranges
from 1 to 4, with median 1. Current 4x exceeds the historical maximum on 19/21
tasks and equals it on the two Islands tasks. It is never smaller.

Thus the two-level matched pilot largely tests budgets starting at the old
sweep's upper end and extending substantially beyond it. This is a material
range change, not simply replacing a satisficing reference with an optimum
while retaining comparable sweep coverage. In particular, tighter-bound evidence
from the 1x/4x comparison should not be described as reproducing the historical
25–100% sweep under equivalent conditions.

Some historical satisficing plans evidently gave the same numerical scale as
our optimal references (12 matches); using a satisficing planner does not imply
that every returned plan was suboptimal. Conversely, different hard-goal/utility
targets and historical determinization choices can also affect reference ratios.
Do not interpret every ratio above 1 as a measured planning suboptimality gap.
We have not established the historical reference-plan-to-bound lineage per task.

For example, Miner p1 used budgets 4/8/12/16; current budgets are 5/20. Acrobatics
p5 used 4/8/12/17; current budgets are 17/68. Islands p1 used 1/2/3/4; current
budgets are 1/4. The protocol should explicitly decide how much tight-budget
coverage to retain, alongside the motivated above-classical levels. A proposed
0.5x/1x/2x/4x grid restores some tighter coverage but does not generally reproduce
all the original low budgets (e.g. Acrobatics p5 old minimum 4 versus floor(0.5*17)=8).
No budget selection or frozen input was changed by this audit.

Raw extraction/matching script, archive SHA256, exact matches and CSV:
`outputs/osfond-bound-comparison/compare.py`, `comparison.json`, `comparison.csv`.
The script verifies structural correspondence for each reported row and reads
all bounds directly from the archive; no planner rerun is required.
