"""Definition 1: selected robust-budget utility fronts, three main methods and a smaller aggregation ablation."""
CAMPAIGN = 'osfond_main'
VERSION = '1'
HEURISTICS = ('blind', 'hmax', 'andor')
ABLATION_HEURISTICS = ('utility-sum',)
WORKERS = 4
MEMORY_KB = 6_000_000
PROFILES = {'paper': {'whole_seconds': 600, 'cooperative_seconds': 590},
            'smoke': {'whole_seconds': 30, 'cooperative_seconds': 25}}
SMOKE_INSTANCES = (('acrobatics', 'p1'), ('doors', 'p1'), ('tireworld-truck', 'p1'))
