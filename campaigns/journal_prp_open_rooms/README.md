# PRP on verified open rooms (definition 1)

Six fixed existing inputs: one/two/three/four room-A copies, the wider room B,
and mixed AB. Their complete finite BOAND fronts were independently checked and
all BOAND policies replayed before selection. Input manifests reference the
existing frozen files; no benchmark data or previous campaign selection changes.

Use the external PRP runner, not the BOAND executor:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_prp_open_rooms.run --profile smoke --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_prp_open_rooms.run --profile smoke
.venv/bin/python -m campaigns.journal_prp_open_rooms.analysis runs/journal_prp_open_rooms/<smoke-run>
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.journal_prp_open_rooms.run --profile probe
.venv/bin/python -m campaigns.journal_prp_open_rooms.analysis runs/journal_prp_open_rooms/<probe-run>
```

The smoke case is A; `probe` contains the other five inputs. Run sequentially,
with seed zero, 600 seconds/invocation (including translation), 6,000,000 KB
virtual memory/job and at most four workers. The same limits/concurrency apply
to independent original-PDDL replay. Stop after smoke if it yields no validated
proper policy. This bounded six-run study does not schedule the full ICAPS suite.

PRP uses the previously established FF/lazy-greedy repair configuration with
`--random-seed 0 --dump-policy 2 --trials 0 --jic-limit 600`. Only the final
simulator is disabled; internal evaluation is unchanged. PRP's installation
remains outside the repository. Revision, local changes, executable/translator
hashes and execution source snapshots are recorded and checked before/after.
The existing executor accepts an explicit campaign while preserving its legacy
default settings; the original 196-input campaign and archives remain intact.

All exported policies are replayed regardless of PRP success flags. Only proper
strong/strong-cyclic policies count as solutions. Weak exports do not establish
unsolvability. Cyclic worst cost is infinity, represented internally by the
existing 999999 sentinel and displayed as infinity. Do not calculate finite
ratios using it. Compare PRP costs to completed Pareto fronts and BOAND first
policies separately. PRP is satisficing, not bi-objective optimal.

PRP's recorded search interval ends after final policy construction and excludes
translation. It is a conservative bound for the first final closed policy,
not a measurement of the earliest intermediate policy. Invocation wall time
includes translation. BOAND's internal first-policy and full-front search times
are separate measurements. Single observations are not speedup estimates.

## Completed probe

PRP returned proper strong-cyclic policies on all six inputs. Each attained the
minimum best cost with infinite worst cost; BOAND first policies had the same
best and finite worst costs. All exports passed replay. PRP construction
intervals were 0.011–0.031 seconds in single observations. See the
[report and actual policy comparison](../../docs/studies/frozenlake/prp-open-rooms-report.md).
No full suite or extra PRP configurations were run.

Regenerate the report:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_prp_open_rooms.report --artifact-root outputs/prp-open-rooms --output outputs/prp-open-rooms/report
```
