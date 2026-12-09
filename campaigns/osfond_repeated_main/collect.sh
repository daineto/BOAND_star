#!/usr/bin/env bash
set -euo pipefail
if [[ ${1:-} == --help || $# -lt 2 || $# -gt 3 ]]; then
  echo 'Usage: collect.sh BASELINE_RUN FRESH_DELIVERY_DIRECTORY [MAIN_RUN]'
  echo 'Run paths must be inside this checkout. Collects finished raw runs and baseline exports/logs.'
  [[ ${1:-} == --help ]] && exit 0
  exit 2
fi
OSFOND_CHECKOUT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd -- "$OSFOND_CHECKOUT"
OSFOND_BASELINE="$(realpath --relative-to="$OSFOND_CHECKOUT" -- "$1")"
OSFOND_DELIVERY="$(realpath -m -- "$2")"
case "$OSFOND_BASELINE" in runs/osfond_repeated_main/*) ;; *) echo 'Expected a baseline run inside this checkout' >&2; exit 2;; esac
case "$OSFOND_DELIVERY/" in "$OSFOND_CHECKOUT/runs/"*|"$OSFOND_CHECKOUT/outputs/osfond-repeated-main/"*) echo 'Delivery directory must be outside raw-run and baseline-export trees' >&2; exit 2;; esac
OSFOND_RUNS=("$OSFOND_BASELINE")
if [[ $# == 3 ]]; then
  OSFOND_MAIN="$(realpath --relative-to="$OSFOND_CHECKOUT" -- "$3")"
  case "$OSFOND_MAIN" in runs/osfond_main/*) ;; *) echo 'Expected a main run inside this checkout' >&2; exit 2;; esac
  OSFOND_RUNS+=("$OSFOND_MAIN")
fi
.venv/bin/python - "${OSFOND_RUNS[@]}" <<'PY'
import json,sys
from pathlib import Path
for name in sys.argv[1:]:
    p=Path(name);s=json.loads((p/'status.json').read_text());m=json.loads((p/'manifest.json').read_text());r=json.loads((p/'report.json').read_text())
    if s['state']!='finished' or len(r['records'])!=len(m['jobs']):raise SystemExit(f'Run is not finished: {name}')
    print(name,m['profile'],len(r['records']),'executed jobs')
PY
mkdir -- "$OSFOND_DELIVERY"
git rev-parse HEAD > "$OSFOND_DELIVERY/revision.txt"
git submodule status > "$OSFOND_DELIVERY/submodules.txt"
OSFOND_FILES=("${OSFOND_RUNS[@]}")
if [[ -d outputs/osfond-repeated-main ]]; then OSFOND_FILES+=(outputs/osfond-repeated-main); fi
if [[ $# == 3 ]]; then
  if [[ -d "outputs/osfond-main/analysis/$(basename -- "$OSFOND_MAIN")" ]]; then OSFOND_FILES+=("outputs/osfond-main/analysis/$(basename -- "$OSFOND_MAIN")"); fi
fi
tar -czf "$OSFOND_DELIVERY/results.tar.gz" -C "$OSFOND_CHECKOUT" "${OSFOND_FILES[@]}" -C "$OSFOND_DELIVERY" revision.txt submodules.txt
(cd -- "$OSFOND_DELIVERY" && sha256sum results.tar.gz > results.tar.gz.sha256)
tar -tzf "$OSFOND_DELIVERY/results.tar.gz" > "$OSFOND_DELIVERY/archive-contents.txt"
echo "Return $OSFOND_DELIVERY (archive, checksum, revision and inventory). Keep the original runs."
