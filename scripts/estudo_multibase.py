"""COMMON x HYBRID x ALWAYS3 (e recorte do disco) por doenca, testando em bases nao vistas.

Exemplos:
  python scripts/estudo_multibase.py --conferir                 (so le as bases e mede o custo, sem treino)
  python scripts/estudo_multibase.py --exigir-gpu               (tudo: glaucoma, rdr e amd, 3 sementes)
  python scripts/estudo_multibase.py --tarefas glaucoma --seeds 42 --exigir-gpu   (rapido)
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', default=str(ROOT / 'config' / 'multibase.json'))
    p.add_argument('--dados', default=None, help='pasta com as bases (sobrepoe dataset_root)')
    p.add_argument('--tarefas', nargs='+', choices=['glaucoma', 'rdr', 'amd'], default=None)
    p.add_argument('--policies', nargs='+', default=None)
    p.add_argument('--seeds', nargs='+', type=int, default=None)
    p.add_argument('--epochs', type=int, default=None)
    p.add_argument('--conferir', action='store_true', help='so le as bases e mede o custo')
    p.add_argument('--exigir-gpu', action='store_true')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data = Path(a.dados or cfg['dataset_root'])
    if a.epochs:
        cfg['epochs'] = a.epochs
    from src import multibase as mb
    if a.conferir:
        from src.data import load_config, read_rgb
        for task in a.tarefas or cfg['tasks']:
            frame, rep = mb.read_bases(data, task, cfg['bases'][task], cfg.get('exclude_splits'))
            print(f'\n== {task}\n' + rep.to_string(index=False))
            if len(frame):
                dup = frame.image_id.duplicated().sum()
                if dup:
                    print(f'ATENCAO: {dup} image_id repetidos entre bases')
                s = frame.groupby('base').head(4)
                pol = a.policies or cfg['policies'][task]
                print(mb.measure_cost([read_rgb(x) for x in s.path], load_config(ROOT), pol, repeats=1).to_string(index=False))
        return
    import torch
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False).')
    out = mb.run_study(ROOT, data, cfg, a.tarefas, a.policies, a.seeds)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
