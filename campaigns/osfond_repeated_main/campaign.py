"""Definition 2: repeated scalar enumeration, fixed-depth AND/OR with optional adaptive guidance, all 621 queries."""
CAMPAIGN = 'osfond_repeated_main'
VERSION = '2'
HEURISTIC = 'andor'
DEPTH = 2
WORKERS = 4
MEMORY_KB = 6_000_000
PROFILES = {'paper':(600,590),'preflight':(10,8),'smoke':(30,25)}
