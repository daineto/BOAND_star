# BOAND* journal extension research plan

## 1 Scope and contribution

The journal extension of *Cost-Optimal FOND Planning as Bi-Objective Best-First Search* has three aims. Complete the formal treatment where the conference paper gives proof sketches or leaves assumptions implicit. Extend the related work to methods from the MDP literature whose search mechanisms could carry over to FOND planning. Expand the experiments using the improved implementation and a benchmark suite with more non-singleton fronts.

The central problem remains computing a Pareto coverage set (PCS) for state-based FOND policies. It contains one solution policy for each nondominated pair of best- and worst-case costs. Changes to the objective, fairness assumptions, or policy class belong to separate extensions.

The conference paper supplies the bi-objective formulation, BOAND*, policy-cost heuristics, correctness arguments, and an empirical comparison with AND*-best and AND*-worst. That comparison already reports coverage, runtime, and the cost each AND* solution did not optimize. The journal version will extend it on the richer benchmarks and prioritize a new comparison with repeated cost-constrained searches that compute the full PCS. It will also assess whether applying single-outcome determinization within MaxSum improves BOAND*.

### Current status

| Component | Status | Consequence for this plan |
| --- | --- | --- |
| Conference paper | Published at ICAPS 2025 | Use the camera-ready paper as the reference for formulations and experiments. |
| Single-outcome worst-case heuristic | Theorems 1 and 2 of Tollund and Torralba prove state-level admissibility and consistency. The MaxSum note treats partial policies and cyclic completions. | Cite both prior results and test the partial-policy heuristic in full-PCS search. |
| BLDFS worst-case solver | The full paper and public artifact record have been checked. The solver has yet to be run on our tasks. | Test it against AND*-worst on tasks with strong solutions before including it in the timing comparison. |
| MOLAO* and MOLRTDP | The assessment identifies what must change to compute our PCS and proves how to recover it from the PCS among strong solutions | Include both methods in the related work. If we prototype a baseline, start with iMOLAO*-style search for strong solutions and combine it with exact AND*-best. |
| Improved implementation | The Fast Downward backend, performance measurements, and comparison with PRP are documented on this branch. | Use matched settings to measure the effects of implementation and algorithm changes. [Performance report](../performance-report.md) · [PRP comparison](../prp-comparison-report.md) |
| FrozenLake domain | The stage construction gives a way to vary front size. Pilot results document fronts of up to nine cost pairs. | Certify the final suite and record the generator settings for each instance. [Scaling report](../frozenlake-scaling-report.md) |
| Richer benchmark suite | Approximately 200 instances are being prepared, with approximately two-thirds intended to have fronts of size at least two | Treat these figures as design targets until the suite and front labels are certified. |

## 2 Axis one Formalization and complete proofs

### Essential work

**Definitions and assumptions.** Give a common definition of initial-state reachability, frontier states, finite and infinite executions, and policy extension. Handle the empty policy and an initially satisfied goal explicitly. State the finite-state and positive-cost assumptions, the state-based policy restriction, and the stopping convention at goals. Distinguish strong solutions from genuinely cyclic solutions within the strong-cyclic solution class.

**Unbounded cost and feasibility.** Define worst-case cost using a supremum and explain why ordinary fairness permits unbounded finite execution costs. Decide whether to use ordinary extended costs or retain the conference paper's symbolic cyclic value. In either representation, distinguish unbounded worst cost from a proven absence of a solution. Explain why assigning the same unbounded worst cost to different positive-cost cycles follows from this objective. Distinguishing their cycle structures requires a different criterion or stronger environmental assumptions.

**Heuristic properties.** State admissibility against every valid solution completion of a partial policy, exactness on solutions, and any consistency property needed by search or pruning. Supply full proofs for BlindBest, BlindWorst, SumMin, MinSum, and MaxSum, including cyclic cases. Correct any reversed statement about the dominance of MinSum over SumMin. Avoid using admissibility for an incomplete policy as though it were a bound on that partial policy's uncompleted execution cost.

