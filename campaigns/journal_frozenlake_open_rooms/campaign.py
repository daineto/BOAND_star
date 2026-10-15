"""Definition 1: unchanged open rooms connected by narrow bent corridors."""
from pathlib import Path
from experiment_support.models import Campaign, Configuration, Profile

CONFIGURATIONS = {f'FD {heuristic}': Configuration(
    'bw', heuristic, 'MinSum', 'MaxSum', 'Delta', 'largestg',
    timeout=600, backend='downward-direct') for heuristic in ('hmax', 'lmcut')}
CAMPAIGN = Campaign(
    campaign_id='journal_frozenlake_open_rooms', version='1', configurations=CONFIGURATIONS,
    profiles={name: Profile(tuple(CONFIGURATIONS), instances=tuple(('frozenlake', i) for i in instances))
              for name, instances in (
                  ('smoke', ('verified03-control', 'open-rooms-k01-p3')),
                  ('control', ('open-rooms-k01-p2',)),
                  ('connected', ('open-rooms-k02-p3',)),
                  ('extension', ('open-rooms-k03-p3',)))},
    instance_manifest=Path(__file__).with_name('instances.json'),
    timeout_seconds=600, memory_kb=6000000, default_workers=4,
    analysis_module='campaigns.journal_frozenlake_open_rooms.analysis',
)
