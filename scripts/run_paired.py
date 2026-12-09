"""Execução reproduzível em PC ou Raspberry Pi 4, sem baixar nem modificar dados."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.paired_experiment import export, load_paired_config


def main():
    parser = argparse.ArgumentParser(description='Experimento pareado OIO+ com degradações sintéticas')
    parser.add_argument('--subset', choices=('exploration', 'check'), default='exploration')
    parser.add_argument('--max-images', type=int, default=None,
                        help='Limite opcional de imagens de origem. 0 utiliza todo o subconjunto.')
    parser.add_argument('--no-benchmark', action='store_true')
    parser.add_argument('--preview', action='store_true', help='Gera comparações visuais locais no diretório figures')
    args = parser.parse_args()
    cfg = load_paired_config(ROOT)
    if args.max_images is not None and args.max_images < 0:
        parser.error('--max-images precisa ser não negativo')
    output = export(ROOT, cfg, subset=args.subset,
                    max_images=args.max_images, do_benchmark=not args.no_benchmark)
    if args.preview:
        from src.preview import create_previews
        previews=create_previews(ROOT,cfg,subset=args.subset,count=1)
        print(f'Prévias visuais criadas: {len(previews)}')
    print(f'Relatórios salvos em: {output}')
    print('Não há classificação nem seleção clínica automática do melhor método.')


if __name__ == '__main__':
    main()
