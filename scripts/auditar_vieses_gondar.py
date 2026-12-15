"""Audita tamanhos, previsoes e suspeita de copias. Nao altera o projeto."""
from pathlib import Path
import argparse,sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.gondar_followup import run

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--buscar-semelhantes',action='store_true',help='Examina as imagens locais com hashes perceptuais.')
    p.add_argument('--max-imagens',type=int,default=0,help='Limita a auditoria visual; 0 examina todas.')
    p.add_argument('--limite-phash',type=int,default=5)
    p.add_argument('--limite-dhash',type=int,default=12)
    args=p.parse_args()
    path=ROOT/'results/gondar/auditoria_v2'
    summary=run(ROOT,path,look_for_duplicates=args.buscar_semelhantes,p_distance=args.limite_phash,
                d_distance=args.limite_dhash,max_images=args.max_imagens)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
    print('Relatorio:',path/'RELATORIO.md')
    if args.buscar_semelhantes and not args.max_imagens:
        from src.leakage_audit import run as leakage
        print(json.dumps(leakage(ROOT,path),ensure_ascii=False,indent=2),flush=True)
        print('Vazamento:',path/'RELATORIO_VAZAMENTO.md')

if __name__=='__main__':main()
