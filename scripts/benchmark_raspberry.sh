#!/usr/bin/env bash
# Rode no Raspberry Pi 4 (2 GB), de preferencia com o sistema ocioso e dissipador instalado.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
"$PY" scripts/benchmark_raspberry.py "$@"
