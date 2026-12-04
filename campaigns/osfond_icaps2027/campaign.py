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

    @property
    def name(self):
        return f'{self.utilities}_{self.heuristic}_{self.grounder}'

    @property
    def flags(self):
        return ('--utilities', self.utilities, '--heuristic', self.heuristic,
                '--grounder', self.grounder, '--timeout', str(self.timeout))


CONFIGURATIONS = {f'{mode} {heuristic}': QueryConfiguration(mode, heuristic)
                  for mode in ('both', 'umin', 'umax') for heuristic in ('blind', 'hmax')}
CAMPAIGN = Campaign(
    campaign_id='osfond_icaps2027', version='1', configurations=CONFIGURATIONS,
    profiles={'smoke': Profile(tuple(CONFIGURATIONS))},
    instance_manifest=Path(__file__).with_name('instances.json'),
    timeout_seconds=30, memory_kb=6_000_000, default_workers=4,
)
