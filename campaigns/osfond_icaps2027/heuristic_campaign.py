"""Definition 2: opt-in heuristic validation on the unchanged analytical inputs."""
from dataclasses import replace

from experiment_support.models import Profile
from .campaign import CAMPAIGN as ORIGINAL, QueryConfiguration


CONFIGURATIONS = {
    f'{mode} {heuristic}': QueryConfiguration(mode, heuristic,
                                           lookahead_depth=2 if heuristic == 'andor' else None)
    for mode in ('both', 'umin', 'umax')
    for heuristic in ('blind', 'hmax', 'utility-sum', 'andor')
}
CAMPAIGN = replace(ORIGINAL, version='2', configurations=CONFIGURATIONS,
                   profiles={'smoke': Profile(tuple(CONFIGURATIONS))})
