"""CLI para estudo exploratorio de quatro classes no Gondar."""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.gondar_multiclass import load_settings,audit,resolution_baseline


def main():
    p=argparse.ArgumentParser(description='Compara COMMON, HYBRID, ALWAYS3 em classificacao EXPLORATORIA de quatro pastas Gondar')
    p.add_argument('--auditar',action='store_true',help='Cria e valida particoes sem treinar. Nao exige torch.')
    p.add_argument('--checar-imagens',action='store_true',help='Audita existencia de todas as imagens.')
    p.add_argument('--piloto',action='store_true',help='Treino menor, sem substituir resultados do estudo completo.')
    p.add_argument('--policies',nargs='+',default=None,help='COMMON HYBRID ALWAYS3')
    p.add_argument('--seeds',nargs='+',type=int,default=None)
    p.add_argument('--epochs',type=int,default=None)
    p.add_argument('--pesos',choices=['imagenet','none'],default=None)
    p.add_argument('--sobrescrever',action='store_true',help='Sobrescreve pesos e previsoes anteriores, quando pedido explicitamente.')
    p.add_argument('--somente-comparar',action='store_true',help='Consolida todas as sementes ja produzidas, sem treinar.')
    p.add_argument('--exigir-gpu',action='store_true',help='Interrompe se o PyTorch nao detectar CUDA (evita treinar na CPU sem perceber).')
    args=p.parse_args()
    settings=load_settings(ROOT)
    frame,counts,repeated,resolution=audit(ROOT,settings,check_files=args.checar_imagens or not (args.auditar or args.somente_comparar))
    if args.auditar:
        print('Estudo exploratorio, NAO diagnostico clinico.',flush=True)
        print('Manifesto:',settings['dataset_manifest'],flush=True)
        print('Imagens unicas:',len(frame),'Grupos de nome-base com varias imagens:',repeated,flush=True)
        print('\nClasses e splits:\n'+counts.to_string(),flush=True)
        print('\nClassificador que usa SOMENTE RESOLUCAO:\n'+resolution_baseline(frame,settings['class_names']).to_string(index=False),flush=True)
        print('\nResolucao por classe (20 combinacoes mais frequentes):\n'+resolution.head(20).to_string(index=False),flush=True)
        print('\nAtencao: agrupamento por filename NAO e agrupamento de pacientes. Duplicatas visuais podem permanecer.',flush=True)
        print('Para treinar no PC: .\\scripts\\piloto_gondar_multiclasse.bat',flush=True)
        return
    if len(frame)<100:
        print('AVISO: conjunto muito pequeno. Somente teste de funcionamento.',flush=True)
    out=ROOT/settings['output_root']
    if args.piloto:out=out/'pilot'
    if args.somente_comparar:
        # Descobre todas as sementes no disco (42, 43, 44...) em vez de usar apenas training_seeds.
        from src.gondar_seeds import consolidate
        summary=consolidate(ROOT,settings,out,policies=args.policies)
        print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
        print('Comparacao concluida: '+str(out/'RELATORIO_SEMENTES.md'),flush=True)
        return
    from src.gondar_multiclass_train import run
    from src.training_environment import TrainingEnvironmentLog
    with TrainingEnvironmentLog(out,label='multiclasse',
                                seeds=args.seeds or settings['training_seeds'],
                                policies=args.policies or settings['policies']) as env:
        if args.exigir_gpu and not env.info.get('cuda_available'):
            raise RuntimeError('--exigir-gpu: o PyTorch nao encontrou CUDA. Veja ambiente_treino_*.json.')
        run(ROOT,settings,pilot=args.piloto,policy_selection=args.policies,seed_selection=args.seeds,
            epochs=args.epochs,weights=args.pesos,overwrite=args.sobrescrever)
    # run() compara apenas as sementes pedidas; a consolidacao inclui todas as que existem no disco.
    if len(args.policies or settings['policies'])>=2:
        from src.gondar_seeds import consolidate
        summary=consolidate(ROOT,settings,out,policies=args.policies)
        print('Consolidacao entre sementes:',summary['complete_seeds'],flush=True)

if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,RuntimeError) as exc:
        print('ERRO:',str(exc),file=sys.stderr)
        raise SystemExit(2) from exc
