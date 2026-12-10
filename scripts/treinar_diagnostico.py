"""Treina MobileNetV3-Small com as mesmas imagens e separacoes por politica."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.diagnostic_data import read_manifest,audit_counts
from src.diagnostic_training import load_study_config,run_training,compare_saved_predictions,validate_study_config

def main():
    parser=argparse.ArgumentParser(description='Estudo pareado dos modelos de RD, glaucoma e DMRI')
    parser.add_argument('--auditar',action='store_true',help='Somente audita manifesto; nao treina.')
    parser.add_argument('--comparar-salvos',action='store_true',help='So compara previsoes ja salvas; nao treina.')
    parser.add_argument('--policies',nargs='+',default=None,help='Exemplo: HYBRID ALWAYS3 COMMON')
    parser.add_argument('--profiles',nargs='+',default=None,help='Exemplo: dr glaucoma amd')
    parser.add_argument('--seeds',nargs='+',type=int,default=None,help='Exemplo: 42 43 44')
    parser.add_argument('--epochs',type=int,default=None)
    parser.add_argument('--batch-size',type=int,default=None)
    parser.add_argument('--pesos',choices=['imagenet','none'],default=None)
    parser.add_argument('--head-only',action='store_true',help='Congela backbone; estudo exploratorio mais barato')
    args=parser.parse_args()
    study=load_study_config(ROOT)
    if args.policies:study['policies']=args.policies
    if args.profiles:study['profiles']=args.profiles
    if args.seeds:study['seeds']=args.seeds
    if args.epochs:study['epochs']=args.epochs
    if args.batch_size:study['batch_size']=args.batch_size
    if args.pesos:study['pretrained']=args.pesos
    if args.head_only:study['freeze_backbone']=True
    validate_study_config(study)
    if args.auditar:
        df=read_manifest(ROOT/study['manifest'],ROOT)
        print('Manifesto:',study['manifest'],'imagens:',len(df),'pacientes:',df.patient_id.nunique())
        for profile in study['profiles']:
            print(audit_counts(df,profile).to_string(index=False))
        return
    if args.comparar_salvos:
        result=compare_saved_predictions(ROOT,study)
    else:
        if study['pretrained']=='none':
            print('AVISO: treinando do zero; isso e apenas um teste de viabilidade tecnica, sem pesos ImageNet.')
        result=run_training(ROOT,study)
    print('\nMetricas por politica/doenca e semente:')
    print(result.to_string(index=False))
    print('\nRelatorios em results/diagnostic_study/seed_*/')
    print('Nao existe vencedor clinico automatico. Confira sensibilidade, F1, IC95 e amostra externa.')
if __name__=='__main__': main()
