"""Inventory a pinned fond-domains checkout and bound small original-PDDL probes.

No planner execution or benchmark edits. Exact byte and comment/whitespace/case
normalization matches are reported separately; normalization is not a semantic
proof for arbitrary mismatches. Each probe runs in a resource-bounded child.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import subprocess
import sys

MAPPING = {
    'beam-walk': 'beam-walk', 'blocksworld-ex': 'blocksworld-ex',
    'chain-of-rooms': 'chain-of-rooms', 'doors': 'doors',
    'elevators': 'elevators', 'frozenlake': None, 'islands': 'islands',
    'mod_first_responders': None, 'st_tires': 'st_tireworld',
    'tireworld': 'tireworld', 'tireworld-truck': 'tireworld-truck',
}
REVISION = '94c680161da488071429f0f83c60f7a300f2fb8c'
ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tokens(path):
    return re.findall(r'[^\s()]+|[()]', re.sub(r';[^\n]*', '', path.read_text()).lower())


def clean(value):
    if isinstance(value, float) and math.isinf(value):
        return 'infinity'
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def inventory(checkout):
    revision = subprocess.check_output([
        'git', '-c', f'safe.directory={checkout}', '-C', str(checkout),
        'rev-parse', 'HEAD'], text=True).strip()
    if revision != REVISION:
        raise ValueError(f'Expected pinned revision {REVISION}, got {revision}')
    status = subprocess.check_output([
        'git', '-c', f'safe.directory={checkout}', '-C', str(checkout),
        'status', '--porcelain'], text=True)
    if status.strip():
        raise ValueError('Upstream checkout must be clean')
    upstream = checkout / 'benchmarks'
    rows = []
    for local_name, remote_name in MAPPING.items():
        local = ROOT / 'benchmarks/icaps2025' / local_name
        local_hashes = {digest(p) for p in local.glob('*.pddl')}
        remote = upstream / remote_name if remote_name else None
        domain = remote / 'domain.pddl' if remote else None
        problems = sorted((p for p in remote.glob('*.pddl')
                           if '(problem ' in p.read_text().lower()),
                          key=lambda p: (p.stat().st_size, p.name)) if remote else []
        rows.append({
            'domain': local_name, 'upstream_directory': remote_name,
            'domain_byte_equal': digest(local/'domain.pddl') == digest(domain) if domain else None,
            'domain_tokens_equal': tokens(local/'domain.pddl') == tokens(domain) if domain else None,
            'local_domain_sha256': digest(local/'domain.pddl'),
            'local_files_sha256': {p.name: digest(p) for p in sorted(local.glob('*.pddl'))},
            'upstream_domain_sha256': digest(domain) if domain else None,
            'upstream_problems': [dict(path=str(p.relative_to(checkout)), sha256=digest(p),
                                       bytes=p.stat().st_size, in_local=digest(p) in local_hashes)
                                  for p in problems],
            'support_files': sorted(str(p.relative_to(checkout)) for p in remote.iterdir()
                                    if p.is_file() and p.suffix != '.pddl') if remote else [],
        })
    return {'upstream_url': 'https://github.com/AI-Planning/fond-domains',
            'revision': revision, 'source_sha256': digest(Path(__file__)), 'domains': rows}


def probe(domain, problem):
    resource.setrlimit(resource.RLIMIT_AS, (6_000_000*1024,)*2)
    from .pddl_small_oracle import solve
    try:
        result = solve(domain, problem, seconds=2, max_states=2000, max_nodes=20000)
        return {'status': 'exact', 'result': clean(result)}
    except RuntimeError as error:
        return {'status': 'unknown_bound', 'reason': str(error)}
    except (ValueError, NotImplementedError) as error:
        return {'status': 'unsupported', 'reason': str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--probe', action='store_true', help='Two smallest upstream problems per matched domain')
    parser.add_argument('--worker', nargs=2, metavar=('DOMAIN', 'PROBLEM'), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(probe(*args.worker), allow_nan=False))
        return
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('Set PYTHONHASHSEED=0')
    checkout = args.checkout.resolve()
    if args.output.exists():
        raise FileExistsError(args.output)
    data = inventory(checkout)
    data['limits'] = dict(workers=1, memory_kb=6_000_000, wall_seconds=10,
                          phase_seconds=2, states=2000, path_nodes=20000, hashseed=0)
    data['probes'] = []
    data['state'] = 'running'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source_paths = sorted({*Path(__file__).parent.glob('*.py')})
    data['source_sha256'] = {str(p.relative_to(ROOT)): digest(p) for p in source_paths}
    for source in source_paths:
        target = args.output.parent / (args.output.stem+'-source') / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    for row in data['domains']:
        print(row['domain'], len(row['upstream_problems']), 'upstream problems', flush=True)
        if not args.probe or not row['upstream_directory']:
            continue
        domain = checkout / 'benchmarks' / row['upstream_directory'] / 'domain.pddl'
        for item in row['upstream_problems'][:2]:
            command = [sys.executable, '-m', 'analysis.fond_upstream_screen', str(checkout),
                       str(args.output), '--worker', str(domain), str(checkout/item['path'])]
            try:
                run = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=10)
                result = json.loads(run.stdout) if run.returncode == 0 else {
                    'status': 'error', 'returncode': run.returncode, 'stderr': run.stderr}
            except subprocess.TimeoutExpired:
                result = {'status': 'unknown_timeout'}
            data['probes'].append(dict(domain=row['domain'], input=item, command=command, **result))
            print(' ', item['path'], result['status'], result.get('result', {}).get('front'), flush=True)
            args.output.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    # Recheck upstream contents and local input hashes after the bounded probes.
    if inventory(checkout)['domains'] != data['domains']:
        raise RuntimeError('Inputs changed during screening')
    for name, sha in data['source_sha256'].items():
        if digest(ROOT/name) != sha:
            raise RuntimeError(f'Source changed: {name}')
    data['state'] = 'finished'
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
