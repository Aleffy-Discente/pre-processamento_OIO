"""Calcula sensibilidade, F1, AUC e intervalos a partir de predicoes reais."""
import argparse
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.architecture_compare import load_arch_config
from src.diagnostic_compare import export_diagnostic


def main():
    ap=argparse.ArgumentParser(description='Comparacao diagnostica sem vazamento de dados')
    ap.add_argument('--csv',required=True,help='CSV com rotulos por doenca e scores validados')
    args=ap.parse_args()
    output=export_diagnostic(args.csv,ROOT,load_arch_config(ROOT))
    print('Resultados em',output)

if __name__=='__main__':main()
