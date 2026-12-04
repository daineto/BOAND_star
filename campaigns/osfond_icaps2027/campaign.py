"""Definition 1: analytical validation only, not a full paper selection."""
from dataclasses import dataclass
from pathlib import Path

from experiment_support.models import Campaign, Profile


@dataclass(frozen=True)
class QueryConfiguration:
    utilities: str
    heuristic: str
    timeout: int = 30
    grounder: str = 'downward-direct'
    lookahead_depth: object = None
    algorithm: str = 'joint'

    @property
    def name(self):
        depth = '' if self.lookahead_depth is None else f'_d{self.lookahead_depth}'
        algorithm = '' if self.algorithm == 'joint' else f'_{self.algorithm}'
        return f'{self.utilities}_{self.heuristic}{depth}{algorithm}_{self.grounder}'

    @property
    def flags(self):
        flags = ('--utilities', self.utilities, '--heuristic', self.heuristic,
                 '--grounder', self.grounder, '--timeout', str(self.timeout))
        if self.lookahead_depth is not None:
            flags += ('--lookahead-depth', str(self.lookahead_depth))
        if self.algorithm != 'joint':
            flags += ('--algorithm', self.algorithm)
        return flags


CONFIGURATIONS = {f'{mode} {heuristic}': QueryConfiguration(mode, heuristic)
                  for mode in ('both', 'umin', 'umax') for heuristic in ('blind', 'hmax')}
CAMPAIGN = Campaign(
    campaign_id='osfond_icaps2027', version='1', configurations=CONFIGURATIONS,
    profiles={'smoke': Profile(tuple(CONFIGURATIONS))},
    instance_manifest=Path(__file__).with_name('instances.json'),
    timeout_seconds=30, memory_kb=6_000_000, default_workers=4,
)
