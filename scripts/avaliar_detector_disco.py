"""Avalia o localizador de disco no REFUGE (mascaras de disco). Nao treina nada.

Exemplo: python scripts/avaliar_detector_disco.py --refuge C:/Users/aleff/Downloads/COMPET/dataset/refuge
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.disc_detector_eval import run

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--refuge', required=True)
    p.add_argument('--max-imagens', type=int, default=0)
    p.add_argument('--saida', default='results/refuge/detector_disco')
    a = p.parse_args()
    print(run(ROOT, Path(a.refuge), ROOT / a.saida, a.max_imagens).to_string(index=False), flush=True)
