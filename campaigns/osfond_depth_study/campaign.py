"""Definition 1: bounded exploratory guidance study, not a main selection."""
CAMPAIGN = 'osfond_depth_study'
VERSION = '1'
DEPTHS = (0, 1, 2, 3, 4)
REPETITIONS = 3
WORKERS = 4
MEMORY_KB = 6_000_000
WHOLE_SECONDS = 15
SEARCH_SECONDS = 10
ORACLE_TASKS = 100
ORACLE_SEED = 2910
# Eight explicit diagnostic queries, fixed before running this depth study.
# Span inexpensive exact fronts, resource interactions and limited searches.
CASES = (('acrobatics','p5','1x'), ('blocksworld','p1','1x'),
         ('blocksworld','p7','1x'), ('chain-of-rooms','p1','1x'),
         ('earth-observation','p1','1x'), ('elevators','p1','1x'),
         ('miner','p1','1x'), ('tireworld-truck','p8','2x'))
