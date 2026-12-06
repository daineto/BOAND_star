"""Independent Pyperplan greedy hFF attempt for a missing classical reference.

Produces a feasible upper bound only; this algorithm does not prove optimality.
Run under the campaign's external whole-job time and memory limits.
"""
import argparse
import hashlib
import importlib.metadata
import time

from analysis.reference_replay import replay
from experiment_support.execution import atomic_json
from planner.backends.grounding import ground_compiled_pddl
from pyperplan.heuristics.relaxation import hFFHeuristic
from pyperplan.search import greedy_best_first_search


def main():
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('domain', type=Path)
    parser.add_argument('problem', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    started = time.monotonic()
    task = ground_compiled_pddl(args.domain, args.problem, direct=True)
    grounded = time.monotonic()
    plan = greedy_best_first_search(task, hFFHeuristic(task))
    result = dict(mode='deterministic', algorithm='pyperplan-gbfs-hff-v1',
                  optimal=False, complete=False, reference=None,
                  domain_sha256=hashlib.sha256(args.domain.read_bytes()).hexdigest(),
                  problem_sha256=hashlib.sha256(args.problem.read_bytes()).hexdigest(),
                  pyperplan=importlib.metadata.version('pyperplan'),
                  grounding_seconds=grounded-started,
                  search_seconds=time.monotonic()-grounded)
    if plan is not None:
        result['reference'] = dict(cost=len(plan), plan=[op.name for op in plan])
        result['replayed'] = replay(task, result) is not None
    atomic_json(args.output, result)


if __name__ == '__main__':
    main()
