"""Avalia um CSV de previsoes sem instalar PyTorch."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.architecture_compare import load_arch_config
from src.diagnostic_compare import export_diagnostic

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--predicoes',required=True,help='CSV de previsoes (scores entre 0 e 1)')
    args=p.parse_args()
    folder=export_diagnostic(args.predicoes,ROOT,load_arch_config(ROOT))
    print('Relatorio:',folder/'RELATORIO.md')
if __name__=='__main__':main()
