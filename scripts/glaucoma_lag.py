"""Glaucoma com a base LAG: mais doentes no treino, recorte de 2,5 diametros do disco e duas entradas.

Ordem de uso:
  python scripts/glaucoma_lag.py --auditar        (fotos escuras, copias, pares do mesmo olho, cor; so uma vez)
  python scripts/glaucoma_lag.py --marcar         (janela: marcar o disco em 60 fotos do LAG; continua de onde parou)
  python scripts/glaucoma_lag.py --escala         (fov_degrees das 30 primeiras e conferencia nas outras 30)
  python scripts/glaucoma_lag.py --conferir-p04   (repete INTEIRA e DISCO25 do P04, fora de results/)
  python scripts/glaucoma_lag.py --piloto         (todos os bracos, 1 epoca, teste no PAPILA, semente 42)
  python scripts/glaucoma_lag.py --exigir-gpu     (estudo completo: 42 treinos)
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
    p.add_argument('--config', default=str(ROOT / 'config' / 'glaucoma_lag.json'), help='JSON com os parametros')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--seeds', nargs='+', type=int, help='sementes (padrao: as do config)')
    p.add_argument('--bracos', nargs='+', help='bracos a treinar (padrao: todos os do config)')
    p.add_argument('--testes', nargs='+', help='bases de teste: LAG, REFUGE, ORIGA e/ou PAPILA (padrao: todas)')
    p.add_argument('--epochs', type=int, help='limite de epocas (padrao: o do config; 1 no piloto)')
    p.add_argument('--exigir-gpu', action='store_true', help='falha se nao houver GPU com CUDA')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--auditar', action='store_true', help='so audita o LAG; os outros passos precisam do resultado')
    mode.add_argument('--marcar', action='store_true', help='abre a janela para marcar o disco; grava a cada foto')
    mode.add_argument('--escala', action='store_true', help='calcula e confere a escala do disco no LAG, sem treinar')
    mode.add_argument('--conferir-p04', action='store_true',
                      help='treina INTEIRA e DISCO25 sem o LAG fora de results/ e compara com o P04')
    mode.add_argument('--piloto', action='store_true', help='treino curto fora de results/; refaz o piloto anterior')
    mode.add_argument('--retomar', action='store_true', help='continua um estudo ja comecado, sem repetir treinos')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data_root = Path(a.dados or cfg['dataset_root'])

    import pandas as pd
    import torch
    from src import disco_teto as dt
    from src import glaucoma_lag as gl
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False).')
    if a.auditar:
        r = gl.run_audit(ROOT, data_root, cfg)
        print(f'Veredito dos rotulos: {r["veredito"]}. Maior AUC de cor ou campo: {r["maior_auc"]:.3f}.')
        print(f'Relatorio: {r["relatorio"]}')
        if r['parar']:
            sys.exit('PARAR: criterio de parada da auditoria atingido.')
        return
    if a.marcar or a.escala:
        items, marks = gl.scale_items(ROOT, data_root, cfg), ROOT / cfg['discos_marcados']
        if a.marcar:
            from src.marcar_disco import open_window
            print('O circulo verde vem do detector e quase sempre esta PEQUENO no LAG: corrija com 2 cliques.\n'
                  'Sem disco visivel, use S. Aqui, Delete tem o mesmo efeito de S: nao tira a foto do estudo.')
            session = open_window(items, dt.detections(ROOT, items, cfg), marks)
            print(f'{session.progress()}\nMarcas em: {marks}')
            return
        s = gl.check_scale(ROOT, items, dt.read_marks(marks), cfg)
        print(gl.scale_text(s, cfg))
        if not s['aprovado']:
            sys.exit(1)
        return
    if a.epochs:
        cfg['epochs'] = a.epochs
    private = ROOT / cfg['cache_novas']
    if a.piloto:
        cfg['epochs'] = a.epochs or 1
        out = private / 'piloto'
        if out.is_dir():
            shutil.rmtree(out)
        gl.run_study(ROOT, data_root, cfg, a.bracos, a.seeds or [42], a.testes or ['PAPILA'], out)
    elif a.conferir_p04:
        out = private / 'confere_p04'
        gl.run_study(ROOT, data_root, cfg, list(cfg['bracos_p04']), a.seeds, cfg['bases_antigas'], out)
        t = gl.check_p04(pd.read_csv(out / 'resultado.csv'), pd.read_csv(ROOT / cfg['referencia_p04']), cfg)
        print(t.to_string(index=False))
        if (t.confere != 'sim').any():
            sys.exit('NAO confere com o P04.')
    else:
        out = ROOT / cfg['output_root']
        started = (out / 'RELATORIO.md').is_file() or any(out.glob('teste_*/seed_*/*/predictions.csv'))
        if started and not a.retomar:
            sys.exit(f'{out} ja tem treinos. Use --retomar para continuar sem repetir.')
        gl.run_study(ROOT, data_root, cfg, a.bracos, a.seeds, a.testes, out)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
