#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x .venv/bin/python ]]; then PY=.venv/bin/python; else PY=python3; fi
"$PY" -m unittest discover -s tests -v
"$PY" scripts/run_paired.py --subset exploration --max-images 8 --preview
printf '\nRelatório em results/gondar/paired/exploration/RELATORIO.md\n'
