"""Isolamento de filtros (Prioridade C): ativacao sem treino e, opcionalmente, treino pareado.

Exemplos:
  python scripts/isolar_filtros.py --ativacao                    # rapido, sem PyTorch
  python scripts/isolar_filtros.py --ativacao --max-imagens 40   # amostra menor
  python scripts/isolar_filtros.py --treinar --piloto            # teste tecnico curto
  python scripts/isolar_filtros.py --treinar --seeds 42          # estudo (horas na CPU)
"""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.filter_isolation import ISOLATION_POLICIES, run_activation_study


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ativacao',action='store_true',help='Mede frequencia de ativacao e saidas identicas, sem treino.')
    p.add_argument('--particao',default='validation',choices=['train','validation','test','all'])
    p.add_argument('--max-imagens',type=int,default=0)
    p.add_argument('--treinar',action='store_true',help='Treina COMMON e as politicas ISO_* com a mesma rede.')
    p.add_argument('--policies',nargs='+',default=['COMMON','ISO_DR','ISO_GLAUCOMA','ISO_AMD'],
                   help='Disponiveis: COMMON HYBRID ALWAYS3 '+' '.join(ISOLATION_POLICIES))
    p.add_argument('--seeds',nargs='+',type=int,default=[42])
    p.add_argument('--epochs',type=int,default=None)
    p.add_argument('--pesos',choices=['imagenet','none'],default=None)
    p.add_argument('--piloto',action='store_true')
    p.add_argument('--sobrescrever',action='store_true')
    args=p.parse_args()
    if not (args.ativacao or args.treinar):
        p.error('Escolha --ativacao e/ou --treinar.')
    if args.ativacao:
        out=ROOT/'results/gondar/isolamento_filtros_v1/ativacao'
        print(json.dumps(run_activation_study(ROOT,out,args.max_imagens,args.particao),indent=2),flush=True)
    if args.treinar:
        from src.filter_isolation import train_isolation
        from src.training_environment import TrainingEnvironmentLog
        out=ROOT/'results/gondar/isolamento_filtros_v1'
        with TrainingEnvironmentLog(out,label='isolamento',seeds=args.seeds,policies=args.policies):
            result=train_isolation(ROOT,args.policies,args.seeds,args.epochs,args.pesos,args.piloto,args.sobrescrever)
        print('Resultados:',result,flush=True)


if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,RuntimeError) as exc:
        print('ERRO:',exc,file=sys.stderr);raise SystemExit(2) from exc
