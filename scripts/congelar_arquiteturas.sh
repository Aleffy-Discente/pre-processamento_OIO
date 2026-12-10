#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
PY=python3
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
"$PY" scripts/congelar_arquiteturas.py
