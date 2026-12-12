"""Compara quatro politicas, tres classes de origem, resolucao original 512x512."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.gondar_control512 import run

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--auditar',action='store_true')
    p.add_argument('--piloto',action='store_true')
    p.add_argument('--seeds',type=int,nargs='+')
    p.add_argument('--policies',nargs='+')
    p.add_argument('--epochs',type=int)
    p.add_argument('--pesos',choices=['imagenet','none'])
    p.add_argument('--sobrescrever',action='store_true')
    a=p.parse_args()
    run(ROOT,pilot=a.piloto,seeds=a.seeds,policies=a.policies,epochs=a.epochs,weights=a.pesos,
        overwrite=a.sobrescrever,audit_only=a.auditar)

if __name__=='__main__':main()
