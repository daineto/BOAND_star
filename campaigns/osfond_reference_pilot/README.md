# OS/FOND construction pilot: reference stage, definition 1

This is the user-authorized first stage of a benchmark-construction pilot, not
the final paper selection or an algorithm performance comparison. It audits 248
numbered source tasks from 14 domains and selects the smallest and upper median
per domain, ranked by object count then identifier after structural deduplication.
The separate Icylake motivating example is recorded but not ranked. No selection
depends on solvability, reference availability or frontier size.

Sources are the uploaded `fond-domains-orig.zip`, SHA256
`696ee0ff7b3f2caa504b5876fedd194ac59b4b0e46e5c40593502e03396ff1f4`,
and the frozen original `benchmarks/icaps2025/frozenlake/` numbered Icylake tasks.
`benchmarks/osfond/reference_pilot_v1/` contains the selected original files,
source audit, exact selection, preparation metadata and generated reference
PDDL. The original source files are preserved byte for byte. Historical
`domain_det.pddl` files and LPG plans are not used to compute new references.

Freeze once (refuses to overwrite):

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_reference_pilot.freeze \
  --archive /media/datos/aineto/fond_multiobjective/fond-domains-orig.zip
```

New all-outcome preparation retains every outcome, including no-ops and Miner
bad-gold actions. Finite universal preconditions are expanded over typed objects;
problem objects referenced by the expanded domain become domain constants without
changing the object universe. Negative equality uses an immutable distinct-object
relation initialized exactly for unequal pairs. Other unsupported constructs
fail explicitly. No original hard goal becomes optional, and no utility or
budget annotation is added. All original actions cost one in this pilot.
Identical reference domains are shared by content hash; object-specific universal
expansions can require different prepared domains for different problems.

Build the pinned native dependency, then run suites sequentially:

```bash
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_reference_pilot.run --dry-run
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_reference_pilot.run --smoke
PYTHONHASHSEED=0 .venv/bin/python -m campaigns.osfond_reference_pilot.run
```

The full reference stage has 56 jobs: two methods on each of 28 tasks. It uses
four workers, 6,000,000 KB virtual memory and 60 seconds **per whole job**. Workers
use a 58-second cooperative deadline including grounding, reserving approximately
two seconds for replay/output within the external limit. The smoke uses six jobs
on the smallest Acrobatics, Miner and Zenotravel tasks with the same per-job
limits; its resource-limited Miner robust result is not required to find a policy.
Known other smoke costs/acyclic infeasibility are checked explicitly.

The deterministic reference uses unit-cost A* with pinned native hmax, returning
an independently replayed plan and proving optimality when its OPEN lower bound
allows. The robust method uses worst-cost-first partial stationary-policy search
with the MaxSum bound, the same native all-outcome hmax, exact prefix costs and
explicit cycle rejection. It does not confuse strong-cyclic goal reachability
with finite worst cost. Both search modes checkpoint replayed incumbents before
optimality proof. The robust replay independently constructs the full outcome
graph, checks all non-goal states have applicable decisions, verifies acyclicity
and recomputes the longest goal path using NetworkX.

The task and native heuristic are built independently for each job. Both methods
use exactly the same prepared task, original hard goals, unit costs and resource
envelope. A deterministic optimality proof is not assumed for a timed-out
incumbent. Report ratios as ratios of available incumbent costs, with optimality
flags. If a deterministic optimum is established, no robust reference may cost
less. A zero deterministic reference is explicitly recorded rather than divided
by zero. A robust completed search with no policy proves no **acyclic full-goal**
policy, not absence of strong-cyclic policies. Limits, crashes and language errors
are separate from infeasibility. Availability conclusions apply to this reference
generator and resource allowance.

Runs are fresh ignored `runs/osfond_reference_pilot/` directories with manifests,
commands, input/source hashes, Git revision, package/native/translator provenance,
progress, raw output, execution/peak-RSS records, incumbent checkpoints and final
paired reports. Source/input/backend hashes are verified after execution. Keep
source fixed throughout a run. Interrupt cleanup terminates active sessions and
prevents pending jobs from launching.

Stop after reviewing the reference-stage report. Utility assignment, budget
calibration, OS search comparisons and full scientific runs are not part of this
command. See the [pilot study](../../docs/studies/planner/osfond-reference-pilot.md).
