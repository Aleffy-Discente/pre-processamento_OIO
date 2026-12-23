"""Teto do disco optico: recorte do detector atual x recorte no disco marcado por uma pessoa.

Ordem de uso:
  python scripts/disco_teto.py --marcar          (janela para marcar o disco; continua de onde parou)
  python scripts/disco_teto.py --conferir        (progresso das marcas e controle do REFUGE)
  python scripts/disco_teto.py --detector        (erro do detector em todas as fotos, sem treino)
  python scripts/disco_teto.py --piloto          (1 epoca, base externa PAPILA, semente 42)
  python scripts/disco_teto.py --exigir-gpu      (estudo completo: 45 treinos)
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
    p.add_argument('--config', default=str(ROOT / 'config' / 'disco_teto.json'), help='JSON com os parametros do estudo')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--seeds', nargs='+', type=int, help='sementes (padrao: as do config)')
    p.add_argument('--bracos', nargs='+', help='bracos a treinar (padrao: todos os do config)')
    p.add_argument('--epochs', type=int, help='limite de epocas (padrao: o do config; 1 no piloto)')
    p.add_argument('--exigir-gpu', action='store_true', help='falha se nao houver GPU com CUDA')
    p.add_argument('--marcar', action='store_true', help='abre a janela para marcar o disco; grava a cada foto')
    p.add_argument('--conferir', action='store_true', help='mostra o progresso das marcas e o controle do REFUGE')
    p.add_argument('--detector', action='store_true', help='avalia o detector atual contra as marcas, sem treinar')
    p.add_argument('--piloto', action='store_true',
                   help='treino curto fora de results/; onde falta marca, usa o detector; refaz o piloto anterior')
    p.add_argument('--retomar', action='store_true', help='continua um estudo ja comecado, sem repetir treinos')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data_root = Path(a.dados or cfg['dataset_root'])
    from src import disco_teto as dt

    if a.marcar or a.conferir:
        from src.glaucoma_generalizacao import prepare
        items = dt.items_to_mark(prepare(ROOT, data_root, cfg)['frame'], cfg)
        path = ROOT / cfg['discos_marcados']
        if a.marcar:
            from src.marcar_disco import open_window
            session = open_window(items, dt.detections(ROOT, items, cfg), path)
            print(f'{session.progress()}\nMarcas em: {path}')
            return
        c = dt.check_marks(items, dt.read_marks(path), dt.read_mask_centers(ROOT / cfg['centros_refuge']), cfg)
        print(c['progresso'].to_string(index=False))
        print(f'\nMarcadas: {int(c["progresso"].marcadas.sum())} de {len(items)}\n{c["resumo"]}')
        wrong = c['controle'][~c['controle'].ok.astype(bool)]
        if len(wrong):
            print('\nControle fora do limite:\n' + wrong.to_string(index=False))
        return
    if a.detector:
        table, lock = dt.evaluate_detector(ROOT, data_root, cfg)
        print(table.to_string(index=False) + '\n\n' + lock.to_string(index=False))
        return

    import torch
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False).')
    if a.epochs:
        cfg['epochs'] = a.epochs
    if a.piloto:
        cfg['epochs'] = a.epochs or 1
        out = ROOT / cfg['cache_novas'] / 'piloto'
        if out.is_dir():
            shutil.rmtree(out)
        dt.run_study(ROOT, data_root, cfg, a.bracos, a.seeds or [42], ['PAPILA'], out, fallback=True)
    else:
        out = ROOT / cfg['output_root']
        started = (out / 'RELATORIO.md').is_file() or any(out.glob('teste_*/seed_*/*/predictions.csv'))
        if started and not a.retomar:
            sys.exit(f'{out} ja tem treinos. Use --retomar para continuar sem repetir.')
        try:
            dt.run_study(ROOT, data_root, cfg, a.bracos, a.seeds, None, out)
        except RuntimeError as e:
            if 'Faltam marcas' in str(e):
                sys.exit(str(e))
            raise
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
