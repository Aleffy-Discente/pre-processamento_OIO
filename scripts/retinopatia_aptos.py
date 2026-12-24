"""Retinopatia com o APTOS: mais fotos, treino com os graus 0 a 4 e 512 px, testando em base nunca vista.

  python scripts/retinopatia_aptos.py --auditar        (copias, pares do mesmo olho e tamanhos; so uma vez)
  python scripts/retinopatia_aptos.py --piloto         (todos os bracos, 1 epoca, teste no IDRiD, semente 42)
  python scripts/retinopatia_aptos.py --conferir-p04   (repete o B0_384 do P04, fora de results/)
  python scripts/retinopatia_aptos.py --exigir-gpu     (estudo completo: 42 treinos)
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
    p.add_argument('--config', default=str(ROOT / 'config' / 'retinopatia_aptos.json'), help='JSON com os parametros')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--seeds', nargs='+', type=int, help='sementes (padrao: as do config)')
    p.add_argument('--bracos', nargs='+', help='bracos a treinar (padrao: todos os do config)')
    p.add_argument('--testes', nargs='+', help='bases de teste: APTOS, IDRiD e/ou Messidor2 (padrao: todas)')
    p.add_argument('--epochs', type=int, help='limite de epocas (padrao: o do config; 1 no piloto)')
    p.add_argument('--exigir-gpu', action='store_true', help='falha se nao houver GPU com CUDA')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--auditar', action='store_true', help='so audita o APTOS; o treino precisa do resultado')
    mode.add_argument('--piloto', action='store_true', help='treino curto fora de results/; refaz o piloto anterior')
    mode.add_argument('--conferir-p04', action='store_true',
                      help='treina o B0_384 sem o APTOS fora de results/ e compara com o P04')
    mode.add_argument('--retomar', action='store_true', help='continua um estudo ja comecado, sem repetir treinos')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf8'))
    data_root = Path(a.dados or cfg['dataset_root'])

    import pandas as pd
    import torch
    from src import retinopatia_aptos as ra
    if a.exigir_gpu and not torch.cuda.is_available():
        sys.exit('GPU nao encontrada (torch.cuda.is_available() = False).')
    if a.auditar:
        summary = ra.run_audit(ROOT, data_root, cfg)
        print(summary.to_string(index=False))
        print(f'Relatorio: {ROOT / cfg["auditoria_root"] / "RELATORIO.md"}')
        return
    if a.epochs:
        cfg['epochs'] = a.epochs
    private = ROOT / cfg['cache_novas']
    if a.piloto:
        cfg['epochs'] = a.epochs or 1
        out = private / 'piloto'
        if out.is_dir():
            shutil.rmtree(out)
        ra.run_study(ROOT, data_root, cfg, a.bracos, a.seeds or [42], a.testes or ['IDRiD'], out)
    elif a.conferir_p04:
        out = private / 'confere_p04'
        ra.run_study(ROOT, data_root, cfg, ['B0_384_SEM_APTOS'], a.seeds, a.testes, out)
        t = ra.check_p04(pd.read_csv(out / 'resultado.csv'), pd.read_csv(ROOT / cfg['referencia_p04']), cfg)
        print(t.to_string(index=False))
        if (t.confere != 'sim').any():
            sys.exit('NAO confere com o P04.')
    else:
        out = ROOT / cfg['output_root']
        started = (out / 'RELATORIO.md').is_file() or any(out.glob('teste_*/seed_*/*/predictions.csv'))
        if started and not a.retomar:
            sys.exit(f'{out} ja tem treinos. Use --retomar para continuar sem repetir.')
        ra.run_study(ROOT, data_root, cfg, a.bracos, a.seeds, a.testes, out)
    print(f'Relatorio: {out / "RELATORIO.md"}')


if __name__ == '__main__':
    main()
