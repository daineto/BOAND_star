# Broad check of the looser adaptive quota

This user-authorized follow-up tests quota 256, maximum depth 6, on all 32 queries
of the preceding [depth-choice screen](../osfond_depth_decision/README.md).
The sample and 45/40-second external/cooperative limits match that screen;
4 workers, 6,000,000 KB/job, hash seed zero. It adds 32 jobs, not a main campaign.
The seven confirmation queries are included and must be distinguished from the
remaining 25 queries in analysis. No independent tuning/holdout claim is made.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_validation --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_validation --smoke
PYTHONHASHSEED=0 .venv/bin/python -m experiment_support.osfond_depth_validation
```

Compare the new replayed records with the four original screen settings, checking
complete fronts and feasible partial points before aggregating. These are single
observations at the screen allowance, not repeated performance measurements.
Use the separate 300/295-second three-repeat confirmation for those measurements.

Raw results: `runs/osfond_depth_validation/`. Exports:
`outputs/osfond-depth-validation/`. The underlying production planner and depth-2
main setting remain unchanged. Consult the [study report](../../docs/studies/planner/osfond-depth-decision.md)
for the final decision and limitations.

The strict cross-run join used for this study is:

```bash
.venv/bin/python -m analysis.osfond_depth_validation \
  runs/osfond_depth_decision/2026-12-09T17-31-48Z-869917a0 \
  runs/osfond_depth_validation/2026-12-09T18-31-20Z-20a771d2 \
  runs/osfond_depth_decision/2026-12-09T17-46-34Z-ddb70fa2 \
  --output outputs/osfond-depth-validation/comparison
```

Raw run folders are ignored by Git and must be copied separately to analyze them
on another machine. The join verifies exact input/resource/backend/package
identity and reviewed adapter source pairs, then checks numerical compatibility.
