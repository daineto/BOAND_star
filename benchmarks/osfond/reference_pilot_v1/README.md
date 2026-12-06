# Original-task reference pilot v1

This frozen collection serves the authorized reference-cost pilot only. It is
not a finalized OS/FOND benchmark selection. `selection.json` fixes 28 tasks from
14 domains; `source-audit.json` inventories 248 numbered candidate tasks and
records the separate unranked Icylake illustrative example. Selection uses object
count and identifier after structural deduplication, without solver outcomes.

Each domain has one preserved original `domain.pddl`, selected original problems
in `instances/`, and per-instance source/hash/preparation records in `metadata/`.
The `reference/` folder holds generated all-outcome domains, shared by hash when
identical, and prepared problems in `reference/instances/`. Sources and original
hard goals remain unchanged. Prepared files expand universal preconditions and
static inequality for the pinned grounder; they retain all action outcomes.
Unit cost per original action is an explicit pilot convention.

See the [campaign protocol](../../../campaigns/osfond_reference_pilot/README.md)
for source hashes, generation, references, limits and interpretation. Historical
ICAPS inputs, historical determinizations, uploaded archive and previous OS/FOND
smoke collections are preserved separately.
