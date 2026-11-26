# Upstream FOND domain screening

> Supporting study · [Study index](../README.md) · [Earlier tradeoff screening](icaps-tradeoff-screen.md).

The upstream collection confirms close correspondence with nine of our eleven
ICAPS domain encodings, but this bounded screen finds **no additional
nonsingleton front**. Existing finite tradeoffs in Elevators and our modified
First Responders, plus the separately constructed witnesses, remain the best
current candidates. The upstream collection supplies additional inputs worth
retaining as possible difficulty controls; it does not remove the qualifications
on our broader Beam Walk, Doors and Chain of Rooms constructions.

## Provenance and domain correspondence

Inspected on 26 November 2026 at revision
`94c680161da488071429f0f83c60f7a300f2fb8c` of
[AI-Planning/fond-domains](https://github.com/AI-Planning/fond-domains/tree/94c680161da488071429f0f83c60f7a300f2fb8c).
Content agreement supports correspondence, not proof that this repository was
the original download source. All upstream files stay in an ignored checkout;
the frozen ICAPS collection and published results are unchanged.

| Our domain | Upstream directory | Domain comparison | Upstream problems / byte-identical problems already local |
|---|---|---|---:|
| Beam Walk | `beam-walk` | Byte-identical | 11 / 11 |
| Exploding Blocksworld | `blocksworld-ex` | Byte-identical | 15 / 15 |
| Chain of Rooms | `chain-of-rooms` | Byte-identical | 10 / 3 |
| Doors | `doors` | Byte-identical | 15 / 15 |
| Elevators | `elevators` | Byte-identical | 16 / 16 |
| Islands | `islands` | Byte-identical | 60 / 30 |
| Tireworld Truck | `tireworld-truck` | Byte-identical | 74 / 20 |
| Deterministic-repair Tires | `st_tireworld` | Identical tokens after comments, whitespace and case normalization | 14 / 14 |
| Retrying Tireworld | `tireworld` | Identical tokens after comments, whitespace and case normalization | 16 / 16 |
| Modified First Responders | No identical counterpart | Substantive local variant | — |
| FrozenLake | No directory | Absent from this pinned collection | — |

The nine matched groups contain **91 files not byte-identically present locally**:
seven Chain of Rooms inputs (`p40` through `p100`), thirty Islands inputs and
fifty-four Truck inputs. This is an input inventory, not 91 new tradeoff cases.
Our Chain of Rooms collection also contains intermediate sizes absent upstream.

Our First Responders encoding removes the fire subsystem and fire restrictions
on medical driving, renames loading/unloading and on-scene treatment actions,
and adds `reanimate`. Upstream `st_first_responders` has deterministic hospital
care but no such reanimation action. It must not silently replace our domain
or inherit its expected fronts. The other upstream responder variants likewise
have no exact or normalized-token domain match in the initial repository-wide
comparison.

## Generators and restrictions

Among the nine matched upstream directories, the only problem generator source
is
[ProblemGeneratorChainOfRooms.java](https://github.com/AI-Planning/fond-domains/blob/94c680161da488071429f0f83c60f7a300f2fb8c/benchmarks/chain-of-rooms/ProblemGeneratorChainOfRooms.java).
It varies the number of rooms from 10 to 100 in steps of 10, producing a directed
chain, initially dark rooms and a visit-all goal. It provides a size ladder,
not a topology or tradeoff parameter. The singleton argument in the earlier
study applies, giving `(2(n−1),3(n−1))` under those initial conditions.

The upstream Beam Walk inputs use the linear-beam structure and starting ladder;
the Doors inputs use the directed corridor. Our branching beam with additional
ladders and our returning door corridor remain broader constructions. The
upstream Islands goals retain `person-alive`, preserving the earlier structural
singleton argument. Larger instances alone do not overcome those restrictions.

The two additional Truck cases selected below have an active truck, one initially
available tire and a bidirectional linear road with one spiky segment. They
exercise logistics absent from our earlier inactive-truck witness, but both
have singleton fronts. The remaining additional Truck inputs are candidates,
not established singleton or tradeoff cases.

## Bounded checks

The first pass checks the two smallest files by byte size, then filename, in
each of the nine matched groups. These 18 selections deliberately include
existing small controls. The independent original-PDDL oracle completed 11;
seven exceeded bounds and remain unknown.

| Domain | Inputs | Exact fronts or limitation |
|---|---|---|
| Beam Walk | `p1`, `p2` | `{(4,∞)}`, `{(8,∞)}` |
| Exploding Blocksworld | `p04`, `p01` | Both bounded out |
| Chain of Rooms | `p10`, `p20` | `{(18,27)}`, `{(38,57)}` |
| Doors | `p1`, `p2` | `{(3,3)}`, `{(4,4)}` |
| Elevators | `sample`, `p02` | `{(7,7)}`, `{(8,8)}` |
| Islands | `p1`, `p2` | Both `{(3,3)}` |
| Deterministic-repair Tires | `p03`, `p02` | Both bounded out |
| Retrying Tireworld | `sample`, `p01` | `{(1,1)}`; `p01` bounded out |
| Tireworld Truck | `p11`, `p9` | Both bounded out |

The Truck follow-up selects **`p34` and `p35`**, the two additional inputs with
one active tire and smallest byte size, breaking ties by path. Both complete the
independent oracle and native FD/LM-cut search:

| Input | Complete front | Exported policies | Original-PDDL replay |
|---|---|---:|---|
| Truck `p34` | `{(11,12)}` | 1 | Valid |
| Truck `p35` | `{(13,14)}` | 1 | Valid |

Across both passes, **13 of 20 independent references complete**, all singleton;
seven are unknown. The two new planner searches agree with their exact references.
This sample cannot establish absence of other upstream tradeoffs. Exploding
Blocksworld remains unresolved, and the already known finite Elevator `p06`
front `{(20,27),(22,22)}` is unaffected by smaller Elevator controls being
singletons. No new PRP comparison or full campaign was run.

## Reproduction and artifacts

The inventory and reference-only first pass are implemented in
[`analysis/fond_upstream_screen.py`](../../../analysis/fond_upstream_screen.py).
The command requires a clean checkout at the pinned revision, refuses output
overwrite, records input/source hashes and source copies, and rechecks them
at completion:

```bash
git clone https://github.com/AI-Planning/fond-domains.git outputs/fond-domains-upstream
git -C outputs/fond-domains-upstream checkout 94c680161da488071429f0f83c60f7a300f2fb8c
PYTHONHASHSEED=0 .venv/bin/python -m analysis.fond_upstream_screen \
  outputs/fond-domains-upstream outputs/fond-upstream-screen/screen-final.json --probe
```

References run sequentially in children capped at 6,000,000 KB virtual memory,
10 seconds wall time, two seconds per graph/oracle phase, 2,000 reachable states,
100,000 candidate bindings and 20,000 favorable-path nodes. Hard wall limits
also cover parsing and operations outside cooperative phase checks. Limits
produce unknown results, never partial certified fronts or unsolvability.

First-pass artifacts: `outputs/fond-upstream-screen/screen-final.json` and
`screen-final-source/`; the earlier `screen.json` remains as discovery evidence.
The initial repository-wide byte/token inventory is in `inventory.json`.
The Truck follow-up is in `runs/fond_upstream_screen/2026-11-26-truck/`, with its
manifest, independent oracle graphs/witnesses, source snapshot, execution
requests, raw output, completion statistics and replay. Its exact driver is
saved as `source/followup.py`, with the original discovery copy at
`outputs/fond-upstream-screen/followup.py`.

The follow-up uses one worker, 30 seconds per planner, 6,000,000 KB/job,
`PYTHONHASHSEED=0`, the existing `bw` FD/LM-cut settings, and separate original-PDDL
replay bounded at 120 seconds. No planner code changed. Six existing generator
and original-replay unit tests passed. These observations establish costs and
properness; they are not repeated performance comparisons.

## Benchmark recommendation

Keep the earlier finite-pair candidates and existing Elevator/First Responder
examples as the basis for a mixed quality suite. Include Truck `p34` or `p35`
only if an active-logistics singleton control is useful. Do not add large
upstream inputs solely to increase the instance count. A further bounded Truck
screen could inspect the other 52 additional inputs if active logistics becomes
a priority. Broader topologies should remain explicitly identified in any new
collection. No combined multi-domain suite is frozen by this study.
