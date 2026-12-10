"""Cria tabela de rotulos vazios a partir do manifesto ja existente."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.diagnostic_data import make_template

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--saida',default='data/metadata/diagnostic_manifest_template.csv')
    args=p.parse_args()
    target=(ROOT/args.saida).resolve()
    try:target.relative_to(ROOT)
    except ValueError:raise ValueError('Saida deve estar dentro do repositorio.') from None
    count,duplicated=make_template(ROOT,target)
    print(f'Criado {target}: {count} linhas, {duplicated} duplicatas exatas descartadas.')
    print('ROTULOS E PACIENTES EM BRANCO. Nao presuma que pastas sao diagnosticos confirmados.')
    print('Preencha uma COPIA em data/metadata/diagnostic_manifest.csv, depois valide com scripts/treinar_diagnostico.py --auditar.')
if __name__=='__main__':main()