**Algorithmic guarantees.** Replace proof sketches with a dependency-ordered set of lemmas and complete proofs of termination, validity of returned policies, preservation of all nondominated cost vectors, and removal of duplicate vectors. Make the frontier invariant explicit. Justify lexicographic extraction and each pruning rule, including equality cases and infinite values. Separate the unset-incumbent state from a legitimate infinite cost. Specify how a closed but improper policy is rejected without attempting to select a nonexistent outgoing state.

**Remark in the dominance proof.** Give the pruning rule for enumerating all Pareto-optimal policies. Explain how strict dominance preserves distinct policies tied at a nondominated cost vector and identify the tie case in the lexicographic check.

**Independent correctness validation.** Use exhaustive policy enumeration on small explicit tasks as an oracle. Compare complete cost-vector sets, rather than only checking individual returned policies. Include disconnected cycles, reachable cycles, deadlocks, reconvergent paths, equal vectors, cyclic-only solvable tasks, mixed strong and cyclic solutions, and unsolvable tasks. Test both objective orderings. Match every new pruning or representation change with a preservation argument and a targeted oracle check.

### Single-outcome determinization

Tollund and Torralba fix one outcome per action label. Their Theorem 1 proves admissibility for the state-level worst-case optimum. Their Theorem 2 proves that a classical heuristic consistent on the chosen transitions is consistent for their worst-case updates over all outcomes [R7, p. 36431]. Our MaxSum note applies the bound to partial policies by adding the cost of each trajectory to the estimate at its outgoing state. It proves admissibility against every solution completion and gives a sufficient condition for the estimate to remain nondecreasing as the policy is extended. It also explains why an infinite estimate can be admissible when a genuinely cyclic solution can still complete the policy.

The proposed journal contribution is the treatment within BOAND*: a proof for partial policies, a retry example explaining infinite estimates, and a comparison of their effect on full-PCS search. Use all original outcomes when constructing, evaluating, and checking policies. Keep the best-case heuristic separate because selecting one outcome can miss the cheapest trajectory. Whether the exact-distance ordering carries over to a particular classical heuristic remains a separate question.

### Optional formal extensions

Generalization to more than two objectives, history-dependent policies, zero-cost cycles, alternative cyclic-cost criteria, and bounded fairness are optional. Include them only if they support a focused additional result. Cost-preserving policy equivalence or pruning is also optional; equivalence for solvability or policy size does not automatically preserve execution costs.

## 3 Axis two Related work and possible baselines from the MDP literature

The MOLAO* and MOLRTDP assessment identifies two ideas we can reuse: where to expand the search graph and which estimates to update afterward. A baseline for BOAND* must also evaluate the best and worst trajectories of each state-based solution policy and return the complete PCS. [MOLAO* and MOLRTDP research note](molao-molrtdp.md).

### Essential reading and comparison

**Heuristic search for stochastic shortest paths.** Review LAO* and LRTDP for their treatment of cyclic policies, selective state exploration, policy evaluation, and termination tests [R1, R2]. These provide algorithmic mechanisms to investigate. Their stochastic cost models and convergence assumptions must be compared with adversarial outcome evaluation before proposing an adaptation.

**Multi-objective probabilistic planning.** MOLAO* and MOLRTDP take the expected total cost for each objective. They compute a convex coverage set, which contains an optimal policy for every choice of nonnegative weights with at least one positive weight. One fixed choice gives a single-objective problem and can yield tied optima. BOAND* keeps every nondominated pair of best- and worst-case costs, including pairs that no choice of weights selects. Use the note's example of $(1,10)$, $(5,9)$, and $(6,6)$ to explain why the middle pair must appear in our PCS. [R3].

**Robust MDPs.** Iyengar's robust dynamic programming formalizes ambiguity over transition distributions and identifies rectangularity conditions supporting robust dynamic programming [R4]. Investigate a support-based adversarial formulation for the worst-cost coordinate, and identify the assumptions required for undiscounted goal-reaching problems. This is a candidate semantic connection to prove, not a blanket equivalence between robust MDPs and fair strong-cyclic FOND planning.

