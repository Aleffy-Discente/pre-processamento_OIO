#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
PY=python3
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
"$PY" scripts/comparar_arquiteturas.py --subset check --max-images 0
