#!/usr/bin/env bash
set -euo pipefail
OSFOND_CHECKOUT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd -- "$OSFOND_CHECKOUT"
exec env PYTHONHASHSEED=0 "$OSFOND_CHECKOUT/.venv/bin/python" -u -m campaigns.osfond_repeated_main.run "$@"
