# OS/FOND frontier memory diagnostics

6 December 2026. Revision `8592a32`, branch `codex/osfond-positive-costs`.
Follow-up to the [matched pilot](osfond-matched-pilot.md), where memory limits
accounted for 48 of the 53 incomplete jobs. This is diagnostic evidence, not an
optimization or a new main experimental campaign.

## Method

Four probes use unchanged pilot inputs, seed 0, direct FD/Katz hmax and the
6,000,000 KB virtual-memory allowance: joint/repeated Elevators p1 B=13,
joint Acrobatics p5 B=17, and joint Earth Observation p1 B=9. Selection covers
the sole completion disagreement and two other memory-limited domains. Each
probe stops after 20,000 expansions or 60 search seconds, whichever comes first;
a 90-second external guard includes preprocessing. At most four run concurrently.
All four exit zero and reach the expansion cap with incomplete searches.
These probes do not reproduce the original out-of-memory endpoint.

An ignored diagnostic wrapper intercepts heap pushes, filtering for OS/FOND
policy entries so prefix-bound Dijkstra operations remain separate. Every 4096
policy enqueues, plus the first and final sample, it measures up to 64 evenly
spaced heap entries, process RSS/virtual memory, counters and cache sizes.
It does not change policy ordering, bounds, pruning or planner source. An 8 MiB
reserve is charged to memory. Source hashes match the frozen pilot before and
after the probes. Raw requests, script/hash provenance, logs and samples are in
`outputs/osfond-memory-diagnostics/`; `execution.json` records exits and wall time.

The size estimate sums shallow policy-owned containers: queue entry/key/vector,
strategy dictionary, evaluation/prefix objects and instance dictionaries,
leaf sets, four prefix-bound maps and their outer tuples, successor/predecessor
maps and their adjacency containers. The summary subtracts repeated references
to the shared empty successor tuple, using the pending/goal leaf counts.
State/action/numeric referents, caches, allocator overhead and temporary objects
are excluded. This is a sampled container estimate, not exact heap attribution
or a statistical confidence interval. The wrapper retains the most recent
queue for final inspection, including after an early scalar return; reported
active-frontier samples are the basis for attribution. Instrumented timings are
not performance measurements.

## Results at 20,000 expansions

| Probe | Open policies | RSS MiB | Estimated KiB/entry | Estimated frontier MiB | Estimate/RSS | Action-cache entries | hmax entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Elevators p1 joint | 71,702 | 458.2 | 5.91 | 414.8 | 90.5% | 1,370 | 798 |
| Elevators p1 repeated | 71,702 | 457.6 | 5.91 | 414.8 | 90.6% | 1,370 | 798 |
| Acrobatics p5 joint | 31,197 | 1,114.1 | 34.92 | 1,064.0 | 95.5% | 160 | 116 |
| Earth Observation p1 joint | 37,958 | 487.8 | 11.61 | 430.5 | 88.3% | 546 | 185 |

| Share of sampled container bytes | Elevators | Acrobatics | Earth Observation |
| --- | ---: | ---: | ---: |
| Four prefix-bound dictionaries/outer tuples | 34.9% | 39.7% | 36.9% |
| Successor/predecessor maps and adjacency containers | 39.8% | 49.1% | 45.2% |
| Strategy dictionary | 7.4% | 6.3% | 6.8% |

Both Elevators methods have the same counters at this checkpoint: 115,726
generated extensions, 24,024 budget prunes and 71,702 retained open policies.
Repeated remains in its first scalar call and has no constraint prunes yet.
Their matching early memory footprint does not explain the later completion
difference by smaller entries in repeated search. Later search order, incumbent
pruning and releasing the scalar frontier remain relevant mechanisms, not
causes established by this bounded probe.

Acrobatics entries are much larger: their sampled policies average 66.1
strategy assignments and 81.7 reachable graph states, versus the smaller
Elevators policies. This includes terminal bookkeeping states. Cached hmax
entries remain in the hundreds in all four probes; cache cardinalities alone
are not byte attribution, but the frontier estimates identify the larger target.

## Next implementation candidate

The immediate target is **retaining full policy evaluation graphs and prefix
maps in every queued entry**. `evaluate_policy` builds exact two-measure prefix
bounds, including four maps and forward/reverse adjacency. `policy_bounds`
consumes them to compute the queue vector; later search expansion uses the
stored vector, scalar summaries, pending states, closed/proper flags and strategy,
then reevaluates children from their strategies. The returned solution evaluation
is a public result, so preserve it by retaining or reconstructing full evaluation
for accepted solutions. This observation motivates a compact queued evaluation;
it is not yet a validated implementation or a proof that every map can be removed.

Start with a focused queue-storage candidate and independent policy replay,
unchanged solution/front vectors and work-count checks. Use before/after journal
and OS/FOND smoke gates and repeated uninstrumented performance controls, plus
these fixed diagnostic inputs for memory. Separate representation savings from
search-order or heuristic changes. No optimization is implemented in this study.

The earlier FrozenLake parent-linked strategies were rejected for substantial
time regressions (attempts 21/22 in the performance log); avoid repeating that
approach merely because strategy dictionaries are visible. Here graph and prefix
containers are the stronger measured target. Smaller entries can move the memory
boundary but cannot remove combinatorial frontier growth.

Reproduce the local diagnostic using requests `request-0.json` through
`request-3.json` and the recorded `profile_worker.py` in the output directory;
use fresh output filenames. `summarize.py` verifies script/source hashes and
writes `summary.json`. These artifact scripts are preserved as diagnostic
provenance; no instrumentation is enabled in the planner or historical campaigns.
