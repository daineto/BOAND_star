"""Definition 3: matched joint/repeated frontier correctness validation."""
from dataclasses import replace

from experiment_support.models import Profile
from .heuristic_campaign import CAMPAIGN as HEURISTICS


CONFIGURATIONS = {}
for label, configuration in HEURISTICS.configurations.items():
    if configuration.utilities == 'both':
        CONFIGURATIONS[label] = configuration
        CONFIGURATIONS[f'{label} repeated'] = replace(configuration, algorithm='repeated')
CAMPAIGN = replace(HEURISTICS, version='3', configurations=CONFIGURATIONS,
                   profiles={'smoke': Profile(tuple(CONFIGURATIONS))})
