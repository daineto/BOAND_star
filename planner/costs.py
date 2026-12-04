"""Positive execution costs, version 1 (grounded tasks only).

Finite arithmetic is exact: floats denote their exact binary rational value.
The legacy unit-cost path retains its historical cycle marker; explicitly
weighted tasks use mathematical infinity, never a finite sentinel.
"""
from fractions import Fraction
import math
import re
from types import MappingProxyType
from pathlib import Path


def action_name(operator_name):
    """The same original-action grouping used by the all-outcome grounders."""
    return re.sub(r'_detdup_[0-9]*', '', operator_name)


def positive_cost(value):
    if type(value) not in (int, float, Fraction):
        raise ValueError('Execution costs must be int, float or Fraction (not bool)')
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError('Execution costs must be finite and strictly positive')
    value = Fraction(value)
    if value <= 0:
        raise ValueError('Execution costs must be finite and strictly positive')
    return value.numerator if value.denominator == 1 else value


def nonnegative_cost(value):
    """Exact nonnegative components for compiled measures, never original costs."""
    if type(value) not in (int, float, Fraction):
        raise ValueError('Measure components must be int, float or Fraction (not bool)')
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError('Measure components must be finite and nonnegative')
    value = Fraction(value)
    if value < 0:
        raise ValueError('Measure components must be finite and nonnegative')
    return value.numerator if value.denominator == 1 else value


class WeightedTask:
    """Attach one required cost to each grouped original grounded action.

    Wrap a fact-set STRIPS task with operators/get_successor_states/goal_reached.
    Outcomes and state identities are delegated without modification. Native
    tasks are deliberately unsupported until their heuristics support weights.
    """
    cost_model_version = 'positive-execution-v1'
    cycle_cost = math.inf

    def __init__(self, task, action_costs):
        if hasattr(task, 'execution_cost') or hasattr(task, 'backend_provenance'):
            raise ValueError('Expected an unweighted, non-native grounded task')
        names = {action_name(op.name) for op in task.operators}
        assigned = set(action_costs)
        if assigned != names:
            raise ValueError(f'Action cost assignments: missing={names-assigned}, unknown={assigned-names}')
        self.action_costs = MappingProxyType({name: positive_cost(value)
                                              for name, value in action_costs.items()})
        self.task = task

    def execution_cost(self, action):
        return self.action_costs[action]

    def __getattr__(self, name):
        return getattr(self.task, name)


def execution_cost(task, action):
    cost = getattr(task, 'execution_cost', None)
    return cost(action) if cost is not None else 1


def reject_pddl_costs(*files):
    """PDDL numeric costs are outside v1; never erase them in determinization."""
    for file in files:
        path = Path(file)
        if not path.is_file():
            continue  # The parser reports missing files; also supports mocked parsers.
        text = re.sub(r';[^\n]*', '', path.read_text()).lower()
        if re.search(r':(?:action-costs|metric|functions|numeric-fluents)\b|\(\s*(?:increase|decrease|assign|scale-up|scale-down)\b', text):
            raise ValueError('PDDL costs/numeric tasks are unsupported; use WeightedTask on a Boolean grounded task')
