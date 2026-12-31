"""Os filtros ajudam frente a so recortar o campo (GEOMETRY)? Foto original e foto piorada.

  python scripts/efeito_filtros.py --piloto          (1 epoca, teste PAPILA, semente 42, Partes A e B)
  python scripts/efeito_filtros.py --conferir-p04    (so a HYBRID, para comparar com a B0_224 do P04)
  python scripts/efeito_filtros.py --exigir-gpu      (estudo completo: 54 treinos)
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
    p.add_argument('--config', default=str(ROOT / 'config' / 'efeito_filtros.json'), help='JSON com os parametros')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--seeds', nargs='+', type=int, help='sementes (padrao: as do config)')
    p.add_argument('--bracos', nargs='+', help='GEOMETRY, HYBRID e/ou ALWAYS3 (padrao: os tres)')
    p.add_argument('--testes', nargs='+', help='bases de teste (padrao: as seis)')
    p.add_argument('--epochs', type=int, help='limite de epocas (padrao: o do config; 1 no piloto)')
    p.add_argument('--exigir-gpu', action='store_true', help='falha se nao houver GPU com CUDA')
    p.add_argument('--piloto', action='store_true', help='treino curto fora de results/; refaz o piloto anterior')
    p.add_argument('--conferir-p04', action='store_true',
                   help='treina so a HYBRID fora de results/ e compara a AUC com a B0_224 do P04')
    p.add_argument('--retomar', action='store_true', help='continua um estudo ja comecado, sem repetir treinos')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data_root = Path(a.dados or cfg['dataset_root'])

    import torch
    from src import efeito_filtros as ef7
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False).')
    if a.epochs:
        cfg['epochs'] = a.epochs
    cache = ROOT / cfg['cache_dir']
    if a.piloto:
        cfg['epochs'] = a.epochs or 1
        out = cache / 'piloto'
        for old in (out, cache / 'pesos' / 'piloto'):
            if old.is_dir():
                shutil.rmtree(old)
        ef7.run_study(ROOT, data_root, cfg, a.bracos, a.seeds or [42], a.testes or ['PAPILA'], out)
    elif a.conferir_p04:
        import pandas as pd
        c = cfg['conferencia']
        out = cache / 'conferencia'
        ef7.run_study(ROOT, data_root, cfg, [c['braco']], a.seeds, a.testes, out, degraded=False, cost=False)
        t = ef7.check_reference(pd.read_csv(out / 'resultado.csv'), ROOT / c['tabela'], cfg)
        t.to_csv(out / 'conferencia_p04.csv', index=False)
        print(t.to_string(index=False, float_format=lambda v: f'{v:.3f}'))
        if not t.ok.all():
            sys.exit(f'Diferenca maior que {c["tolerancia"]} para o P04: procurar o erro antes de treinar.')
    else:
        out = ROOT / cfg['output_root']
        started = (out / 'RELATORIO.md').is_file() or any(out.glob('teste_*/seed_*/*/predictions.csv'))
        if started and not a.retomar:
            sys.exit(f'{out} ja tem treinos. Use --retomar para continuar sem repetir.')
        ef7.run_study(ROOT, data_root, cfg, a.bracos, a.seeds, a.testes, out)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
