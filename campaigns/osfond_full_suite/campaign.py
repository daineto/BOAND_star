"""Scientific construction definition 1, all numbered original tasks."""
CAMPAIGN = 'osfond_full_suite'
VERSION = '2'
SOURCE_VERSION = '1'
REFERENCE_HEURISTIC = 'lmcut'
LEGACY_REFERENCE_WORKER_SHA256 = '8d9de64c21d31dd77f486f5d7127fb30ea7d6a35746c13b6da38be6fd8fddf57'
SOURCE_DATASET = 'benchmarks/osfond/reference_full_v1'
TARGET_DATASET = 'benchmarks/osfond/full_suite_v1'
ARCHIVE_SHA256 = '696ee0ff7b3f2caa504b5876fedd194ac59b4b0e46e5c40593502e03396ff1f4'
PILOT_REFERENCE_RUN = 'runs/osfond_reference_pilot/2026-12-06T14-17-47Z-6f602885'
MULTIPLIERS = ('1/4','1/2','1','2')
ABSOLUTE_CONTROLS = (0,1,2,4)
WORKERS = 4
MEMORY_KB = 6_000_000
WHOLE_SECONDS = 600
COOPERATIVE_SECONDS = 590
