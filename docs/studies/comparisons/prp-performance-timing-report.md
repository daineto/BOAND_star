# PRP and BOAND* performance-suite timing probe

> Supporting study · [Study index](../README.md) · [Milestone summaries](../../README.md).

Three repetitions of the fixed 11-domain journal performance selection; one active planner at a time, seed 0, 30 seconds per invocation and 6,000,000 KB virtual memory. Planner order alternates by repetition. BOAND* uses direct FD/hmax; PRP uses the established configuration with its repair budget reduced to the common 30-second invocation cap. This is a separate timing probe, not a revision of either frozen campaign. Independent replay runs afterward under the same bounds.

| Instance | PRP proper exports | BOAND first wall s | PRP certification wall s | BOAND first search s | PRP certification search s | PRP final construction search s |
|---|---:|---:|---:|---:|---:|---:|
| beam-walk/p7 | 3/3 | 0.2571 | 1.8511 | 0.0161 | 1.6768 | 1.7069 |
| blocksworld-ex/p13 | 0/3 | — | — | — | — | — |
| chain-of-rooms/p24 | 3/3 | 0.2781 | 0.1194 | 0.0797 | 0.0505 | 0.0506 |
| doors/p8 | 3/3 | 0.3313 | 0.1001 | 0.1245 | 0.0374 | 0.0376 |
| elevators/p04 | 3/3 | 1.8363 | 0.0622 | 1.6387 | 0.0133 | 0.0135 |
| frozenlake/p19 | 3/3 | 0.3622 | 0.0754 | 0.1469 | 0.0104 | 0.0105 |
| islands/p16 | 3/3 | 1.5962 | 0.6533 | 1.3879 | 0.5741 | 0.5741 |
| mod_first_responders/p_2_2 | 3/3 | 0.2170 | 0.0555 | 0.0221 | 0.0101 | 0.0102 |
| st_tires/p08 | 3/3 | 0.2075 | 0.0957 | 0.0018 | 0.0151 | 0.0151 |
| tireworld/p06 | 3/3 | 0.2058 | 0.0937 | 0.0004 | 0.0102 | 0.0103 |
| tireworld-truck/p7 | 0/3 | 0.7860 | — | 0.5852 | — | — |

Coverage in every repetition: BOAND* 10/10 solvable instances, PRP 9/10. The unsolvable blocksworld case contributes zero first-policy coverage. Its PRP export is incomplete (reachable nongoal without an action); PRP tireworld-truck reaches the 30-second timeout without an export. These do not establish PRP unsolvability.

All values are medians. Wall time starts immediately before launching the planner invocation and includes startup and preprocessing. BOAND* emits an opt-in flushed message at acceptance of its first proper policy; its search statistic is the original internal timer. PRP timestamps the first existing “Marking policy strong cyclic.” message, before subsequent scoring/final evaluation. Search time for PRP starts at the wrapper’s search-launch message and includes binary startup/task loading. This boundary is broader than BOAND*’s search-loop timer.

PRP certification is an internal claim: we independently replay the final export, not a saved snapshot at the first certification. Accordingly, the certification times are provisional first-policy measurements. Missing certification is left unavailable; final construction is never silently substituted. Wrapper receipt timestamps can include output-delivery delays.

Among 9 matched successful cases, the geometric mean BOAND*/PRP ratio is 2.67 for first-policy wall time and 1.09 for the differently bounded search intervals. A ratio above one means PRP is faster. Coverage failures and the unsolvable instance are excluded from these ratios. These are comparisons of each planner’s returned policy, without equal quality/optimality guarantees.

| Instance | BOAND complete invocation s | PRP complete invocation s | PRP cost pairs | Relation to BOAND complete front |
|---|---:|---:|---|---|
| beam-walk/p7 | 0.2669 | 1.8927 | [(256, 999999)] | ['on_front'] |
| blocksworld-ex/p13 | 0.2508 | 6.4929 | [] | [] |
| chain-of-rooms/p24 | 0.3941 | 0.1223 | [(46, 69)] | ['on_front'] |
| doors/p8 | 0.3429 | 0.1211 | [(10, 10)] | ['on_front'] |
| elevators/p04 | 2.2107 | 0.0639 | [(13, 13)] | ['on_front'] |
| frozenlake/p19 | 0.7621 | 0.0766 | [(3, 999999)] | ['on_front'] |
| islands/p16 | 2.0041 | 0.6591 | [(5, 5)] | ['on_front'] |
| mod_first_responders/p_2_2 | 0.2731 | 0.0567 | [(2, 999999)] | ['dominated_by_boand'] |
| st_tires/p08 | 0.2236 | 0.0981 | [(3, 7)] | ['on_front'] |
| tireworld/p06 | 3.4478 | 0.0948 | [(2, 999999)] | ['on_front'] |
| tireworld-truck/p7 | 0.9906 | 30.0020 | [] | [] |

Changing PRP’s endpoint from final construction to first certification reduces the reported interval by a small amount here: final-construction medians are 0.01–1.80% longer than certification medians. Startup/preprocessing boundaries have a much larger effect on the aggregate comparison. Eight PRP policies match a Pareto pair; the first-responders policy has infinite worst cost and is dominated.

In cost pairs, 999999 is the infinity sentinel. Invocation completion is consistently measured but BOAND* completes its whole Pareto front, whereas PRP completes its satisficing process. It must not be labeled an equal-output speedup.

Per-repetition execution receipts, commands, stdout, costs, replay outcomes, hashes, native build metadata and min/max first-policy wall ranges are retained in the raw measurements and summary. Repetitions use the same seed to measure runtime variability, not seed sensitivity. Source and PRP executable hashes were checked unchanged at the end. One first-responders PRP invocation took 0.47 s versus 0.054–0.057 s in the other repetitions, largely before search; medians limit that outlier’s influence, but three repetitions provide limited statistical evidence.

Provenance correction: the original manifest’s descriptive PRP flag list retained the upstream 600-second repair-budget default. All 33 executed PRP request files specify both a 30-second repair budget and a 30-second invocation limit. The original manifest/source snapshot remains intact; `manifest-flags-audit.json` records the correction, and the runner was corrected after execution.

Raw evidence: `runs/prp_performance_timing/2026-10-15T13-53-44Z`. Reproduce with `PYTHONHASHSEED=0 .venv/bin/python -m analysis.prp_performance_timing`, then `.venv/bin/python -m analysis.prp_performance_timing_report RUN_DIRECTORY`.
