# Single-outcome determinization for worst-case heuristics

Research note — 26 November 2026

## Why one outcome is enough for the worst case

Take a strong solution policy and follow it with one outcome fixed for each action. The resulting trajectory is one of the trajectories of the original policy, so its cost is at most the policy's worst-case cost. The cheapest plan in the determinization costs at most as much as that trajectory, so it gives a lower bound on the worst case.

The same bound holds for a solution with a reachable positive-cost cycle because its worst-case cost is unbounded. For example, a cost-one action that either reaches a goal or returns to the same state gives a strong-cyclic solution that may take arbitrarily many retries. A determinization that keeps only the retry outcome has no plan. In that case, an infinite estimate is a valid worst-case bound even though the original FOND task has a solution.

The BOAND* conference paper uses all-outcome determinization for its classical heuristics. Tollund and Torralba (2026) establish the state-level properties of single-outcome determinization for worst-case planning. The results below explain how to use that bound in MaxSum for partial policies, including partial policies that can still be extended to a genuinely cyclic solution. Whether this improves search for the full Pareto coverage set remains an experimental question.

### What Tollund and Torralba already prove

Tollund and Torralba fix one outcome per action label and use a classical heuristic on the resulting determinization. Their Theorem 1 proves admissibility for the optimal worst-case cost from a state. Their Theorem 2 proves that consistency along the selected transitions implies consistency for worst-case updates over all outcomes. Their search seeks strong, acyclic policies under adversarial outcomes. They also compare first, last, and randomly chosen outcomes with all-outcome determinization using LM-cut. [Tollund and Torralba (2026), pp. 36430–36431 and 36435](https://doi.org/10.1609/aaai.v40i43.40964).

Proposition 1 below restates the admissibility argument in our notation. It allows the chosen outcome to depend on the state and states the bound for any valid solution policy. The main step for BOAND* is in Propositions 2 and 3. Add the costs of trajectories already fixed by a partial policy to the estimates at its outgoing states, and show that the maximum is admissible and can be made consistent as the policy is extended. The cyclic case also explains how to interpret an infinite estimate when searching for the full Pareto coverage set.

## 1 Assumptions and definitions

Let a FOND task have a finite state space \(S\), initial state \(s_0\), goal set \(G\), applicable actions \(A(s)\), nonempty successor sets \(\operatorname{Succ}(s,a)\), and finite, strictly positive costs \(c(a)>0\). The conference paper assumes positive integer costs. The arguments below also hold for positive real costs in a finite task.

A policy maps some non-goal states to applicable actions. The action assigned at a state is the same on every visit. A trajectory stops at a goal. A state is reachable if a trajectory following the policy can visit it from the stated starting state.

A solution policy \(\rho\) is closed and proper on the states reachable from \(s_0\). It assigns an action at every reachable non-goal state, and from every reachable state there is a trajectory that follows \(\rho\) to a goal. This gives a strong-cyclic solution under ordinary outcome fairness. A strong solution also reaches a goal on every trajectory even without fairness. We use “genuinely cyclic” for solution policies with a reachable cycle.

For a finite execution

\[
\tau=(s_0,a_0,s_1,\ldots,a_{n-1},s_n),
\qquad
C(\tau)=\sum_{i=0}^{n-1}c(a_i).
\]

The terminal state incurs no additional action cost. The empty action sequence has cost zero.

For a solution \(\rho\) and a reachable state \(s\), let \(\mathcal T_G(\rho,s)\) contain its finite goal-reaching executions from \(s\). Define

\[
W_\rho(s)=\sup_{\tau\in\mathcal T_G(\rho,s)} C(\tau)
\in[0,\infty].
\]

Properness ensures that this set of trajectories is nonempty. If their costs have a finite maximum, that is the worst-case cost. If arbitrarily costly trajectories exist, the supremum is infinite.

### Lemma 1 Reachable cycles imply unbounded worst-case cost

For a solution \(\rho\), \(W_\rho(s)<\infty\) if and only if its graph reachable from \(s\) is acyclic.

**Proof.** If a cycle is reachable, take a path to the cycle, traverse it \(k\) times, and then take a goal-reaching continuation. All these executions follow the same state-based policy. The cycle has positive cost, so their costs are unbounded as \(k\) grows. Conversely, a finite acyclic graph has finitely many executions, each of finite cost. Closure ensures that maximal executions terminate at goals. Their costs therefore have a finite maximum. □

Ordinary outcome fairness allows the cycle to be repeated any finite number of times before exit. The argument therefore applies even when fairness guarantees eventual termination. We obtain the same worst-case values by including all maximal trajectories and assigning infinite cost to infinite trajectories.

## 2 Lower bound from a state

For each applicable action, choose one of its original successors. Write this choice as

\[
\delta(s,a)\in\operatorname{Succ}(s,a)
\quad\text{for every applicable pair }(s,a).
\]

The resulting task \(D_\delta\) has the same states, goals, applicable actions, and action costs. It keeps only the chosen successor of each action at each state. Choosing one effect outcome in advance for each action schema is a special case, provided that effect produces a genuine successor at every state where the action applies.

Let \(d_\delta(s)\) be the optimal deterministic goal-reaching cost, taking value \(\infty\) if no plan exists. Let

\[
0\le h_\delta(s)\le d_\delta(s),
\qquad h_\delta(g)=0\quad(g\in G).
\]

Thus \(h_\delta\) can be an admissible classical heuristic for \(D_\delta\).

### Proposition 1

For strong solutions and a fixed outcome per action label, this is the policy-wise form of Tollund and Torralba's Theorem 1. If no strong solution exists, their adversarial optimum is infinite. In BOAND*, a genuinely cyclic solution may still be valid in that case.

For every solution \(\rho\) and state \(s\) reachable under \(\rho\),

\[
\boxed{h_\delta(s)\le d_\delta(s)\le W_\rho(s).}
\]

**Proof.** If \(W_\rho(s)=\infty\), any deterministic distance is at most the worst-case cost, including an infinite distance. Otherwise, Lemma 1 implies that the reachable policy graph is acyclic. Follow \(\rho\), taking the chosen outcome at each step. Since the policy is closed and acyclic, the trajectory reaches a goal. Its actions form a plan in \(D_\delta\), and the trajectory also follows \(\rho\) in the original task. Therefore

\[
d_\delta(s)\le C(\tau_{\rho,\delta})\le W_\rho(s).
\]

Admissibility of \(h_\delta\) gives the remaining inequality. □

## 3 Admissibility and goal-awareness of MaxSum

For a partial policy \(\pi\), let \(F_\pi\) contain its reachable outgoing states, including goals. These are the states where a trajectory stops because the policy assigns no action. For the empty policy, \(F_\emptyset=\{s_0\}\). Let \(\mathcal L(\pi)\) contain the finite trajectories from \(s_0\) to these states under \(\pi\).

For each such trajectory, add the cost already incurred to the heuristic estimate at its final state. MaxSum takes the largest of these values. A reachable cycle gives an infinite bound. Formally,

\[
f_W^\delta(\pi)=
\begin{cases}
\infty,&\text{if the reachable graph of }\pi\text{ contains a cycle},\\[1mm]
\displaystyle\max_{\tau\in\mathcal L(\pi)}
\left[C(\tau)+h_\delta(\operatorname{last}(\tau))\right],
&\text{otherwise}.
\end{cases}
\]

An acyclic partial policy has a nonempty, finite set of these trajectories. When determining outgoing states, checking for cycles, and checking whether a policy is a solution, use **all original outcomes**. The chosen outcomes are used only to compute \(h_\delta\).

### Proposition 2

For every solution completion \(\rho\supseteq\pi\),

\[
\boxed{f_W^\delta(\pi)\le W_\rho(s_0).}
\]

**Proof.** A reachable cycle in \(\pi\) persists in every extension, so Lemma 1 gives \(W_\rho(s_0)=\infty\). Otherwise, take any frontier execution \(\tau\), ending at \(s\). It remains an execution prefix of \(\rho\). Proposition 1 gives \(h_\delta(s)\le W_\rho(s)\). Any goal-reaching continuation from \(s\) can be appended to \(\tau\), yielding

\[
C(\tau)+h_\delta(s)
\le C(\tau)+W_\rho(s)
\le W_\rho(s_0).
\]

The second inequality holds even when continuation costs are unbounded, since those continuations also give unbounded costs from \(s_0\). Taking the maximum over trajectories of \(\pi\) proves the claim. □

The cost being bounded is the worst-case cost of any solution obtained by extending \(\pi\).

### Corollary 2.1 Exact evaluation of solution policies

For every solution \(\rho\),

\[
f_W^\delta(\rho)=W_\rho(s_0).
\]

For acyclic solutions, all frontier states are goals, so the heuristic contributions vanish. For cyclic solutions, both sides are infinite by Lemma 1.

## 4 When the estimate cannot decrease

Admissibility gives a lower bound on the worst cost of a solution. Consistency asks whether that estimate can decrease when we add actions to a partial policy. The following condition suffices to prevent a decrease.

### Proposition 3

Use the same choice of outcomes \(\delta\) and heuristic \(h_\delta\) for all partial policies. Suppose that for each applicable action \(a\) at a state \(s\), the estimate at \(s\) is at most the action cost plus the estimate at the chosen successor,

\[
h_\delta(s)\le c(a)+h_\delta(\delta(s,a)).
\]

Then, for every partial-policy extension \(\pi'\supseteq\pi\),

\[
f_W^\delta(\pi)\le f_W^\delta(\pi').
\]

**Proof.** If \(\pi'\) has a reachable cycle, its evaluation is infinite and the claim follows. Otherwise both reachable graphs are acyclic. Take an arbitrary frontier execution \(\tau\) of \(\pi\), ending at \(s\). If \(s\) remains a frontier state, the same term appears in the evaluation of \(\pi'\). Otherwise, follow \(\pi'\) from \(s\), choosing \(\delta\)'s successor at each assigned state, until reaching its frontier at \(t\). This finite continuation \(\gamma\) exists by acyclicity. Repeated application of the assumed inequality gives

\[
h_\delta(s)\le C(\gamma)+h_\delta(t).
\]

The concatenation of \(\tau\) and \(\gamma\) is a frontier execution of \(\pi'\). Hence

\[
C(\tau)+h_\delta(s)
\le C(\tau)+C(\gamma)+h_\delta(t)
\le f_W^\delta(\pi').
\]

Taking the maximum over \(\tau\) completes the proof. These inequalities also cover infinite heuristic values. □

Exact deterministic distances \(d_\delta\) satisfy the inequality. Checking the chosen outcome suffices because MaxSum considers every outcome, including the chosen one. Changing the choice of outcomes during search would require a separate consistency argument.

Tollund and Torralba's Theorem 2 gives the corresponding inequality for a state: the estimate at the state is at most the action cost plus the largest successor estimate. Proposition 3 applies that reasoning to the cost already incurred along a trajectory of a partial policy and to the new outgoing state after an extension.

## 5 How to read the bound

### Infinite estimates exclude finite-worst-cost completions

If an outgoing state has \(h_\delta(s)=\infty\), every solution extending the partial policy must have unbounded worst-case cost. This rules out strong solution completions. A genuinely cyclic solution can still extend the policy.

Consider a state \(s\) with a cost-one action whose outcomes are \(s\) and a goal \(g\). Repeating this action is a strong-cyclic solution. Its goal-reaching executions have costs \(1,2,3,\ldots\), so its worst cost is infinite. Selecting \(g\) gives deterministic distance one; selecting \(s\) gives deterministic distance infinity. Both are valid lower bounds for its worst cost.

Finite deterministic distance, conversely, does not certify that a strong solution exists.

### Comparison with exact all-outcome distances

Let \(d_{\mathrm{AO}}\) denote optimal deterministic distance when every original outcome is independently available. Since the single-outcome task retains a subset of these choices,

\[
d_{\mathrm{AO}}(s)\le d_\delta(s)\le W_\rho(s).
\]

Removing outcome choices can only increase the cost of the cheapest deterministic plan. Whether a particular heuristic also gives a larger estimate depends on that heuristic and its encoding.

### The substitution is invalid for best-case heuristics in general

Let a cost-one action at \(s\) reach either a goal or a state \(t\), where a deterministic action of cost ten reaches a goal. The policy has best cost one and worst cost eleven. Selecting the outcome \(t\) gives \(d_\delta(s)=11\), which overestimates its best cost.

Thus the single-outcome bound may replace the state heuristic in worst-case MaxSum, but does not generally replace the all-outcome bound used for the best-case component.

### Strict positivity limits the cycle rule

Zero-cost cycles need not yield unbounded accumulated cost. The explicit cycle-to-infinity rule and Lemma 1 therefore require the stated positive-cost assumption. This note does not extend them to tasks with zero or negative costs.

## 6 Implementation choices

### Representing unbounded cost and infeasibility

The camera-ready paper uses \(\bowtie\) for the worst-case cost of a genuinely cyclic solution. When the determinization has no plan, we need to decide how to represent the resulting infinite estimate in MaxSum.

If an implementation uses

\[
\text{finite costs}<\bowtie<\infty_{\mathrm{infeasible}},
\]

then using \(\infty_{\mathrm{infeasible}}\) as the MaxSum estimate can overestimate a valid solution whose worst-case cost is \(\bowtie\). The retry example shows how this can happen.

There are two ways to keep these cases separate.

1. Use ordinary extended costs, with numerical \(\infty\) representing unbounded worst cost, and maintain infeasibility as a separate status.
2. Retain \(\bowtie\) for unbounded worst cost and map an infinite deterministic estimate to \(\bowtie\) in this lower-bound component. Keep proven FOND infeasibility separate.

In both cases, discard a policy for infeasibility only when it is known to have no valid completion. An infinite worst-case estimate by itself still allows cyclic completions. If using \(\bowtie\), compare it consistently with finite costs in both the bounds and the solution values.

### Computing the policy evaluation

For acyclic reachable policy graphs, store the maximum prefix cost \(g_{\max}^\pi(s)\) at each frontier state. Then

\[
f_W^\delta(\pi)=\max_{s\in F_\pi}
\left[g_{\max}^\pi(s)+h_\delta(s)\right].
\]

This is an equivalent expression for the evaluation in Proposition 2. Incremental maintenance, caching, cycle detection, and numerical representation require implementation and validation.

### Combining bounds

We can try several choices of outcomes and take the largest of their estimates. We can also take the maximum of the new estimate and the existing all-outcome estimate. The maximum of admissible worst-case bounds remains admissible, and the maximum of consistent bounds remains consistent. Whether computing several estimates pays off in runtime remains open.

### Integrating with BOAND*

The proofs above cover the heuristic. Before using it in BOAND*, check how solution recognition and dominance pruning handle infinite values, including ties. The algorithm must distinguish the case where it has found no solution yet from the case where it has found a solution with unbounded worst-case cost. Also check what the implementation does when the deterministic task has no plan.

## 7 Open questions and validation agenda

1. **Choosing outcomes.** Which choice gives a larger lower bound at a reasonable cost? Does trying several choices pay off compared with using one?
2. **Comparing heuristic estimates.** When we remove outcome actions, does the classical heuristic we actually use return a larger estimate? The proof for exact distances leaves this question open.
3. **Changing choices during search.** If we choose different determinizations for different partial policies, the admissibility proof still applies to each choice. Can we also ensure that the estimate never decreases when we extend a partial policy?
4. **Infinite bounds in bi-objective search.** Does the implementation preserve feasible cyclic policies when worst-cost estimates are infinite? Verify interactions with the finite best-case component and with both lexicographic objective orderings.
5. **Independent correctness checks.** On small finite tasks, enumerate reachable state-based solution policies and their cost vectors. For each partial policy and each solution completion, check Proposition 2; check exactness on solutions and Proposition 3 under its assumptions. Include initial goals, reconvergent paths, reachable and disconnected cycles, deterministic dead ends, cyclic-only solvable tasks, and mixed strong/cyclic solutions.
6. **Performance.** Compare all-outcome, single-outcome, and combined bounds while keeping best-case evaluation and other search choices fixed. Measure heuristic preprocessing and evaluation time, expansions, peak memory, completed Pareto coverage sets, and time to complete the frontier. Separate tasks admitting strong solutions from tasks solvable only cyclically.
7. **Broader semantics.** Zero-cost actions, bounded fairness, expected-cost objectives, and policies with memory require separate formulations. The propositions above should not be transferred to these settings without checking their assumptions.

### BLDFS as a worst-case baseline

Tollund and Torralba implement Bounded Learning Depth-First Search (BLDFS) in Probabilistic Fast Downward (probFD). Compare their BLDFS with AND*-worst on the same positive-cost tasks. Whenever a strong solution exists, both searches have the same optimal worst-case cost. For tasks with only genuinely cyclic solutions, report a certified absence of a strong solution separately from absence of a FOND solution. BLDFS provides a comparison for one objective. Use a full-PCS solver for the comparison that asks for every nondominated pair. [Paper, pp. 36430 and 36434–36435](https://doi.org/10.1609/aaai.v40i43.40964).

The paper's experiments use unit costs. Start with small tasks on which we can check the policy and its worst-case cost independently, including a non-unit-cost task and the retry task. Verify that input conversion preserves the goals, action costs, and all outcomes. Measure time to certify the worst-case optimum under common limits and account for preprocessing. If comparing the best-case costs of returned policies, reconstruct the policy on the original task where necessary, then evaluate it with all original outcomes. Their outcome pruning preserves the optimal worst-case value, while the branch it removes can determine the best case. For a MaxSum experiment, vary the determinization within BOAND* while keeping the best-case evaluation and other search choices fixed.

The paper identifies the [authors' public artifact](https://zenodo.org/records/17611158) as the source of the code and experimental data. The Zenodo record lists the archive. Building and testing the solver on our inputs are still pending.

## 8 Relation to the conference definitions

The conference paper defines the trajectory costs using positive action costs and represents unbounded cyclic cost by $\bowtie$. It formulates the state heuristic using all-outcome determinization and defines MaxSum using the outgoing states of a partial policy. This note uses a supremum to express the worst case in the extended nonnegative reals. Reachability is from the stated starting state, and trajectory costs count actions executed before stopping. [Conference paper](https://ojs.aaai.org/index.php/ICAPS/article/view/36110).
