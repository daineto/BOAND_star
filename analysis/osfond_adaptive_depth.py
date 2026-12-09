"""Experimental depth scheduling: only complete admissible backups are returned.

These adapters are diagnostic, not selectable production campaign heuristics.
"""
from collections import Counter
from functools import lru_cache

from planner.osfond.heuristics import AndOrUtilityBounds, LookaheadTimeout

CONFIGURATIONS = ('fixed2','fixed4','task-branch','call-branch','call-quota','call-quota32','fixed6','call-quota32-max6','call-quota256-max6')


def branching_depth(task,state,budget,node_budget=128,max_depth=4):
    q=sum(len(a.successors) for a in task.actions(state)
          if a.kind=='original' and a.execution<=budget)
    if q==0:return 1
    selected=0;nodes=1;layer=1
    for d in range(1,max_depth+1):
        layer*=q;nodes+=layer
        if nodes>node_budget:break
        selected=d
    return selected


class AdaptiveBounds:
    """Select a completed bounded-depth estimate, with state/budget-keyed bounded caching."""
    def __init__(self,task,configuration,expired=None,node_budget=128,quota=256,maxsize=65536):
        if configuration not in CONFIGURATIONS:raise ValueError('Unknown depth rule')
        self.task=task;self.configuration=configuration;self.global_expired=expired
        self.node_budget=node_budget;self.quota=32 if configuration.startswith('call-quota32') else quota;self.quota_start=None;self.task_depth=None
        self.max_depth=6 if configuration in ('fixed6','call-quota32-max6','call-quota256-max6') else 4
        self.chosen=Counter();self.quota_stops=0
        self.model=AndOrUtilityBounds(task,depth=self.max_depth,expired=self.expired,maxsize=maxsize)
        self.estimate=lru_cache(maxsize=maxsize)(self._estimate)

    def expired(self):
        if self.global_expired is not None and self.global_expired():return True
        return self.quota_start is not None and self.model.lookahead.cache_info().misses-self.quota_start>self.quota

    def _estimate(self,state,budget):
        rule=self.configuration
        if rule.startswith('fixed'):
            depth=int(rule[-1]);answer=self.model.lookahead(state,budget,depth)
        elif rule in ('task-branch','call-branch'):
            if rule=='task-branch':
                if self.task_depth is None:self.task_depth=branching_depth(self.task,state,budget,self.node_budget)
                depth=self.task_depth
            else:depth=branching_depth(self.task,state,budget,self.node_budget)
            answer=self.model.lookahead(state,budget,depth)
        else:
            answer=self.model.lookahead(state,budget,0);depth=0
            self.quota_start=self.model.lookahead.cache_info().misses
            try:
                for candidate in range(1,self.max_depth+1):
                    try:trial=self.model.lookahead(state,budget,candidate)
                    except LookaheadTimeout:
                        if self.global_expired is not None and self.global_expired():raise
                        self.quota_stops+=1;break
                    answer=trial;depth=candidate
            finally:self.quota_start=None
        self.chosen[depth]+=1
        return answer

    def cache_statistics(self):
        return dict(self.model.cache_statistics(),adaptive_estimates=self.estimate.cache_info()._asdict(),
                    selected_depths=dict(self.chosen),quota_stops=self.quota_stops,
                    task_depth=self.task_depth,configuration=self.configuration,
                    node_budget=self.node_budget,quota=self.quota,max_depth=self.max_depth)
