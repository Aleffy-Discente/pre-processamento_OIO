#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then echo 'Crie a .venv' >&2; exit 1; fi
.venv/bin/python scripts/gondar_multiclasse.py --piloto --epochs 2 "$@"
