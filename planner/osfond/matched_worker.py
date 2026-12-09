"""Matched query with independently replayed, durable frontier checkpoints."""
import argparse
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import time

from analysis.osfond_replay import replay_policy
from experiment_support.execution import atomic_json
from .__main__ import result_record
from .evaluation import project_policy
from .parsing import load_pddl_task
from .repeated import repeated_constrained_search
from .search import RobustQuery, search
from .task import OSFONDTask
from .heuristics import lookahead_configuration


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('domain', type=Path)
    parser.add_argument('problem', type=Path)
    parser.add_argument('--budget', type=Fraction, required=True)
    parser.add_argument('--algorithm', choices=('joint','repeated'), required=True)
    parser.add_argument('--heuristic', choices=('blind','hmax','utility-sum','andor'), default='hmax')
    parser.add_argument('--andor-lookahead',choices=('fixed','adaptive'),default='fixed')
    parser.add_argument('--lookahead-depth',type=int)
    parser.add_argument('--cooperative-seconds', type=float, default=590)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists() or args.cooperative_seconds <= 0:
        parser.error('Choose a fresh output and a positive cooperative allowance')
    guidance = 'andor-adaptive' if args.heuristic == 'andor' and args.andor_lookahead == 'adaptive' else args.heuristic
    if args.heuristic != 'andor' and args.andor_lookahead != 'fixed':
        parser.error('Adaptive lookahead requires --heuristic andor')
    try:
        configuration = lookahead_configuration(guidance,args.lookahead_depth)
    except ValueError as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    started = time.monotonic()
    # Reserve enough space to write a small status after allocation failure;
    # valid policy checkpoints are preserved instead of reserialized on failure.
    reserve = bytearray(8*1024*1024)
    status_path = args.output.parent/'worker-status.json'
    try:
        task,_ = load_pddl_task(args.domain,args.problem,backend='downward-direct')
        preprocessing = time.monotonic()-started
        baseline = replay_policy(task,{})
        baseline_record = dict(complete=False,answers=[],initial_utility=str(baseline[2]),
                              maximum_utility=str(task.maximum_utility),stop_policy_replayed=True,
                              checkpoint_version='replayed-frontier-v1',
                              preprocessing_seconds=preprocessing,lookahead_configuration=configuration)
        atomic_json(args.output,baseline_record)
        goal_variables = [v for v in task.variables if any(value.utility == 10 for value in v.values)]
        goal_task = OSFONDTask(task.original,goal_variables)
        serialized = []
        checkpoint_seconds = 0
        checkpoint_count = 0
        first_policy_seconds = None
        def save(result,final=False):
            nonlocal checkpoint_seconds, checkpoint_count, first_policy_seconds
            tick = time.monotonic()
            # Serialize/replay only new answers. Search retains append-only
            # answer objects; previously verified policies need no second replay.
            if len(result.answers) < len(serialized):
                raise ValueError('Checkpoint answers are not append-only')
            for solution in result.answers[len(serialized):]:
                one = result_record(task,replace(result,answers=[solution]),preprocessing)['answers'][0]
                goals = replay_policy(goal_task,project_policy(solution.strategy))
                one['original_goals_min'] = str(Fraction(goals[2],10))
                one['original_goals_max'] = str(Fraction(goals[3],10))
                serialized.append(one)
                if first_policy_seconds is None:
                    first_policy_seconds = time.monotonic()-started
            record = result_record(task,replace(result,answers=[]),preprocessing)
            record.update(answers=list(serialized),initial_utility=str(baseline[2]),
                          stop_policy_replayed=True,checkpoint_version='replayed-frontier-v1',
                          checkpoint_final=final,checkpoint_count=checkpoint_count+(not final),
                          first_search_policy_wall_seconds=first_policy_seconds,
                          original_goal_count=sum(value.utility == 10 for v in goal_variables for value in v.values),
                          elapsed_seconds=time.monotonic()-started)
            checkpoint_count += not final
            record['checkpoint_replay_output_seconds'] = checkpoint_seconds
            record['current_record_prewrite_seconds'] = time.monotonic()-tick
            # The search API includes callback work in its deadline/timer.
            # Report it separately for interpretation of search-only timing.
            record['timings']['search_excluding_checkpoint_seconds'] = max(0,result.seconds-checkpoint_seconds)
            atomic_json(args.output,record)
            if not final:
                checkpoint_seconds += time.monotonic()-tick
        solve = search if args.algorithm == 'joint' else repeated_constrained_search
        result = solve(task,RobustQuery(args.budget),heuristic=guidance,
                       **({} if args.lookahead_depth is None else {'lookahead_depth':args.lookahead_depth}),
                       timeout=max(0,args.cooperative_seconds-(time.monotonic()-started)),
                       checkpoint=save)
        save(result,True)
        atomic_json(status_path,dict(state='finished',search_complete=result.complete))
    except MemoryError:
        del reserve
        atomic_json(status_path,dict(state='memory-limit'))
    except (ValueError,RuntimeError) as error:
        atomic_json(status_path,dict(state='worker-error',error=f'{type(error).__name__}: {error}'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
