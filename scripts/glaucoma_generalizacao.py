"""Por que o glaucoma nao generaliza entre bases: dentro x fora da base, recorte do disco e aumento de dados.

Exemplos:
  python scripts/glaucoma_generalizacao.py --conferir        (bases, descarte e divisao, sem treino)
  python scripts/glaucoma_generalizacao.py --piloto          (1 epoca, base externa PAPILA, semente 42)
  python scripts/glaucoma_generalizacao.py --exigir-gpu      (estudo completo: 81 treinos)
  python scripts/glaucoma_generalizacao.py --revisao         (folhas para conferir o detector do disco)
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
    p.add_argument('--config', default=str(ROOT / 'config' / 'glaucoma_generalizacao.json'),
                   help='JSON com os parametros do estudo')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--seeds', nargs='+', type=int, help='sementes (padrao: as do config)')
    p.add_argument('--bracos', nargs='+', help='bracos a treinar (padrao: todos os do config)')
    p.add_argument('--epochs', type=int, help='limite de epocas (padrao: o do config; 1 no piloto)')
    p.add_argument('--exigir-gpu', action='store_true', help='falha se nao houver GPU com CUDA')
    p.add_argument('--conferir', action='store_true', help='mostra bases, descarte e divisao, sem treinar nem gravar')
    p.add_argument('--piloto', action='store_true',
                   help='treino curto fora de results/ e folha do aumento; refaz o piloto anterior')
    p.add_argument('--retomar', action='store_true', help='continua um estudo ja comecado, sem repetir treinos')
    p.add_argument('--revisao', action='store_true', help='gera as folhas e a planilha para revisar os recortes')
    p.add_argument('--resumir-revisao', action='store_true', help='calcula o erro do detector a partir da planilha')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data_root = Path(a.dados or cfg['dataset_root'])
    from src import glaucoma_generalizacao as gg

    if a.conferir:
        d = gg.prepare(ROOT, data_root, cfg)
        print('== Bases, antes do descarte\n' + d['usadas'].to_string(index=False))
        print('\n== Descarte por classe\n' + d['por_classe'].to_string(index=False))
        for fold in cfg['bases']:
            s = gg.grouped_split(d['frame'], fold, int(cfg['split_seed']))
            print(f'\n== Divisao com {fold} como base externa\n' + gg.split_counts(s).to_string(index=False))
        return
    if a.revisao:
        print('Folhas e planilha em:', gg.crop_review(ROOT, data_root, cfg))
        return
    if a.resumir_revisao:
        print(gg.summarize_review(ROOT, data_root, cfg).to_string(index=False))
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
        gg.run_study(ROOT, data_root, cfg, a.bracos, a.seeds or [42], ['PAPILA'], out)
        gg.augment_sheet(ROOT, cfg, gg.prepare(ROOT, data_root, cfg)['frame'], out / 'folha_aumento.jpg')
    else:
        out = ROOT / cfg['output_root']
        started = (out / 'RELATORIO.md').is_file() or any(out.glob('teste_*/seed_*/*/predictions.csv'))
        if started and not a.retomar:
            sys.exit(f'{out} ja tem treinos. Use --retomar para continuar sem repetir.')
        gg.run_study(ROOT, data_root, cfg, a.bracos, a.seeds, None, out)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
