"""Bounded original-PDDL replay for the generated single-position FrozenLake tasks."""
import argparse
from collections import deque
import json
from pathlib import Path
import resource


def replay(request):
    from pddl import parse_problem
    from analysis.prp_replay import ground
    from analysis.serial_tradeoff_oracle import original_actions
    from analysis.validate_policies import parse_policy
    from analysis.frozenlake_tradeoffs import evaluate
    problem = parse_problem(request['problem_path'])
    positions = [ground(f,{})[1][0] for f in problem.init if f.name == 'at']
    goal_atom = ground(problem.goal,{})
    if len(positions) != 1 or goal_atom[0] != 'at' or len(goal_atom[1]) != 1:
        raise ValueError('Expected single initial and goal positions')
    initial, goal = positions[0], goal_atom[1][0]
    actions = original_actions(request['domain_path'], request['problem_path'])
    results = []
    for filename, expected in request['policies']:
        strategy = parse_policy(filename)
        pending, seen, graph = deque([initial]), {initial}, {}
        while pending:
            state = pending.popleft()
            if state == goal:
                graph[state] = ()
                continue
            selected = strategy[frozenset({f'(at {state})'})].strip('()')
            choices = [a['outcomes'] for a in actions[state] if a['action'] == selected]
            if len(choices) != 1:
                raise ValueError('Missing or ambiguous applicable selected action')
            graph[state] = tuple(choices[0])
            for target in graph[state]:
                if target not in seen:
                    seen.add(target); pending.append(target)
        best, worst = evaluate(graph,initial,goal)
        costs = [best,999999 if worst == float('inf') else worst]
        if costs != expected:
            raise ValueError(f'{filename}: {costs} != {expected}')
        results.append({'policy':filename,'best':costs[0],'worst':costs[1], 'reachable_states':len(graph)})
    return {'status':'valid','policies':results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request',type=Path); parser.add_argument('output',type=Path)
    args = parser.parse_args()
    request = json.loads(args.request.read_text())
    resource.setrlimit(resource.RLIMIT_AS,(request['memory_kb']*1024,)*2)
    try:
        result = replay(request)
    except Exception as error:
        result = {'status':'invalid','error':f'{type(error).__name__}: {error}'}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    if result['status'] != 'valid':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
