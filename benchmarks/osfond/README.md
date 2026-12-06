# OS/FOND benchmark preparation

`construction_pilot_v1/` contains the next authorized stage: Katz-style utilities
on the fixed 28 tasks, with budget calibration and a limited sensitivity subset.
See `campaigns/osfond_construction_pilot/README.md` for its explicit adaptations.

`reference_pilot_v1/` freezes the subsequently authorized original-task reference
pilot: 28 selected tasks from 14 domains, with a source audit and uniform
all-outcome preparation. See its README and `campaigns/osfond_reference_pilot/`.
It generates no OS utility/budget variants and is not the final paper selection.

`validation_v1/` is the existing analytical correctness collection used by the
OS/FOND smoke definitions. It is not the rejected paper's benchmark suite or a
final scientific selection.

`source-selection-v1.json` records the user's selection of the original Icylake
tasks from `benchmarks/icaps2025/frozenlake/` for the forthcoming uniform OS/FOND
construction. The directory's historical label is `frozenlake`; the PDDL domain
name is `icylake`. It contains 30 numbered tasks and a separate motivating
example, all with original hard goals and no OS utility/budget annotations.
All 31 are source candidates; the motivating example is explicitly identified,
and the final scientific selection is not decided by this record.

The source manifest references existing files without copying or modifying them.
It records domain/problem hashes and the original `icaps2025` revision. All bytes
were verified against both that tag's historical paths and the frozen ICAPS
input manifest. Existing published campaign selections and hashes are unchanged.
No historical Icylake determinization or reference-cost table is supplied by
this selection. Those, utility assignment, action costs and budget construction
remain to be specified for the new collection.

The separately uploaded `fond-domains-orig.zip` remains the source archive for
the other original domains. It has not been incorporated into this manifest;
its audit and any final selection must have their own provenance. Keep future
generated OS/FOND tasks separate from both original sources and `validation_v1/`.
