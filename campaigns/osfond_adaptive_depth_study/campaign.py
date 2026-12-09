CAMPAIGN = 'osfond_adaptive_depth_study'
VERSION = '3'
# Definition 1 compared fixed2/fixed4, task/call branching and quota256.
# Definition 2 follows up its overhead with a tighter per-call work quota.
# Definition 3 adds an opt-in five-repetition Truck deadline-boundary check.
CONFIGURATIONS = ('fixed2','fixed4','call-quota32')
REPETITIONS = 3
BRANCH_NODE_BUDGET = 128
CALL_NODE_QUOTA = 32
