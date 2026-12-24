"""EfficientNet-B0 x MobileNetV3-Small nas tres doencas, testando em base nunca vista.

  python scripts/efficientnet.py --piloto        (1 epoca, testes PAPILA e IDRiD, semente 42)
  python scripts/efficientnet.py --exigir-gpu    (estudo completo: 81 treinos)
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', default=str(ROOT / 'config' / 'efficientnet.json'), help='JSON com os parametros')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--seeds', nargs='+', type=int, help='sementes (padrao: as do config)')
    p.add_argument('--bracos', nargs='+', help='bracos a treinar (padrao: todos os do config)')
    p.add_argument('--doencas', nargs='+', help='glaucoma, rdr e/ou amd (padrao: todas)')
    p.add_argument('--epochs', type=int, help='limite de epocas (padrao: o do config; 1 no piloto)')
    p.add_argument('--exigir-gpu', action='store_true', help='falha se nao houver GPU com CUDA')
    p.add_argument('--piloto', action='store_true', help='treino curto fora de results/; refaz o piloto anterior')
    p.add_argument('--retomar', action='store_true', help='continua um estudo ja comecado, sem repetir treinos')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data_root = Path(a.dados or cfg['dataset_root'])

    import torch
    from src import efficientnet as ef
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False).')
    if a.epochs:
        cfg['epochs'] = a.epochs
    if a.piloto:
        cfg['epochs'] = a.epochs or 1
        out = ROOT / cfg['cache_novas'] / 'piloto'
        if out.is_dir():
            shutil.rmtree(out)
        ef.run_study(ROOT, data_root, cfg, a.bracos, a.seeds or [42], a.doencas or ['glaucoma', 'rdr'],
                     ['PAPILA', 'IDRiD'], out)
    else:
        out = ROOT / cfg['output_root']
        started = (out / 'RELATORIO.md').is_file() or any(out.glob('teste_*/seed_*/*/predictions.csv'))
        if started and not a.retomar:
            sys.exit(f'{out} ja tem treinos. Use --retomar para continuar sem repetir.')
        ef.run_study(ROOT, data_root, cfg, a.bracos, a.seeds, a.doencas, None, out)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
