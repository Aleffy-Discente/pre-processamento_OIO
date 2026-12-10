"""Executa comparacao do metodo hibrido com tres perfis sempre ativados."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.architecture_compare import load_arch_config, export


def main():
    ap=argparse.ArgumentParser(description='Comparacao justa OIO+: comum vs hibrido vs tres perfis fixos')
    ap.add_argument('--subset',choices=('exploration','check'),default='exploration')
    ap.add_argument('--max-images',type=int,default=None,help='0 significa todo o conjunto')
    ap.add_argument('--no-benchmark',action='store_true')
    args=ap.parse_args()
    if args.max_images is not None and args.max_images < 0:
        ap.error('--max-images deve ser >=0')
    cfg=load_arch_config(ROOT)
    n=cfg['arch_comp']['quick_images'] if args.max_images is None else args.max_images
    result=export(ROOT,cfg,args.subset,n,not args.no_benchmark)
    print('Relatorio:',result/'RELATORIO.md')
    print('Nenhuma arquitetura selecionada clinicamente sem modelos e rotulos validos.')

if __name__=='__main__':
    main()
