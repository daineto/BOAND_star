# Supporting studies

These reports preserve the route to the [milestone summaries](../README.md).
Read the summaries first for the current state; use the studies below to inspect
individual measurements, proofs, rejected directions and limitations. Historical
conclusions apply to the inputs and revisions each report records.

## Planner correctness and extensions

| Study | Why consult it |
|---|---|
| [Positive execution costs](planner/positive-execution-costs.md) | Weighted grounded-task interface, infinity audit and independent correctness validation |
| [OS/FOND development](planner/osfond-development.md) | Two-measure compilation and subsequent query/heuristic validation milestones |
| [OS/FOND utility-bound candidates](planner/osfond-heuristic-candidates.md) | Per-variable sum and separate best/worst AND/OR loss bounds, admissibility arguments and small-task oracle study |
| [OS/FOND heuristic integration](planner/osfond-heuristic-integration.md) | Opt-in production variants, separate MaxSum/MinSum suffix inputs, cache/deadline behavior and validation |
| [OS/FOND lookahead depth](planner/osfond-lookahead-depth.md) | Exact bound strength and repeated depth 0–4 guidance/overhead diagnostics |
| [OS/FOND adaptive depth](planner/osfond-adaptive-depth.md) | Safe per-call completed-depth selection, cheap rules, repeated diagnostics and deadline sensitivity |
| [OS/FOND adaptive launcher](planner/osfond-adaptive-launcher.md) | Production integration, supplement-only adaptive/utility-sum/baseline launch options and validation |
| [OS/FOND depth choice](planner/osfond-depth-decision.md) | Broader depth 2/4/6 and work-quota comparison, repeated memory-stress runs and recommendation for the next campaign |
| [OS/FOND repeated constrained baseline](planner/osfond-repeated-baseline.md) | Exact frontier enumeration by strict constrained scalar optimization, matched smoke and independent policy checks |
| [OS/FOND repeated baseline campaign](planner/osfond-repeated-main.md) | Portable 621-query baseline launch/collection and completed fresh paired preflight |
| [OS/FOND reference-cost pilot](planner/osfond-reference-pilot.md) | Original-source selection, uniform all-outcome preparation and finite robust versus deterministic references |
| [OS/FOND construction pilot](planner/osfond-construction-pilot.md) | Versioned Katz-style FOND construction, fixed budget calibration and limited utility sensitivity |
| [OS/FOND matched pilot](planner/osfond-matched-pilot.md) | Joint/repeated comparison under longer limits, durable replayed incumbents and exact paired certification checks |
| [Full OS/FOND suite construction](planner/osfond-full-suite.md) | All-source construction, certified references, transition audits and final freeze provenance |
| [OS/FOND main campaign preparation](planner/osfond-main-campaign.md) | Fixed three-method main comparison, small nested ablation, local preflight and portable resource-configurable launch |
| [OS/FOND hmax variant pilot](planner/osfond-heuristic-pilot.md) | Three heuristic configurations on the primary pilot and agreed geometric budget sweep |
| [Historical OS/FOND bounds](planner/osfond-bound-comparison.md) | Matched encoded budgets versus current optimal-reference levels and implications for sweep coverage |
| [OS/FOND frontier memory](planner/osfond-memory-diagnostics.md) | Bounded joint/repeated probes attributing memory to retained evaluation graphs and prefix maps |

## Other ICAPS domains

| Study | Why consult it |
|---|---|
| [Parameterized quality family calibration](domain-diversity/quality-family-calibration.md) | Four uniform generators, initial 24-case calibration, interrupted longer-budget follow-up and a larger selection proposal |
| [Upstream FOND collection screening](domain-diversity/fond-upstream-screen.md) | Pinned provenance matches, available generators, extra inputs and bounded original-PDDL checks |
| [Two-point tradeoff screening](domain-diversity/icaps-tradeoff-screen.md) | Witnesses in seven domains, existing finite Elevator/First Responder cases, qualified singleton arguments and unresolved Blocksworld limits |

## FrozenLake discovery and initial validation

| Study | Why consult it |
|---|---|
| [Original pilot](frozenlake/frozenlake-pilot-report.md) | Initial corner families, controls and fixed candidate evaluation |
| [Recovery routes](frozenlake/frozenlake-recovery-report.md) | Three-point fronts with finite and cyclic alternatives |
| [Abstract serial tradeoffs](frozenlake/serial-tradeoff-report.md) | Front-size motivation and the limits of the initial embedding |
| [Physical stages](frozenlake/frozenlake-stages-report.md) | Initial one-to-three-stage rectangular staircase validation |

## Composition arguments and generator details

| Study or technical note | Why consult it |
|---|---|
| [Staircase composition](frozenlake/frozenlake-stage-composition.md) | General front formula and boundary-slip argument |
| [Staircase scaling](frozenlake/frozenlake-scaling-report.md) | Larger stage-count and route-size probes |
| [Open-room construction](frozenlake/frozenlake-open-rooms-report.md) | Ports and initial connected open rooms |
| [Open-room composition](frozenlake/open-room-composition.md) | Argument for composing identical rooms |
| [Open-room follow-up](frozenlake/open-room-followup-report.md) | Four-room validation and heterogeneous AB control |
| [Parameterized room generator](frozenlake/frozenlake-room-generator.md) | Detailed geometry, limits and earlier generator interface |
| [Width-five invariant-cost family](frozenlake/frozenlake-width5-family.md) | Why added height leaves the optimal cost pairs unchanged |
| [Top-entry singleton](frozenlake/frozenlake-top-entry-report.md) | Port-placement control and its certificate |
| [Corner with outside bypass](frozenlake/frozenlake-corner-ports.md) | Height-dependent costs and composable finite tradeoffs |

## Calibration and diagnosis

| Study | Why consult it |
|---|---|
| [First staged calibration](frozenlake/frozenlake-calibration-report.md) | Initial height/stage ladders and resource boundaries |
| [Calibration follow-up](frozenlake/frozenlake-calibration-followup.md) | Intermediate heights, smaller open rooms and fronts through eleven points |
| [Policy-frontier memory diagnosis](frozenlake/frozenlake-memory-diagnostics.md) | Generated/retained counts and the evidence for compact policy storage |

## PRP checks and timing boundaries

| Study | Why consult it |
|---|---|
| [PRP on open rooms](frozenlake/prp-open-rooms-report.md) | Replayed policy quality and selected policy diagrams |
| [PRP width-five heights](frozenlake/prp-width5-report.md) | Why extra height did not challenge PRP's satisficing search |
| [Performance-suite timing comparison](comparisons/prp-performance-timing-report.md) | Startup, internal timers and first-proper-policy measurement limits |

Future rounds belong here until they warrant a consolidated milestone summary.
Keep all selected instances and failed runs visible in their original study.
