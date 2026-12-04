# OS/FOND campaign definition 1: validation scaffold

This definition contains **only a smoke profile**, with four analytical inputs
from `benchmarks/osfond/validation_v1/`. It does not define a full paper campaign,
reproduce the rejected manuscript tables, select paper benchmarks or replace the
fixed journal profiles. Its scientific conventions are explicit:

- `canonical-terminal-v1`, Boolean fact-additive utilities and M=163.
- `robust-utility-v1`, finite Cmax budgets 0, 1, 2 and 6.
- Exact rational execution/loss arithmetic and extended-real cycle costs.
- Joint Umin/Umax, scalar Umin and scalar Umax queries.
- Blind and published `katz-keyder-hmax-v1` guidance for each query type.
- Pinned direct-FD grounding, with the Python bound-sensitive heuristic.

The scalar configurations are matched shared-engine controls: same task,
compilation, guidance, properness, budget test and resources, with one selected
utility objective instead of two. They are not a separately validated external
AND* implementation, and they produce different outputs from complete joint
front enumeration. Timings must not be presented as equal-output speedups.

Build the pinned native dependency first (see `docs/fast-downward-backend.md`).
Use the dedicated JSON runner, not the historical BOAND statistics executor:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke
```

The profile has 24 jobs (4 inputs x 3 query modes x 2 heuristics), four concurrent
jobs, 30 seconds wall time and 6,000,000 KB virtual memory per job. Its 60-second
suite deadline includes startup and validation. Whole-job limits include PDDL
processing, unlike the CLI's search-only deadline. Run it alone, never alongside
another campaign. No fallback is allowed if the pinned dependency is absent.

Results go to a fresh ignored `runs/osfond_icaps2027/` directory. Artifacts include
the exact manifest and commands, selected input hashes, source hashes and Git
base, runtime package versions, native/translator provenance, raw per-job output,
execution states and peak child RSS. CLI artifacts separate preprocessing,
heuristic setup, bound evaluation and search-including-heuristic times.
Source/input/backend hashes are verified again at completion.

All jobs must finish successfully with `complete=true`, match the frozen exact
metric vectors and pass independent original-task policy replay. Incomplete,
failed and timed-out jobs fail validation rather than establish unsolvability.
The runner cancels worker sessions on a suite timeout. Joint and scalar
expectations differ intentionally; all 26 returned policies must be replayed.

The [input explanation](../../benchmarks/osfond/validation_v1/README.md) gives
the analytical argument. Unit tests also derive exact query fronts by exhaustive
stationary original-policy enumeration. A larger campaign needs a separately
reviewed/versioned input and utility protocol, supported-parser audit, baseline
specification and explicit authorization to run its full selection. Native C++
heuristic acceleration and reproducing the old tables remain future work.

## Definition 2: opt-in heuristic validation

`heuristic_campaign.py` declares definition 2 on exactly the same four frozen
inputs, budgets, three query modes, metric expectations and resource limits.
It adds `independent-utility-sum-v1` and depth-two `andor-utility-loss-v1` to
blind and Katz guidance: 48 jobs, with 52 policies requiring independent replay.
The separate suffix interface is `separate-suffix-loss-v1`; output records the
effective lookahead depth and per-model cache statistics. This is feature
validation, not a finalized benchmark selection or speedup evaluation.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --heuristic-variants --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --heuristic-variants
```

The default command continues to use definition 1 and its original 24 jobs.
Definition 2 reads the unchanged exact metric expectations under its own version;
no historical manifest or frozen expected result is rewritten. Run the suites
sequentially. See the [integration record](../../docs/studies/planner/osfond-heuristic-integration.md)
for validation and limitations.

## Definition 3: repeated constrained baseline

`baseline_campaign.py` pairs joint search and `repeated-constrained-v1` on the
same four inputs, using blind, Katz hmax, utility-sum and depth-two AND/OR.
It has 32 jobs and expects 40 independently replayed policies. Every job computes
the joint frontier; the scalar-only query controls from definitions 1/2 are not
part of this comparison. All matched joint jobs are unchanged from definition 2.
Definitions 1/2 and their default commands remain available unchanged.

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --repeated-baseline --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_icaps2027.smoke --repeated-baseline
```

The 30-second job limit, 6,000,000 KB/job, four workers and 60-second suite limit
are unchanged. Repeated scalar rounds share a job's total allowance, grounding,
successor and heuristic caches. They restart policy search and OPEN. Reports
record per-round thresholds, times/work and a final infeasibility result before
claiming complete coverage. Analysis rejects the wrong algorithm or incomplete
round traces and independently replays all exported policies.

This is a correctness smoke, not a full campaign or performance evaluation.
See the [baseline report](../../docs/studies/planner/osfond-repeated-baseline.md)
for the exact enumeration rule, oracle tests and limitations.
