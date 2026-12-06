"""Scientific definition 1; retain the earlier construction campaign unchanged."""
CAMPAIGN = 'osfond_matched_pilot'
VERSION = '1'
ALGORITHMS = {'joint':'joint-frontier-v1', 'repeated':'repeated-constrained-v1'}
PROFILES = {'pilot': {'whole_seconds':600, 'cooperative_seconds':590},
            'smoke': {'whole_seconds':30, 'cooperative_seconds':25}}
WORKERS = 4
MEMORY_KB = 6_000_000
SMOKE_DOMAINS = ('acrobatics','doors','zenotravel')
