"""Opcional: executa modelos TFLite ja treinados, nunca realiza treinamento."""
import argparse
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.architecture_compare import load_arch_config
from src.tflite_predictions import predict_registry
from src.diagnostic_compare import export_diagnostic


def main():
    p=argparse.ArgumentParser(description='Exporta scores de modelos TFLite locais e avalia as metricas clinicas')
    p.add_argument('--modelos',required=True,help='JSON de modelos por politica e doenca')
    p.add_argument('--rotulos',required=True,help='CSV com rotulos por doenca, pacientes e splits')
    args=p.parse_args()
    cfg=load_arch_config(ROOT)
    df=predict_registry(ROOT,cfg,args.modelos,args.rotulos)
    output=ROOT/'results'/'diagnostic_comparison'
    output.mkdir(parents=True,exist_ok=True)
    file=output/'predictions.csv';df.to_csv(file,index=False)
    folder=export_diagnostic(file,ROOT,cfg)
    print('Predicoes:',file)
    print('Analise:',folder/'RELATORIO.md')

if __name__=='__main__':main()
