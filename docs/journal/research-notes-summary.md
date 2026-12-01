# Main takeaways from the BOAND* research notes

## Single-outcome determinization for MaxSum

**One outcome per action is enough to obtain a lower bound on worst-case cost.** Fix one of the original outcomes for each applicable action. If we follow a strong solution under those choices, we get one of the original policy's trajectories. The cheapest plan in the determinization costs at most as much as that trajectory, and the trajectory costs at most as much as the policy's worst case. An admissible classical heuristic for the determinization therefore also bounds the worst-case cost from below.

**Tollund and Torralba already prove the lower bound from a state.** They also prove consistency for worst-case updates over all the outcomes when the heuristic is consistent along the selected transitions. Their solver, BLDFS, provides a candidate comparison with AND*-worst on tasks that admit a strong solution. [Tollund and Torralba (2026)](https://doi.org/10.1609/aaai.v40i43.40964).

**The bound applies to partial policies.** MaxSum adds the cost already incurred along a trajectory to the estimate at its outgoing state and takes the maximum. The note proves that the result bounds the worst-case cost of every solution that extends the partial policy. It also proves that MaxSum is exact on solution policies. If the outcomes are fixed throughout search and the classical heuristic is consistent along those selected transitions, the MaxSum estimate cannot decrease when we add an action assignment.

**An infinite estimate still allows a cyclic solution.** A cost-one action that either reaches the goal or returns to the same state can be retried arbitrarily many times. The retry policy is a strong-cyclic solution with best-case cost 1 and unbounded worst-case cost. If we keep only the retry outcome, the deterministic task has no plan. Its infinite estimate rules out a completion with finite worst-case cost, while the retry policy remains a valid completion.

**For the extension.** Use the selected outcome only to compute the heuristic. Use all original outcomes when extending and checking policies. Keep the best-case heuristic separate because one chosen outcome can miss the cheapest trajectory. The proof establishes admissibility. Experiments would determine which outcomes to choose and whether the estimate improves runtime, memory use, or time to find the full Pareto coverage set. [Full research note](single-outcome-maxsum.md).

## MOLAO* and MOLRTDP as possible baselines

**The published methods keep enough pairs to cover all choices of weights.** They evaluate expected total costs and compute a convex coverage set. During search, a linear program looks for weights that make a candidate pair preferable to the alternatives. After search, the decision maker chooses weights that express a preference and uses those same weights at every state to extract a policy. BOAND* keeps one policy for every nondominated pair of best- and worst-case costs, including pairs that no weights select. For example, $(5,9)$ is nondominated among $(1,10)$, $(5,9)$, and $(6,6)$, but one of the outer pairs is always cheaper under a weighted sum.

**The published methods optimize expected costs.** Even if weights can select every nondominated best/worst pair, MOLAO*, iMOLAO*, and MOLRTDP use outcome probabilities to compute a weighted expected total cost. A weighted best/worst objective combines the cheapest and most expensive executions of one policy. Which executions determine those two costs can change with the policy.

**A best/worst adaptation must combine continuations of one policy.** When two branches meet at a shared state, both must assign the same action there. In the note’s acyclic example, both valid cost pairs can be selected by weights, yet combining the branches independently gives an unattainable pair. The adaptation must enforce agreement when combining continuations, including when pruning continuations with equal costs.

**We can recover the full Pareto coverage set from two searches.** First, find the Pareto coverage set among strong solutions. Then add one policy with the globally smallest best-case cost, using exact AND*-best over all valid policies. Remove dominated and duplicate pairs. Under positive costs, every genuinely cyclic solution has unbounded worst-case cost, so the added policy covers all the cyclic solutions. The note proves the decomposition. The published methods can handle cyclic policies under expected costs. For example, the retry policy above has expected cost 2 if both outcomes are equally likely, even though its worst-case cost is unbounded.

**For the extension.** Discuss the published methods in related work. The first optional experimental baseline is an iMOLAO*-inspired search for the Pareto coverage set among strong solutions, paired with exact AND*-best. Check both the strong-solution set and the combined result against exhaustive policy enumeration on small tasks before benchmarking. Include both searches when measuring time to certify the full set. An MOLRTDP adaptation would additionally need a rule for when its trials can certify completion. [Full research note](molao-molrtdp.md).

## Iterative baseline for the full Pareto coverage set

**Repeat exact searches with a tighter worst-case bound.** Start by minimizing best-case cost and breaking ties on worst-case cost. After recording a pair, require a strictly smaller worst-case cost for the next search. If the first policy has unbounded worst-case cost, the next search admits only finite worst-case costs.

**Certify completion.** Each feasible search yields a nondominated pair. Any remaining nondominated pair must have a strictly smaller worst-case cost. Stop when an exact search proves that no policy meets the next bound. Validate against exhaustive policy enumeration on small tasks and include every search, including the final one, in the runtime. [Journal research plan](research-plan.md#new-full-pcs-baseline-using-repeated-cost-bounds).

## Solution criteria and output choices

**Strong-only search.** Require a closed policy with no reachable cycle. The journal plan uses this setting for matched worst-case comparisons, including BLDFS if it passes validation.

**Pareto coverage and tied policies.** A Pareto coverage set keeps one policy per nondominated cost vector. Enumerating all Pareto-optimal policies also keeps distinct policies with equal vectors. The dominance proof will include a short remark on when equality permits pruning.

**Weak policies.** If the solution test permits possible failure, the planner needs rules for when a policy is complete and how failure affects its cost. The journal plan treats this extension as future work.

## Expected costs and MDPs

**Expected cost is monotone under policy extension.** Evaluate a partial policy up to its first goal or unassigned state. With fixed transition probabilities and nonnegative costs, the same outcomes give an execution prefix of every extension. The extension can only add cost. The expected prefix cost is therefore a lower bound and becomes exact on completed solution policies.

**Best and worst costs are extrema over transition probabilities.** For a fixed closed, proper FOND policy with positive action costs, vary the probabilities independently at each state–action pair over the original outcomes. The infimum of expected cost is the best case and the supremum is the worst case. The result also holds with strictly positive probabilities. For example, the unit-cost retry policy has expected cost $1/p$, which becomes unbounded as the goal probability $p$ approaches zero.

**The argument extends to deterministic policies in finite MDPs.** It supports two expected costs in a stochastic shortest-path problem, expected costs over a finite horizon, and nonnegative discounted costs. The resulting Pareto coverage set can answer expected-cost constraints within the same policy class. The note gives a small example where randomization improves a constrained optimum, so that broader policy class requires a separate treatment.

The [journal extension plan](research-plan.md) records how these results fit into the formalization, related work, and experiments.
