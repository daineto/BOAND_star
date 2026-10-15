"""Exhaustive stationary-policy certificate for the fixed ported open room.

This deliberately uses full Cartesian enumeration rather than the reachable
policy enumerator used to generate larger examples. It is a local lemma for
composition, not a general-purpose scalable planner.
"""
import argparse
from collections import deque
import hashlib
import itertools
import json
from pathlib import Path
import time

from analysis.frozenlake_tradeoffs import evaluate
from analysis.serial_tradeoff_oracle import original_actions
from experiment_support.benchmark_generators.frozenlake import label
from experiment_support.benchmark_generators.frozenlake_open_rooms import grid

ROOT = Path(__file__).resolve().parents[1]


def certificate():
    base = ROOT / 'benchmarks/journal_tradeoffs/open_rooms'
    domain, problem = base / 'domain.pddl', base / 'open-rooms-k01-p3.pddl'
    record = grid(1)
    actions = original_actions(domain, problem)
    initial, goal = label(record['start']), label(record['goal'])
    keys = sorted(s for s in actions if s != goal)
    choices = [[tuple(a['outcomes']) for a in actions[s]] or [(s,)] for s in keys]
    costs, count, proper = set(), 0, 0
    started = time.monotonic()
    for policy in itertools.product(*choices):
        count += 1
        pair = evaluate(dict(zip(keys, policy)), initial, goal)
        if pair is not None:
            costs.add(pair)
            proper += 1
    distances, pending = {initial: 0}, deque([initial])
    while pending:
        source = pending.popleft()
        for action in actions.get(source, ()) if source != goal else ():
            for target in action['outcomes']:
                if target not in distances:
                    distances[target] = distances[source] + 1
                    pending.append(target)
    front = sorted(p for p in costs if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in costs))
    return {'assignments': count, 'proper_assignments': proper,
            'finite_cost_pairs': sorted(p for p in costs if p[1] != float('inf')),
            'minimum_any_path': distances[goal], 'minimum_proper_best': min(b for b, w in costs),
            'front': front, 'seconds': time.monotonic() - started,
            'domain_sha256': hashlib.sha256(domain.read_bytes()).hexdigest(),
            'problem_sha256': hashlib.sha256(problem.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = certificate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
