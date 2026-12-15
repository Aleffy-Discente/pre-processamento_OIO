#!/usr/bin/env bash
# Reaproveita a semente 42 e treina 43 e 44 com o MESMO split e parametros; consolida no final.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then echo 'Crie a .venv' >&2; exit 1; fi
.venv/bin/python scripts/gondar_multiclasse.py --seeds 42 43 44 "$@"
