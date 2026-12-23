"""Procura fotos do mesmo olho e compara os rotulos entre elas, base por base."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.auditoria_rotulos import run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default=str(ROOT / 'config/levantamento_bases.json'),
                   help='JSON com as bases, a coluna do rotulo e os cortes')
    p.add_argument('--dados', help='pasta das bases (sobrepoe dataset_root)')
    p.add_argument('--saida', help='pasta de saida (sobrepoe auditoria_root)')
    p.add_argument('--sobrescrever', action='store_true', help='regrava uma auditoria ja completa')
    a = p.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding='utf-8'))
    out = Path(a.saida) if a.saida else ROOT / cfg['auditoria_root']
    _, summary = run(a.dados or cfg['dataset_root'], cfg['bases'], out, cfg['cortes'], cfg['corte_veredito'],
                     cfg['min_pares'], overwrite=a.sobrescrever)
    print(summary[summary.veredito != ''].to_string(index=False))
    print('Saida em:', out)


if __name__ == '__main__':
    main()