**Worst-case FOND planning.** Tollund and Torralba use single-outcome determinization and dominance pruning in Bounded Learning Depth-First Search (BLDFS), implemented in probFD [R7]. They search for strong, acyclic solutions to minimize worst-case cost under adversarial outcomes. On our positive-cost tasks, that is the same finite optimum AND*-worst must find whenever a strong solution exists. A task with only genuinely cyclic solutions has no finite worst-case optimum, even though BOAND* can return a valid PCS.

**Recent policy-space FOND methods.** Update the discussion of AND* and policy equivalence using the current Messa and Pereira journal treatment [R5], rather than relying solely on its earlier preprint. Compare the objective preserved by each equivalence or concretization result before considering its use in cost-sensitive BOAND*. Retain the BOA* comparison for the origin and limits of efficient bi-objective dominance checks [R6].

### What an adaptation must preserve

**The best and worst trajectories must follow the same policy.** For a fixed policy, compute the best case by taking the minimum over outcomes and the worst case by taking the maximum. During search, if two branches meet at a shared state, both continuations must assign the same action there. The note gives an acyclic example where choosing those actions independently produces a cost pair that dominates both achievable pairs. A prototype can store the policy assignments that produce each pair and combine only continuations that agree. Any pruning rule must preserve the required pairs, even when two continuations have equal costs but use different actions.

**A cyclic solution can have unbounded worst-case cost.** A finite cap on worst-case cost can exclude valid strong-cyclic solutions. Use the retry example to show how expected cost can be finite while worst-case cost is unbounded. An adapted method must check whether the selected policy is closed and proper, and give a rule for deciding when every nondominated pair has been found. Small changes in the current estimates alone do not justify that decision.

### Proposed baseline using strong solutions

The note proves that the full PCS can be obtained by computing the PCS **among strong solutions**, adding **one best-case-optimal solution over all valid policies**, and removing dominated and duplicate pairs. With positive action costs, every genuinely cyclic solution has unbounded worst-case cost. If the added solution is strong, it weakly dominates every cyclic solution. If it is cyclic, it has the smallest best-case cost among cyclic solutions and weakly dominates them all. Any tie for the global minimum best-case cost can be broken arbitrarily.

An optional MDP-inspired candidate is a small explicit-state solver based on iMOLAO*. Use its approach to choosing where to expand and update estimates, while checking that continuations agree at shared states. The solver must compute the PCS among strong solutions or establish that there are no strong solutions. An exact AND*-best run over the full solution class supplies the added policy or establishes that the task has no solution. Compare the combined runtime with BOAND* once both searches have been validated. Prioritize the repeated cost-constrained searches in Section 4 for the first new full-PCS comparison.

An MOLRTDP-inspired version remains optional. Its trials can choose which states to visit and update, while the policy-cost computation still considers every outcome. Pursue it once the way we combine policies is practical and a rule for marking states as solved can be justified.

### Roles in the experiments

| Candidate | Proposed role | Admission condition |
| --- | --- | --- |
| Tollund and Torralba's BLDFS | Candidate for the worst-case-only comparison with AND*-worst | Validate the authors' implementation on common inputs, including non-unit costs. |
| iMOLAO*-inspired search plus exact AND*-best | Optional MDP-inspired solver for the full PCS | Prove the rules for combining and pruning continuations and for certifying the PCS among strong solutions. Check the combined result against exhaustive enumeration. |
| Unmodified expected-cost SSP or MOSSP method | Optional comparison of policies chosen by different objectives | Supply justified probabilities, report the stochastic objective, and evaluate the returned policies by best- and worst-case cost. |
| Exhaustive enumeration of state-based policies | Independent reference on small instances | Enumerate all relevant policies, check validity, and compute all nondominated pairs. |

The literature comparison is essential. Include the proposed baseline in the main experiments if it can certify the same PCS and can run on a useful subset of instances. Otherwise, retain exhaustive enumeration as the exact reference on small tasks and report what remains open about the adaptation.

## 4 Axis three Benchmarks and experimental analysis

