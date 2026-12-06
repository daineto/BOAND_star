"""One calibration query with a replayed stopping-policy checkpoint."""
import argparse
from fractions import Fraction
from pathlib import Path
import time

from analysis.osfond_replay import replay_policy
from experiment_support.execution import atomic_json
from .__main__ import result_record
from .parsing import load_pddl_task
from .search import RobustQuery, search
from .evaluation import project_policy
from .task import OSFONDTask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('domain', type=Path)
    parser.add_argument('problem', type=Path)
    parser.add_argument('--budget', type=Fraction, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    started = time.monotonic()
    checkpoint = dict(complete=False, answers=[], error=None)
    try:
        task, _ = load_pddl_task(args.domain, args.problem, backend='downward-direct')
        preprocessing = time.monotonic()-started
        baseline = replay_policy(task, {})
        checkpoint.update(initial_utility=str(baseline[2]), maximum_utility=str(task.maximum_utility),
                          stop_policy_replayed=True, preprocessing_seconds=preprocessing)
        atomic_json(args.output, checkpoint)
        result = search(task, RobustQuery(args.budget), heuristic='hmax',
                        timeout=max(0, 25-(time.monotonic()-started)))
        record = result_record(task, result, preprocessing)
        goal_variables = [v for v in task.variables if any(value.utility == 10 for value in v.values)]
        goal_task = OSFONDTask(task.original, goal_variables)
        for answer, solution in zip(record['answers'], result.answers):
            goals = replay_policy(goal_task, project_policy(solution.strategy))
            answer['original_goals_min'] = str(Fraction(goals[2], 10))
            answer['original_goals_max'] = str(Fraction(goals[3], 10))
        record.update(initial_utility=str(baseline[2]), stop_policy_replayed=True,
                      original_goal_count=sum(value.utility == 10 for v in goal_variables for value in v.values),
                      elapsed_seconds=time.monotonic()-started, error=None)
        atomic_json(args.output, record)
    except MemoryError:
        checkpoint['error'] = 'memory-error'
        atomic_json(args.output, checkpoint)
    except (ValueError, RuntimeError) as error:
        checkpoint['error'] = f'{type(error).__name__}: {error}'
        atomic_json(args.output, checkpoint)


if __name__ == '__main__':
    main()
