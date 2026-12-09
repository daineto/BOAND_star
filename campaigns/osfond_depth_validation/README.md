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
