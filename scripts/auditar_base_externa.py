"""Valida manifesto de base externa com tres desfechos independentes."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.retina_external_audit import export_report

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest',required=True,help='CSV com dataset,image_id,path,patient_id,split,dr,glaucoma,amd,annotation_source')
    p.add_argument('--checar-imagens',action='store_true')
    a=p.parse_args()
    out=ROOT/'results/auditoria_bases_externas'
    report=export_report(a.manifest,ROOT,out,check_files=a.checar_imagens)
    print(json.dumps(report,indent=2,ensure_ascii=False))
    print('Relatorios em:',out)

if __name__=='__main__':main()
