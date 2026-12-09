"""Definition 2: opt-in adaptive supplement, fixed-depth main, selected robust-budget utility fronts, three main methods and a smaller aggregation ablation."""
CAMPAIGN = 'osfond_main'
VERSION = '2'
INPUT_VERSION = '1'
HEURISTICS = ('blind', 'hmax', 'andor')
ABLATION_HEURISTICS = ('utility-sum',)
PREFLIGHT_HEURISTICS = ('blind', 'hmax', 'utility-sum', 'andor')
PREFLIGHT_VERSION = '2'
PREFLIGHT_LEVELS = ('1x', '2x')
WORKERS = 4
MEMORY_KB = 6_000_000
PROFILES = {'paper': {'whole_seconds': 600, 'cooperative_seconds': 590},
            'preflight': {'whole_seconds': 10, 'cooperative_seconds': 8},
            'smoke': {'whole_seconds': 30, 'cooperative_seconds': 25}}
SMOKE_INSTANCES = (('acrobatics', 'p1'), ('doors', 'p1'), ('tireworld-truck', 'p1'))
