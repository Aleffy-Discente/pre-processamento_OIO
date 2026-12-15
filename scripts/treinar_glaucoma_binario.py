"""Etapa B: glaucoma x normal no REFUGE, imagem inteira x recorte do disco.

Exemplos:
  python scripts/treinar_glaucoma_binario.py --exigir-gpu            (divisao v2)
  python scripts/treinar_glaucoma_binario.py --split oficial          (repete o v1)
  python scripts/treinar_glaucoma_binario.py --refuge D:/refuge --seeds 42 --policies COMMON COMMON_DISCO
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', default=str(ROOT / 'config' / 'glaucoma_binary.json'))
    p.add_argument('--refuge', default=None, help='pasta do REFUGE (sobrepoe refuge_root)')
    p.add_argument('--policies', nargs='+', default=None)
    p.add_argument('--seeds', nargs='+', type=int, default=None)
    p.add_argument('--epochs', type=int, default=None)
    p.add_argument('--split', choices=['v2', 'oficial'], default=None,
                   help='v2 mistura as cameras (padrao da config); oficial = divisao original do REFUGE')
    p.add_argument('--exigir-gpu', action='store_true')
    a = p.parse_args()
    import torch
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False). Veja docs/SOLUCOES_PLANO_MELHORIA.md.')
    from src.glaucoma_binary import run_study
    from src.refuge import read_refuge, resplit
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    if a.refuge:
        cfg['refuge_root'] = a.refuge
    if a.epochs:
        cfg['epochs'] = a.epochs
    frame = read_refuge(cfg['refuge_root'])
    split = a.split or cfg.get('split', 'oficial')
    if split == 'v2':
        frame = resplit(frame, seed=int(cfg.get('split_seed', 20261215)))
    else:
        cfg['output_root'] = 'results/refuge/glaucoma_binario_v1'
        cfg['policies'] = [x for x in cfg['policies'] if x in ('COMMON', 'COMMON_DISCO', 'ALWAYS3_DISCO')]
    out_dir = ROOT / cfg['output_root']
    out_dir.mkdir(parents=True, exist_ok=True)
    frame.drop(columns=['path', 'mask_path']).to_csv(out_dir / 'divisao.csv', index=False)
    print(frame.groupby(['split', 'camera', 'glaucoma']).size().to_string(), flush=True)
    out = run_study(ROOT, cfg, frame, a.policies, a.seeds)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
