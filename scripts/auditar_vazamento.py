"""Mede o vazamento por quase-duplicatas entre treino, validacao e teste (nao altera o split).

Requer antes: python scripts/auditar_vieses_gondar.py --buscar-semelhantes
"""
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.leakage_audit import run

if __name__=='__main__':
    try:
        print(json.dumps(run(ROOT),indent=2,ensure_ascii=False))
        print('Relatorio:',ROOT/'results/gondar/auditoria_v2/RELATORIO_VAZAMENTO.md')
    except (ValueError,FileNotFoundError) as exc:
        print('ERRO:',exc,file=sys.stderr);raise SystemExit(2) from exc
