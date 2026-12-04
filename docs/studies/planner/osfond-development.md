# OS/FOND development validation

4 December 2026. Development starts from `823e2a3` on
`codex/osfond-positive-costs`, with user authorization to implement subsequent
stages and commit validated milestones. These are feature/correctness changes,
not performance claims. No full campaign, merge or push is authorized here.
See the [plan](../../osfond-development-plan.md) and
[grounded interface](../../osfond-grounded.md).

## Stage 2: two measures and canonical closure

`canonical-terminal-v1` is an opt-in compilation with no original hard goal,
positive original execution costs, zero original utility loss and deterministic
accounting suffixes. Every variable charges maximum-minus-frozen-value once.
Original transitions and logical state identity are preserved. Accounting phase
is explicit logical state; accumulated numerical costs are not logical state.

The shared multi-measure evaluator distinguishes zero-cost SCCs from positive
cycles independently in each measure. Its result is checked against an
independent simple-path/cycle oracle on 200 random graphs with three measures.
Compilation is checked on 120 random original policies using original terminal
utilities and trajectories, plus analytical cyclic, fractional, empty and
invalid-input cases. It preserves `Lmin=M-Umax` and `Lmax=M-Umin`.

Before implementation the first baseline command timed out at the configured
60-second suite deadline before writing a manifest. Its log is retained at
`outputs/osfond-stages/before-smoke.log`; it is a failed baseline attempt.
The unchanged retry passed and is the usable correctness baseline.
Host process inspection found no other planner campaign (an unrelated existing
sampler was left running).

| Check | Result | Artifact |
|---|---|---|
| Before smoke retry | 14/14 complete, 12/12 solvable solved, 14 policies replayed; 13.40 s | `runs/journal_development/2026-12-04T09-56-52Z-smoke-36df3f10/` |
| Stage 2 relevant tests | 46 passed | `outputs/osfond-stages/stage2-tests.log` |
| Stage 2 smoke | 14/14 complete, 12/12 solvable solved, 14 policies replayed; 14.78 s | `runs/journal_development/2026-12-04T10-01-16Z-smoke-d8747f96/` |

Both successful smoke runs use `PYTHONHASHSEED=0`, the fixed journal definition-9
smoke selection, direct FD/hmax, four workers and 6,000,000 KB/job. The pinned
native dependency and bridge are unchanged. Expected Pareto sets match and the
two unsolvable controls complete without policies. Source stays fixed during
each run. Raw smoke logs are in `outputs/osfond-stages/`.

No frozen benchmark, campaign definition, archive or packaged evidence changes.
