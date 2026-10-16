"""Journal tradeoffs definition 2: fixed 16-instance FrozenLake diversity suite.

The definition-1 pilot and its manifest remain untouched. No adaptive selection.
"""
from pathlib import Path
from experiment_support.models import Campaign, Configuration, Profile

BASE = Path(__file__).resolve().parent
SELECTION = (
    ('corner-h4', 'corner', dict(height=4), [[1,9],[5,7]], 'Small two-point finite tradeoff'),
    ('corner-h8', 'corner', dict(height=8), [[1,17],[9,15]], 'Harder original corner'),
    ('recovery-h5-cyclic', 'recovery', dict(height=5,tail='cyclic'), [[1,999999],[3,9],[5,7]], 'Cyclic and two finite alternatives'),
    ('recovery-h5-pit', 'recovery', dict(height=5,tail='pit'), [[2,999999],[3,9],[5,7]], 'Pit-tail quality control'),
    ('open-a-k1', 'open-rooms', dict(width=3,height=4,stages=1), [[5,16],[6,12]], 'Single open room'),
    ('open-a-k4', 'open-rooms', dict(width=3,height=4,stages=4), [[38+j,97-4*j] for j in range(5)], 'Open geometry with five-point front'),
    ('open-w5-h5', 'open-rooms', dict(width=5,height=5,stages=1), [[6,20],[7,15]], 'Invariant-cost height control, easier'),
    ('open-w5-h6', 'open-rooms', dict(width=5,height=6,stages=1), [[6,20],[7,15]], 'Invariant-cost height control, harder'),
    ('bypass-h7-k1', 'corner-bypass', dict(height=7,stages=1), [[7,22],[12,20]], 'Intermediate bypass difficulty'),
    ('bypass-h9-k1', 'corner-bypass', dict(height=9,stages=1), [[7,26],[14,24]], 'Difficult solvable bypass'),
    ('bypass-h4-k2', 'corner-bypass', dict(height=4,stages=2), [[20,44],[21,42],[22,40]], 'Three-point open-core composition'),
    ('staircase-n6-k3', 'staircase', dict(size=6,stages=3), [[44+2*j,88-8*j] for j in range(4)], 'Four-point narrow composition'),
    ('staircase-n6-k10', 'staircase', dict(size=6,stages=10), [[163+2*j,326-8*j] for j in range(11)], 'Eleven-point front'),
    ('top-entry-h6', 'top-entry', dict(height=6), [[7,15]], 'Singleton control'),
    ('barrier-5x5', 'barrier', dict(width=5,height=5), [], 'Unsolvable control'),
    ('hard-open-w5-h4-k2', 'open-rooms', dict(width=5,height=4,stages=2), [[18,49],[19,44],[20,39]], 'Known solvable, previously memory-limited'),
)
SMOKE = ('corner-h4','recovery-h5-pit','top-entry-h6','barrier-5x5')
CONFIGURATIONS = {f'FD {h}':Configuration('bw',h,'MinSum','MaxSum','Delta','largestg',timeout=600,backend='downward-direct') for h in ('hmax','lmcut')}
CAMPAIGN = Campaign(campaign_id='journal_tradeoffs',version='2',configurations=CONFIGURATIONS,
    profiles={'diversity':Profile(tuple(CONFIGURATIONS)),
              'smoke':Profile(tuple(CONFIGURATIONS),instances=tuple(('frozenlake',s) for s in SMOKE))},
    instance_manifest=BASE/'diversity-instances.json',timeout_seconds=600,memory_kb=6000000,
    default_workers=4,analysis_module='campaigns.journal_tradeoffs.diversity_report')
