# Depth choice before a revised main campaign

Definition 1 (commit `0d2d842`) compares fixed 2, 4 and 6 against the completed-backup work-quota
rule (32 new lookahead cache misses per call, maximum depth 6). It uses the
existing experimental worker adapter; production defaults remain depth 2.
The quota and complete-root fallback have the same meaning and safety argument
as the [adaptive study](../osfond_adaptive_depth_study/README.md).

The screen freezes the upper-median numeric task of all 13 main domains at
1x and 2x, plus the eight existing diagnostic cases, deduplicating actual queries:
32 queries, four configurations, one observation, 128 jobs. Each gets 45 seconds
externally, 40 cooperative whole-job seconds, 6,000,000 KB, four workers.
All saved policies are independently replayed and numerical compatibility checked.
This deliberately broad screen is exploratory, not a significance claim.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_decision --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_decision --smoke
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_decision
```

A separate confirmation accepts an explicit JSON array of domain/instance/level
triples. Freeze that file before launching. Select informative successes,
regressions and unresolved cases from the screen; record the selection rationale.
Definition 2 adds quota 256 with maximum depth 6 to confirmation and smoke only;
the four-configuration screen is retained. The follow-up freezes seven selected
queries and uses three fresh repeats, five configurations and 300/295 seconds
external/cooperative: 105 jobs. Its selection is explicitly informed by the
screen and is not an independent holdout. The actual command is:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_decision \
  --cases outputs/osfond-depth-decision/confirmation-cases.json \
  --seconds 300 --repetitions 3
```

The resolved case list is embedded in the immutable run manifest. It is an
explicit follow-up selected using screen results, not an independent holdout.
For a comparable three-repeat timing estimate, repeat the same confirmation
three times; do not combine differently limited screen timings with confirmation.
Never treat an incomplete run as a completed timing. Retain all regressions.

Raw runs: `runs/osfond_depth_decision/<id>/`. Exports:
`outputs/osfond-depth-decision/<id>/`. Raw records include max OPEN, expansions,
generations and adaptive cache/depth counters. Hard-limited runs may retain only
last-checkpoint statistics; respect `statistics_scope`. RSS is not the virtual
memory cap. No external main-campaign results are imported by this study.

The broad follow-up is [a separate 32-job profile](../osfond_depth_validation/README.md).
A near-deadline Doors p8/B18 result led to an additional explicit one-query
boundary file, three repetitions and `--seconds 60` (15 jobs); its raw manifest
records that post-screen selection. This does not revise the seven-query
300-second confirmation or the original screen. The final report records both.

Postprocessing uses `analysis.osfond_depth_decision RUN --output DIRECTORY`.
Analysis version 2 measures dominated-area gain above the feasible stopping
policy from an origin reference, preserving risky points below initial utility
on one axis; earlier provisional area exports are superseded. Raw planner
measurements are unchanged.
