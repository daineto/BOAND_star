# Deferred algorithm development

These are candidates to revisit when algorithm development resumes. They are
not currently running experiments or adopted optimizations. Follow the existing
performance-attempt protocol before retaining any implementation.

## First candidate: reduce the footprint of each retained policy

The two-stage width-five FrozenLake diagnostics reached about 1.23–1.32 million
generated extensions, with 767k–779k policies still open, before the 6 GB virtual
memory limit. Only 60–70 planning states were interned. Bounded samples estimate
about 7.3 KiB of shallow queue/policy storage per retained policy; copied
`best_costs`, `worst_costs` and `strategy` dictionaries dominate. Native hmax and
LM-cut reached essentially the same search-work boundary.

See [memory measurements, figure and limitations](studies/frozenlake/frozenlake-memory-diagnostics.md),
with raw evidence in `runs/frozenlake_memory/2026-10-16T07-25-58Z/`.

When resuming:

1. Review previous parent/strategy-link and incremental-bound experiments in
   [the performance log](performance-log.md), including rejected attempts, before
   repeating a representation design.
2. Test compact best/worst bound storage first, then strategy storage. Candidate
   designs include indexed compact arrays or structural sharing; do not assume
   either is already a validated improvement. Preserve policy independence,
   cycle semantics and the meanings of finite/infinite bounds.
3. Compare resident/virtual memory, live frontier size and bytes per retained
   policy alongside generated/expanded counts. Use the established smoke and
   performance gates, plus the same memory-limited diagnostic inputs as targeted
   evidence. Measure uninstrumented timing separately from diagnostics.
4. Evaluate stronger policy-level guidance/pruning as a separate candidate.
   Smaller entries move the resource boundary but do not eliminate combinatorial
   growth. The hmax/LM-cut result does not establish that all stronger guidance
   is ineffective.

Keep changes focused and independently evaluated. No policy representation,
heuristic, pruning rule or scientific selection was changed by recording this
candidate.


## OS/FOND follow-up: compact queued evaluations

The [matched-pilot memory probes](studies/planner/osfond-memory-diagnostics.md)
identify an OS/FOND-specific target at revision `8592a32`. Four bounded probes
retain 31k–72k open policies after 20k expansions. Sampled container estimates
account for 88–96% of RSS; four prefix-bound maps plus forward/reverse graph
containers contribute 75–89% of estimated entry storage. hmax caches have only
116–798 entries at these checkpoints. These are bounded samples, not exact heap
attribution or out-of-memory endpoint repeats.

Investigate compact queued evaluation data after the exact queue vector has
been computed; preserve full returned solution evaluations and replay. Child
bounds are currently recomputed from strategies. Treat this as a separate,
focused representation candidate with unchanged semantics/work-count checks,
repeated performance controls and fixed diagnostic memory comparisons. No
implementation is retained yet. Review rejected parent-linked strategy attempts
21/22 before considering structural sharing; strategy dictionaries represent
only 6–7% of the sampled OS/FOND containers here.
