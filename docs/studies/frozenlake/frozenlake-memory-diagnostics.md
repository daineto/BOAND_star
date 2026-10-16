# Why the staged open rooms exhaust memory

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

The diagnostic repeats point to **copied per-policy storage in a large search
frontier** as the immediate memory bottleneck. With two width-five rooms,
BOAND* reaches about 1.2–1.3 million generated extensions and retains about
770,000 open policies before exhausting the 6,000,000 KB virtual-memory limit.
Only 60–70 planning states are interned. Switching from native hmax to LM-cut
does not materially reduce search work on these cases.

![Memory growth and policy-container sizes](../../figures/frozenlake-memory/frontier-memory.png)

## Captured counters at MemoryError

| Height | Heuristic | Generated extensions | Expanded policies | Open policies | Interned states | RSS MiB |
|---|---|---:|---:|---:|---:|---:|
| 4 | hmax | 1,318,857 | 502,155 | 779,112 | 60 | 5843.5 |
| 4 | LM-cut | 1,318,712 | 502,097 | 779,038 | 60 | 5843.6 |
| 5 | hmax | 1,230,139 | 436,255 | 767,090 | 70 | 5843.8 |
| 5 | LM-cut | 1,230,139 | 436,255 | 767,090 | 70 | 5843.9 |

“Generated” retains the existing search definition: attempted state/action
extensions of partial policies, including immediately rejected extensions and
the extension interrupted by the failure. It is not a count of unique planning
states, fully built children or policies still in memory. “Expanded” counts
partial policies selected for expansion; it may include the interrupted
expansion. The open count is captured at the exception. It equals cumulative
enqueues minus pops here. None of the four runs emitted a policy or completed;
none is counted as unsolvable.

## What occupies the frontier

At failure, a 64-policy sample spread across heap positions estimates about
7.2–7.3 KiB of shallow storage per open queue entry, policy object and owned
containers. The extrapolated frontier accounts for roughly 94–95% of RSS.
This is a sampled estimate, not exact heap attribution: referents, shared
objects, allocator overhead, native allocations and transient objects are not
fully measured. The sample may not represent every policy equally. RSS and the
virtual-memory cap are different quantities.

For height-four hmax, the sample averages:

| Container | Entries per policy | Shallow bytes per policy |
|---|---:|---:|
| `best_costs` | 52.6 | 2255 |
| `worst_costs` | 52.6 | 2255 |
| `strategy` | 44.4 | 1930 |
| `pending` | 7.8 | 592 |
| `goal_states` | 0.4 | 216 |

`Policy.copy()` copies all five containers for each surviving extension.
The two bound dictionaries alone contribute about 60% of the estimated shallow
queue footprint; the strategy dictionary adds about 26%. Shared state objects
are excluded from these container sizes. Their caches remain small: the
height-four failure has 59 successor-cache entries, 161 dead-end certificates,
160 outcome-cache entries and 60 heuristic-cache entries. Height five has
68,195,194,70 respectively. This is not evidence of millions of distinct world
states or an unbounded heuristic cache.

The height-four hmax run rejects 37,590 extensions through the incremental
escape check, about 2.85% of generated extensions; height five rejects 26,794,
about 2.18%. Dead-end and bound filters reject zero here. No incumbent exists,
so no popped policy is dominated by a discovered solution. This explains why
many generated extensions remain live, but does not prove what a stronger
policy-level heuristic could eliminate.

This is recorded as a deferred task in the [algorithm roadmap](../../algorithm-roadmap.md)
for the next algorithm-development round.

## Recommended next optimization target

Start with compact per-policy representation, especially best/worst bound
storage and strategy copying. The measurements identify where memory is spent,
so this is a more concrete first target than another classical heuristic swap.
Explore compact indexed arrays or structural sharing as separate, measured
attempts; review the earlier parent-link experiments before reintroducing a
similar design. Memory reductions must preserve independent bounds for every
policy and remain correct on cycles. No representation change is implemented
in this diagnostic round.

Guidance remains a complementary target: retaining three quarters of a million
policies is expensive even with smaller entries. hmax and LM-cut behave nearly
identically here, so reducing generated/live policies likely needs a different
policy-level bound, selection rule or pruning mechanism. These data do not
establish which such change is safe or effective. Better representation can
move the memory boundary without eliminating combinatorial growth.

## New diagnostics and their limits

Enable with `BOAND_PROGRESS=1`. Each search writes
`<problem>.progress.jsonl` alongside its normal outputs. Snapshots check at
1024-iteration intervals and are emitted about once a second, plus an explicit
`complete` or `memory_error` event. A single expensive iteration can delay a
snapshot. MemoryError is re-raised, preserving the planner failure; the diagnostic
never writes a false completion row or substitutes costs. Normal eight-column
statistics and policy exports retain their formats.

Fields include iterations, expansions, generations, enqueues, pruning counts,
open/max-open policies, current and peak process memory, cache entries, interned
states and sampled container sizes. At most 64 queue entries are inspected.
The optional logger holds a 2 MiB reserve, released on MemoryError to improve
its chance of recording a final event. Recording is best effort: allocation
failure, disk errors, forced termination or OOM kill can still prevent a final
record. The logger does not capture preprocessing failures, and disabled runs
do not produce this file. Measurements include diagnostic overhead and should
not be used as uninstrumented speedup baselines.

Run the same bounded diagnostic collection with:

```bash
BOAND_PROGRESS=1 PYTHONHASHSEED=0 .venv/bin/python \
  -m campaigns.journal_frozenlake_calibration.diagnose_memory
```

It runs two heights with both native heuristics, two active jobs, 600 seconds
per invocation and 6,000,000 KB/job. Raw evidence and source snapshots are in
`runs/frozenlake_memory/2026-10-16T07-25-58Z/`; the fixed instrumentation revision
is `017fdc9`. All four final records were captured and source/input checks passed.
The source snapshots and per-job backend logs preserve the search configuration;
no planner algorithm, benchmark selection or policy semantics changed.

Before/after journal smoke checks passed 14/14 searches and all 14 emitted
policies, including no-policy unsolvable cases, in 14.07/14.14 seconds. Every
non-time statistics field matches exactly, including generated/expanded counts,
policy costs and maximum open size. Logs are
`outputs/progress-before-smoke.log` and `outputs/progress-after-smoke.log`;
full smoke artifacts retain the run paths printed there. Tests cover bounded
samples, empty completion, memory-failure reserve release and an injected
MemoryError that preserves counters, re-raises and emits no completion stats.
Figure source, output and hashes are recorded in the figure manifest; raw figure
generation is under `outputs/frozenlake-memory-report/`.