### Benchmark design and certification

Retain the original benchmark families for continuity and add the richer suite being prepared. Decide whether the approximately 200-instance target denotes the new suite or the complete evaluation collection, and record the decision in the manifest. Report original and newly generated collections separately, as well as any combined totals.

For FrozenLake, specify action outcomes, applicability, costs, goals, slipping, failure states, and termination. Explain any differences from the probabilistic reinforcement-learning environment of the same name. Success under a reward or success-probability objective does not by itself establish a FOND solution under the retained transition support.

Define front size as the number of distinct nondominated best/worst cost vectors over the chosen solution-policy class. It is not the number of policies, recorded incumbents, or vectors returned before a resource limit. A set of incomparable feasible policies is insufficient to certify a non-singleton front: an undiscovered policy might dominate all of them.

Certify front sizes by independent complete enumeration on small instances, a proven generator construction, or a complete exact computation with recorded evidence. Distinguish analytic guarantees, computational certificates, and unverified targets. Where the main solver supplies labels, validate a meaningful independent subset and make that dependence explicit. A timed-out run with one returned vector does not certify a singleton front.

Vary front cardinality alongside state-space size, action branching, outcome branching, cost heterogeneity, reconvergence, and cyclic structure. Use controlled FrozenLake families to separate these factors as far as the generator permits. Include singleton instances and cyclic-only solvable instances as controls. Use front-size bins beyond merely one versus two; choose attainable bins after generator validation and before final comparisons.

Under positive costs and the retained objective, all genuinely cyclic solutions have unbounded worst cost. At most one distinct vector with unbounded worst cost can be nondominated, because among such vectors only the minimum best cost survives. Tasks solvable only by cyclic solutions therefore have singleton cost fronts. Use this consequence when designing and checking non-singleton instances.

Freeze generator versions, seeds, generation parameters, cost models, instance hashes, solvability labels, and certification status. Separate development instances from final evaluation instances. Choose the suite using stated structural and front-size targets rather than relative solver performance; disclose any rejection or filtering procedure. The enriched distribution is a deliberate stress test, so report conclusions separately from those on legacy domains.

### Essential baseline set

1. Original BOAND* configurations, or a documented reconstruction if the archived version cannot be run. Preserve the conference objective semantics and limits when testing reproducibility.
2. The improved implementation with both lexicographic objective orderings. Isolate engineering changes from changes to heuristics, pruning, or policy semantics.
3. Repeat the ICAPS comparison with AND*-best and AND*-worst, including the original analysis of the cost each solver did not optimize. Extend it to the richer benchmarks. Report time to a first valid solution, time to certify the single-objective optimum, and time to certify the full PCS as separate measures.
4. Lexicographic best-then-worst and worst-then-best comparators, where feasible. These identify the extreme preferred vectors and control for arbitrary tie-breaking in a single-objective solver; they do not enumerate the entire frontier.
5. Exhaustive policy enumeration on the small-instance subset. Use it to compare the full sets of nondominated pairs and, if the iMOLAO*-inspired solver is developed, to check its PCS among strong solutions separately.

### New full PCS baseline using repeated cost bounds

Start by minimizing best-case cost among all valid solutions and break ties by minimizing worst-case cost. Record the resulting pair. Then run the same search again, allowing only policies whose worst-case cost is strictly smaller than in the last recorded pair. Repeat until a search certifies that no valid policy meets the bound. The first search has no worst-case bound and may return a cyclic policy with unbounded worst-case cost. If that happens, the next search requires a finite worst-case cost.

Each search produces a globally nondominated pair because it minimizes the best case and then the worst case among the policies satisfying the bound. Any policy that dominates this pair would also satisfy the bound. After recording the pair, every remaining nondominated pair in that search must have a strictly smaller worst-case cost. Otherwise, the recorded pair is at least as good in both costs. Thus, exact constrained searches enumerate the full PCS. Spell out the stopping rule for empty and singleton fronts. A resource limit leaves the PCS incomplete unless completeness has already been certified.

