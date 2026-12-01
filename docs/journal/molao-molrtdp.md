# MOLAO* and MOLRTDP for best and worst case FOND planning

Research note · 30 November 2026

BOAND* returns a Pareto coverage set (PCS): one solution policy for each nondominated pair of best- and worst-case costs. MOLAO* and MOLRTDP offer ways to guide the search, but their published methods use different policy costs and keep a different set of solutions. We examine what would have to change to obtain a baseline for BOAND*.

## One choice of weights and the Pareto coverage set

Suppose we assign a weight to each cost and minimize the weighted sum. For a fixed choice of weights, we have a single-objective problem. It can have one optimal cost pair or several tied pairs. The Pareto front is defined before we choose any weights. It contains every cost pair for which no other feasible pair is at least as good in both costs and strictly better in one.

MOLAO* and MOLRTDP compute a **convex coverage set**. The set needs to contain an optimal policy for every possible choice of nonnegative weights with at least one positive weight. BOAND* keeps a policy for every nondominated pair, including pairs that no choice of weights selects. [Chen et al. (2023), Section 2](https://arxiv.org/html/2303.14363v1#S2).

Consider three feasible cost pairs, written as (best case, worst case): $(1,10)$, $(5,9)$, and $(6,6)$. The middle pair is nondominated. The first pair improves the best case and worsens the worst case. The last pair improves the worst case and worsens the best case. Yet the average of the two outer pairs is $(3.5,8)$, which is strictly better than $(5,9)$ in both coordinates. For any choice of weights, the weighted cost of that average equals the average of the two outer weighted costs. At least one outer pair must therefore have strictly lower weighted cost than the middle pair. This arithmetic does not assume that the average itself is a feasible policy cost.

A convex coverage set can omit $(5,9)$. The PCS must include it. An exact baseline for general BOAND* tasks must preserve nondominated pairs that weighted sums can miss. Evaluating the best and worst costs creates a separate requirement that remains even when weights can select every pair.

### How weights are used during search

MOLAO* and MOLRTDP update sets of candidate cost pairs at each state. To decide which pairs to keep for the convex coverage set, they use a linear program. It asks whether there are nonnegative weights, summing to one, under which a candidate has lower weighted cost than every other candidate in the comparison. The weights are variables that the linear program can choose. A candidate that only ties can be omitted if the remaining pairs still provide an optimum wherever it ties. This lets one search cover the possible weight choices without running a separate search for each one. [Chen et al. (2023), Sections 2, 3, and 5](https://arxiv.org/html/2303.14363v1).

In the three-pair example, let $\alpha$ be the weight on best-case cost and $1-\alpha$ the weight on worst-case cost. The pair $(6,6)$ has weighted cost $6$, and $(1,10)$ has weighted cost $10-9\alpha$. They tie at $\alpha=4/9$. Below that weight, $(6,6)$ is cheaper. Above it, $(1,10)$ is cheaper. Each has a range of weights that justifies keeping it. The pair $(5,9)$ has no such range because at least one of the other two is strictly cheaper for every weight.

### How weights are chosen to extract a policy

After search, a decision maker can choose weights that express a preference. For example, giving equal weight to both costs selects $(1,10)$ in the example, with a weighted cost of $5.5$ compared with $6$ for $(6,6)$. In the published methods, which work with expected costs, policy extraction uses the chosen weights at every state to select a policy from the computed values. Each extracted deterministic policy assigns one action to each state it reaches, including states shared by several branches. Another choice of weights can select a different policy from the same computed values. [Chen et al. (2023), Section 3](https://arxiv.org/html/2303.14363v1#S3).

## What the published methods compute

Chen, Trevizan, and Thiébaux study stochastic shortest-path problems in which each action has several costs. They evaluate a policy by taking the expected total cost for each objective. To update the estimates at a state, they combine the estimates for its successors using the outcome probabilities. These updates are called *backups*. [Chen et al. (2023), Sections 2 and 3](https://arxiv.org/html/2303.14363v1).

| Method | Search mechanism | Candidate for reuse |
| --- | --- | --- |
| MOLAO* | Expands a state on the current partial solution graph and repeatedly updates estimates at affected predecessor states. | Where to expand and which estimates to update afterward. |
| iMOLAO* | Makes one pass of updates in depth-first postorder on the current partial solution graph. | The order in which to update states. |
| MOLRTDP | Runs trials by sampling an action favored by the current estimates and then sampling one of its outcomes. | Which states to visit and update in each trial. |

The algorithms, their residual thresholds, and their assumptions are described in Section 4. The repository advertised in the paper showed only a placeholder README when checked for this assessment. The comparison is based on the published methods. [Chen et al. (2023), Sections 4 and 5](https://arxiv.org/html/2303.14363v1). [Advertised repository](https://github.com/DillonZChen/cpp-mossp-planner).

## What changes for best and worst cases

### Applicability with a fixed choice of weights

Even if every nondominated best/worst pair is the unique optimum for some choice of weights, MOLAO*, iMOLAO*, and MOLRTDP require an adaptation. Such weights tell us which pairs can be recovered by solving weighted optimization problems. The algorithms still need to solve the right problem for each fixed choice.

In the published methods, weighting the expected-cost objectives gives another expected total cost. We can apply the weights to the action costs, sum those costs along each execution, and take the expectation. For best and worst costs, fixed weights $\alpha$ and $1-\alpha$, with $0<\alpha<1$, give the objective $\alpha B_\pi(s_0)+(1-\alpha)W_\pi(s_0)$. Here we take the minimum and supremum of total cost over executions of the same policy before applying the weights. Different executions can determine the two costs, and which ones do depends on the policy. The published probability-weighted updates compute expectations. An adaptation needs updates that evaluate these extrema. [Chen et al. (2023), Sections 2–3](https://arxiv.org/html/2303.14363v1).

### Evaluation of a fixed policy

Let $B_\pi(s)$ and $W_\pi(s)$ be the best and worst costs from $s$ under a solution policy $\pi$. Let $c(a)$ be the positive cost of action $a$. For any reachable non-goal state $s$, let $a=\pi(s)$. The policy values satisfy

$$
B_\pi(s)=c(a)+\min_{t\in\operatorname{Succ}(s,a)}B_\pi(t),\qquad
W_\pi(s)=c(a)+\max_{t\in\operatorname{Succ}(s,a)}W_\pi(t).
$$

Both costs are zero at goals. These equations follow by partitioning the goal-reaching trajectories of $\pi$ according to the first outcome. For the worst case, we use a supremum over the costs of these trajectories, with $+\infty$ denoting unbounded cost. Under positive action costs, this gives the cyclic cost represented by $\bowtie$ in the conference paper. [Conference paper](https://ojs.aaai.org/index.php/ICAPS/article/view/36110).

### Proposition 1 Both branches must follow the same policy

The equations above evaluate a given policy. During search, we still have to choose which policy to follow after each outcome. If two outcomes can eventually reach the same state, the choices must agree on the action at that state.

Consider an initial action with outcomes $x$ and $y$. The two branches reconverge at $z$, with costs of 2 and 102 to reach $z$. These prefix costs can be obtained with an initial action of cost 1 and forced actions of costs 1 and 101 on the two branches. At $z$, continuation $A$ uses a cost-1 action with outcomes reaching either the goal or a state with a forced cost-99 action to the goal. Continuation $B$ reaches the goal at cost 50. The task is acyclic.

| Choice at $z$ | Best cost from the initial state | Worst cost from the initial state |
| --- | ---: | ---: |
| $A$ with continuation costs $(1,100)$ | 3 | 202 |
| $B$ with continuation costs $(50,50)$ | 52 | 152 |

An independent combination can choose $A$ after $x$ and $B$ after $y$. Its best cost is $\min(2+1,102+50)=3$ and its worst cost is $\max(2+100,102+50)=152$. The resulting vector $(3,152)$ dominates both vectors in the table. It requires choosing different actions at $z$ depending on the preceding outcome, which a state-based policy cannot do.

Both achievable pairs in the example are uniquely optimal for some positive weights. With weight $\alpha$ on the best case, $A$ has the lower weighted cost when $\alpha>50/99$, and $B$ has the lower weighted cost when $\alpha<50/99$. The unattainable pair arises even in this example because the two branches choose incompatible actions at $z$.

One way to enforce agreement is to store the policy that produces each continuation's cost pair and combine continuations only when their action assignments agree. This also affects pruning. A continuation that looks better from one successor may assign an action that conflicts with the policy needed from another successor. Even two continuations with equal costs can make different action assignments, so discarding one requires an argument that the required solution pairs are preserved.

### Cyclic solutions and convergence

Consider a cost-1 retry action with two outcomes, returning to the same state or reaching a goal. The corresponding policy is a strong-cyclic solution. Its goal-reaching trajectories have costs $1,2,3,\ldots$. Its best and worst costs are $(1,+\infty)$, whereas its expected cost under equal outcome probabilities is 2. Ordinary fairness permits arbitrarily many retries before reaching the goal.

Chen et al. use a finite upper bound on the costs of proper policies to help separate them from improper policies. In our problem, a finite cap on worst-case cost would also exclude the valid retry policy. We must check that a candidate policy is closed and proper, and determine its worst-case cost from the actions it actually assigns. A cycle using several candidate actions can disappear once we choose a single action at each state. [Chen et al. (2023), Section 3](https://arxiv.org/html/2303.14363v1#S3).

The adapted search also needs a rule for deciding when the PCS is complete. A small change in the current estimates leaves two questions open: whether the pairs come from valid state-based policies and whether every nondominated pair has been found. For MOLRTDP, sampling can decide which states to update. The update still has to consider all outcomes, and any rule for marking a state as solved must account for all relevant policies through that state.

## Proposition 2 From strong solutions to the full Pareto coverage set

To compute the full PCS, we can first consider strong solutions only and then add one solution that minimizes the best-case cost over **all** valid solution policies. The added policy accounts for any nondominated pair with unbounded worst-case cost.

Assume the finite, positive-cost setting of BOAND*. Let $P_{\mathrm{strong}}$ be a PCS among strong solutions. Let $P_B$ contain one best-case-optimal solution policy over all valid solutions, including strong and genuinely cyclic policies, or be empty if there is no solution. Then

$$
\operatorname{ND}(P_{\mathrm{strong}}\cup P_B)
$$

is a PCS for the full problem, where $\operatorname{ND}$ removes dominated policies and keeps one policy for each distinct nondominated vector.

**Proof.** Every strong solution is weakly dominated by a member of $P_{\mathrm{strong}}$. Every genuinely cyclic solution has unbounded worst cost because a reachable positive-cost cycle can be repeated arbitrarily often before following a goal-reaching continuation. If $P_B$ contains a strong solution, it weakly dominates all cyclic solutions by best-case optimality and finiteness of its worst cost. If it contains a cyclic solution, it weakly dominates them by best-case optimality at equal worst cost. Thus the union contains a solution weakly dominating each feasible solution, and all policies in the union are feasible. Taking one representative per nondominated vector gives the claimed PCS. The empty case follows directly. □

An exact AND*-best run over the full solution class can supply $P_B$. If several policies tie for the minimum best-case cost, any one suffices. The other search must find the PCS among strong solutions or establish that there are none. A runtime comparison with BOAND* must include both searches.

## Baseline decision and validation

1. **Literature comparison.** Include both methods in the journal related work and explain the differences in objectives, policy composition, and coverage guarantees.
2. **First prototype.** Start with iMOLAO* as a model for choosing where to expand and where to update costs. Search for strong solutions and record the action assignments that produce each cost pair. Check the combination and pruning rules against exhaustive policy enumeration before adding the exact AND*-best run.
3. **Correctness checks.** Compare the complete sets of cost pairs on small tasks. Include branches that meet at a shared state, nondominated pairs that no weights select, deadlocks, tasks with only cyclic solutions, and tasks with both strong and genuinely cyclic solutions. Measure the time to certify the full PCS separately from the time to find a first valid solution.
4. **Further adaptation.** Consider trials in the style of MOLRTDP once the policy-cost updates are practical and there is a proof for the rule that marks states as solved.

The counterexample and the decomposition are established above. The adapted searches are proposals. Their pruning and stopping rules need proofs before we can use them as exact baselines, and their performance remains an experimental question.
