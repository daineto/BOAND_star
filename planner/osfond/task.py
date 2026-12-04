"""Canonical terminal compilation with frozen fact-additive utility values."""
from dataclasses import dataclass

from planner.costs import WeightedTask, action_name, nonnegative_cost


@dataclass(frozen=True)
class UtilityValue:
    name: str
    utility: object
    requires: frozenset = frozenset()
    forbids: frozenset = frozenset()

    def __post_init__(self):
        object.__setattr__(self, 'utility', nonnegative_cost(self.utility))
        object.__setattr__(self, 'requires', frozenset(self.requires))
        object.__setattr__(self, 'forbids', frozenset(self.forbids))
        if self.requires & self.forbids:
            raise ValueError('Contradictory utility value condition')

    def matches(self, state):
        return self.requires <= state and not self.forbids & state


@dataclass(frozen=True)
class UtilityVariable:
    name: str
    values: tuple

    def __post_init__(self):
        object.__setattr__(self, 'values', tuple(self.values))
        if not self.values or len({v.name for v in self.values}) != len(self.values):
            raise ValueError('Utility values must be nonempty and uniquely named')
        for i, left in enumerate(self.values):
            for right in self.values[i+1:]:
                if not (left.requires & right.forbids or right.requires & left.forbids):
                    raise ValueError('Utility value conditions overlap')

    @classmethod
    def boolean(cls, fact, true_utility, false_utility=0):
        return cls(fact, (UtilityValue('true', true_utility, requires={fact}),
                          UtilityValue('false', false_utility, forbids={fact})))

    @classmethod
    def one_hot(cls, name, utilities):
        facts = frozenset(utilities)
        return cls(name, tuple(UtilityValue(fact, utility, requires={fact},
                                            forbids=facts - {fact})
                               for fact, utility in utilities.items()))

    @property
    def maximum(self):
        return max(value.utility for value in self.values)

    def value(self, state):
        matches = [value for value in self.values if value.matches(state)]
        if len(matches) != 1:
            raise ValueError(f'Utility variable {self.name!r} has no unique value in {state!r}')
        return matches[0]


@dataclass(frozen=True)
class AccountingState:
    original: frozenset
    index: int


@dataclass(frozen=True)
class CompiledAction:
    name: str
    kind: str
    successors: tuple
    execution: object
    loss: object

    @property
    def costs(self):
        return self.execution, self.loss


class OSFONDTask:
    """No original hard goal: stop is available at every original state.

    Utility conditions must give one value per variable on every reachable
    state. Pairwise overlap is rejected at construction; coverage is checked
    on demand. Bookkeeping charges maximum-minus-frozen-value exactly once.
    """
    compilation_version = 'canonical-terminal-v1'

    def __init__(self, original, variables):
        if not isinstance(original, WeightedTask):
            raise ValueError('OSFONDTask requires a positive-cost WeightedTask')
        if not isinstance(original.initial_state, frozenset):
            raise ValueError('OS/FOND compilation requires fact-set states')
        self.original = original
        self.variables = tuple(variables)
        if len({v.name for v in self.variables}) != len(self.variables):
            raise ValueError('Utility variable names must be unique')
        self.maximum_utility = sum(v.maximum for v in self.variables)
        self.initial_state = original.initial_state
        self._actions = {}
        self.utility(self.initial_state)

    def utility(self, original_state):
        return sum(v.value(original_state).utility for v in self.variables)

    def goal_reached(self, state):
        return isinstance(state, AccountingState) and state.index == len(self.variables)

    def actions(self, state):
        if state in self._actions:
            return self._actions[state]
        if isinstance(state, AccountingState):
            if not 0 <= state.index <= len(self.variables):
                raise ValueError('Invalid accounting phase')
            if self.goal_reached(state):
                actions = ()
            else:
                variable = self.variables[state.index]
                value = variable.value(state.original)
                child = AccountingState(state.original, state.index + 1)
                actions = (CompiledAction(f'{variable.name}:{value.name}', 'account',
                                           (child,), 0, variable.maximum - value.utility),)
        else:
            self.utility(state)  # Check the value partition at each reached state.
            groups = {}
            for operator, child in self.original.get_successor_states(state):
                self.utility(child)  # Reject missing values before any query pruning.
                groups.setdefault(action_name(operator.name), []).append(child)
            actions = tuple(CompiledAction(name, 'original', tuple(dict.fromkeys(children)),
                                           self.original.execution_cost(name), 0)
                            for name, children in groups.items())
            actions += (CompiledAction('stop', 'stop', (AccountingState(state, 0),), 0, 0),)
        self._actions[state] = actions
        return actions

    def terminal_extension(self, strategy, state):
        """Assign stop and the unique deterministic suffix, preserving the input."""
        if isinstance(state, AccountingState):
            raise ValueError('Terminal extension starts at an original state')
        result = dict(strategy)
        if state in result:
            raise ValueError('Cannot stop at an already assigned state')
        action = self.actions(state)[-1]
        result[state] = action
        child = action.successors[0]
        while not self.goal_reached(child):
            action = self.actions(child)[0]
            result[child] = action
            child = action.successors[0]
        return result