Prototype this baseline using existing policy-space search. A worst-case lower bound can prune a partial policy if it is at least as large as the strict upper bound, because every solution completion has worst-case cost at least that high. Test pruning with both finite and unbounded values, and compare the results with exhaustive enumeration on small tasks before larger runs. Use the same total time and memory limits as BOAND*, counting all searches, preprocessing, and the final search that establishes there is no further pair. Report the number of searches and when each pair was found. If we also report weighted-sum results, state the weights and the pairs they select. Some nondominated pairs can be missed even if every possible weight is considered.

For the proposed iMOLAO*-inspired baseline, start with small tasks that include branches meeting at a shared state, nondominated pairs that no weights select, deadlocks, tasks with only cyclic solutions, and tasks with both strong and genuinely cyclic solutions. Check agreement with exhaustive enumeration before larger runs. Report the time to find a first valid solution and the time to certify the full PCS separately. Include the time for both the strong-solution search and the AND*-best run in the full PCS comparison.

### BLDFS comparison for worst-case cost

Use a strong-only experimental setting for matched worst-case comparisons. Require closed policies without reachable cycles.

Use the [authors' artifact](https://zenodo.org/records/17611158) to run BLDFS on the same positive-cost tasks as AND*-worst. The paper reports unit-cost experiments, so first check a small unit-cost task and a small non-unit-cost task against exhaustive policy enumeration. Verify that the input conversion preserves the goals, all outcomes, and the action costs. Also check the retry example to distinguish a solver certifying that no strong solution exists from a task having no FOND solution. Separate such cases from timeouts and report cost and runtime comparisons on tasks that admit strong solutions.

Use common time and memory limits and count time for grounding and dominance preprocessing consistently. The main comparison measures time to certify one worst-case optimum. If reporting the best-case cost of a returned BLDFS policy, reconstruct the policy on the original task when outcome pruning is used and evaluate it with all original outcomes. The authors' pruning preserves the optimal worst-case value, and removing outcomes can change which trajectory determines the best case. Keep this comparison separate from the two solvers that compute the full PCS.

### Essential experiment groups

| Question | Required comparison or analysis | Main evidence |
| --- | --- | --- |
| What changes with the improved implementation | Original or reconstructed version versus new version with matched algorithmic settings | Runtime, peak memory, expansions, and verified vector-set agreement. |
| How does complete-front computation scale | Controlled families across certified front sizes and structural difficulty | Time to certified completion, completion coverage, and cost-vector counts; separate time to first policy. |
| How does repeated search compare with BOAND* | Use the same tasks and limits for both full-PCS solvers after validating the repeated-search baseline | Agreement of complete sets, total time to certify the PCS, completion coverage, and number of constrained searches. |
| Does heuristic computation pay off | Blind versus informed, including both single-objective and bi-objective runs | Coverage, expansions, total heuristic time, cost per expansion, and memory. |
| Why does LM-cut behave differently from hmax | Matched configurations and explicit timing instrumentation | Expansion reduction versus preprocessing and evaluation overhead; no assumed speedup from the new implementation. |
| Why do SumMin and MinSum differ | Evaluate both on a common set of partial policies | Equality/strict-difference frequencies, bound gaps where certified completions are available, and goal-reaching-frontier status. |
| Does a single-outcome worst heuristic help | All-outcome versus fixed single-outcome versus their maximum | Bound values, infinities, heuristic overhead, expansions, runtime, memory, and complete-front coverage. |
| When does bi-objective search improve policy choice | Single-objective outputs evaluated against certified fronts | Secondary-cost improvements, dominated outputs, and finite versus unbounded worst cost, split by domain. |
| What causes incomplete runs | Every algorithm and heuristic configuration | Separate timeouts, memory-outs, unsupported input, implementation failures, and certified unsolvability. |

For the SumMin/MinSum study, use a shared partial-policy sample or replayed states so different search orders do not confound the comparison. Cross-tabulate agreement with whether the frontier already contains a goal. The observation that SumMin loses its heuristic contribution in that case is analytical; how much this explains runtime requires measurement.

For front-size scaling, do not infer a causal effect from pooled correlations alone: front size can co-vary with state-space size and branching. Use matched generator settings where possible and label remaining associations as such.

### Experimental protocol and reporting

Use fixed versions, equal per-run CPU and memory limits, a common machine configuration, and recorded preprocessing costs. State whether grounding and heuristic preparation are included. Use repeat runs where runtime variability or randomization matters; publish seeds and summarize variation. Preserve raw observations and analysis scripts.

For each domain and suite, report instance counts, feature support and exclusions, solved/unsolved status, strong-solvability status when certified, front-size distribution, and certification coverage. Report cyclic-only counts only when justified by a certificate; a timeout is unknown. A completely solved singleton front with unbounded worst cost can certify cyclic-only solvability under the retained semantics, but singleton cardinality alone cannot.

Report when a solver finds a first valid solution, when a single-objective solver certifies its optimum, and when a full-PCS solver certifies the complete front. Track intermediate cost pairs where available and compare them with independently certified fronts. Label their status clearly. Keep infinite costs categorical in plots; do not substitute arbitrary large finite numbers into averages or hypervolume measures. Any optional quality indicator needs a stated reference set and treatment of infinity.

Use domain-level and front-size-level breakdowns, explicit axis units, density-aware plots for overlapping points, and distinct markers or categories for resource failures. Explain the denominator of every coverage or quality percentage. Reconcile all table counts with the manifest, including the apparent ICAPS IcyGrid count inconsistency, before reusing results.

## 5 Checks against the conference treatment

- Specify the reachable domain of a partial policy, the treatment of closed improper policies, and the assumptions that make the worst-case cost unbounded for reachable cycles.
- Prove admissibility for every valid completion and exactness on solution policies. State which properties each pruning rule needs.
- Report certified front sizes and cyclic-only counts per domain. Record unsupported features and exclusions, and reconcile instance counts with the manifest.
- Extend the one-policy comparisons with timing to certify an optimum and secondary-cost comparisons by domain. Use the repeated-bound searches to compare methods that certify the full PCS.
- Measure whether fewer expansions with LM-cut compensate for its evaluation cost. Report resource failures and the effect of changing each major search setting.

## 6 Coordination and sequence

1. **Agree on semantics and outputs.** Freeze the policy class, objectives, infinity representation, and front-completion criterion. Specify a run record containing version, instance hash, configuration, objective order, timings, memory, expansions, heuristic statistics, termination reason, and returned policies with vectors. Record partial-output timestamps and distinguish feasibility checks from global nondominance certificates.
2. **Complete the formal and literature work.** Resolve the proof dependencies and check the items in Section 5. Use the MOLAO* and MOLRTDP assessment and distinguish Tollund and Torralba's state-level theorems from the MaxSum proofs for partial policies. Specify the exact search and stopping rules for the repeated-bound baseline.
3. **Validate the implementation and generator.** Compare BOAND* and the repeated-bound baseline with exhaustive enumeration on small tasks, verify the single-outcome substitution if included, and certify representative generator families. Check BLDFS on matched unit- and non-unit-cost inputs before benchmarking. If pursuing the optional iMOLAO*-inspired solver, check its results both among strong solutions and after adding the AND*-best solution. Record which target front sizes are proved and which remain computationally inferred.
4. **Freeze the evaluation suite.** Finalize the approximately 200-instance target, the intended non-singleton proportion, legacy-suite inclusion, seeds, exclusions, and certification metadata. Keep development cases separate.
5. **Run explanatory pilots and finalize the protocol.** Check instrumentation, attainable front-size ranges, resource limits, and baseline behavior. Set the final analysis plan before running the main comparative study.
6. **Run the full study and assemble evidence.** Produce validated tables, plots, full proofs, a compatibility summary, and an explicit conference-to-journal contribution comparison. Begin manuscript drafting after assessing this package.

No fixed calendar is imposed here. The critical dependencies are semantic agreement before correctness claims, certification before front-size claims, and matched configurations before attributing implementation gains.

## 7 Essential scope and optional additions

The essential work covers complete proofs, related work in stochastic and adversarial planning, the improved implementation, the validated richer suite, and the experimental follow-up. Repeat the existing one-policy comparisons and prioritize a full-PCS comparison using repeated cost bounds. The single-outcome study can add a proof and evidence for its use in MaxSum once the relation to prior work and the implementation's treatment of cyclic solutions are clear.

Optional directions include iMOLAO*-style search for the PCS among strong solutions, combined with exact AND*-best. An MOLRTDP adaptation is a follow-up if this approach is practical. Other options include new cost-preserving pruning, a general MOAND* algorithm, approximate or anytime frontier methods, constrained preference queries, alternative cycle metrics, and oversubscription planning.

**Future work.** Extend the solution criterion to weak policies and define how possible failure affects policy costs and pruning.

Before submission, assess whether the new evidence changes what can be concluded relative to ICAPS: complete correctness under explicit assumptions; a precise relationship to compatible stochastic or robust methods; measured behavior on certified larger fronts; and explanations for heuristic and implementation effects. Additional benchmark counts or implementation speed alone do not guarantee an adequate journal extension. The contribution comparison must identify concrete additional results and analyses without implying that any journal acceptance threshold has already been met.

## 8 Sources and working references

### Conference paper and accompanying notes

- Aineto, D., and Scala, E. (2025). *Cost-Optimal FOND Planning as Bi-Objective Best-First Search*. ICAPS. [Conference paper](https://ojs.aaai.org/index.php/ICAPS/article/view/36110).
- [Single-outcome determinization research note](single-outcome-maxsum.md).
- [MOLAO* and MOLRTDP research note](molao-molrtdp.md).
- [BOAND* performance report](../performance-report.md) · [FrozenLake scaling report](../frozenlake-scaling-report.md).

### Primary literature for the planned comparison

- **R1.** Hansen, E. A., and Zilberstein, S. (2001). *LAO\*: A heuristic search algorithm that finds solutions with loops*. Artificial Intelligence 129, 35–62. [Paper](https://ai.dmi.unibas.ch/research/reading_group/hansen-zilberstein-aij2001.pdf).
- **R2.** Bonet, B., and Geffner, H. (2003). *Labeled RTDP: Improving the Convergence of Real-Time Dynamic Programming*. ICAPS. [Paper](https://ai.dmi.unibas.ch/research/reading_group/bonet-geffner-icaps2003.pdf).
- **R3.** Chen, D., Trevizan, F., and Thiébaux, S. (2023). *Heuristic Search for Multi-Objective Probabilistic Planning*. AAAI. [Author manuscript](https://arxiv.org/html/2303.14363v1); [publisher DOI](https://doi.org/10.1609/aaai.v37i10.26409).
- **R4.** Iyengar, G. N. (2005). *Robust Dynamic Programming*. Mathematics of Operations Research 30(2), 257–280. [Publisher record](https://pubsonline.informs.org/doi/abs/10.1287/moor.1040.0129).
- **R5.** Messa, F., and Pereira, A. G. (2026). *Planning with Uncertainty: Symmetries, Policy Inference, and Solution Compression*. Artificial Intelligence. [Author manuscript, version 2](https://arxiv.org/html/2403.19883v2).
- **R6.** Hernández, C., et al. (2023). *Simple and efficient bi-objective search algorithms via fast dominance checks*. Artificial Intelligence 314, 103807. [Publisher DOI](https://doi.org/10.1016/j.artint.2022.103807).
- **R7.** Tollund, R. G., and Torralba, Á. (2026). *Dominance Pruning and Heuristics in Optimal Adversarial Non-Deterministic Planning*. AAAI 40(43), 36429–36437. [Publisher DOI](https://doi.org/10.1609/aaai.v40i43.40964) · [Artifact](https://zenodo.org/records/17611158).

These references identify the initial comparison set. The MOLAO* and MOLRTDP note supplies the first assessment. Further literature review will identify which other methods can be compared on the same problem and which require changes to their objectives or policy class.
