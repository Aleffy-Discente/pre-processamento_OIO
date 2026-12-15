"""Benchmark do fluxo completo no Raspberry Pi 4 (Prioridade E).

Sem --modelos mede apenas leitura + pre-processamento (marcado como sem inferencia).
Exemplos no Pi:
  python3 scripts/benchmark_raspberry.py --imagens 10
  python3 scripts/benchmark_raspberry.py --modelos config/modelos_pi.json --carregamento sequential
  python3 scripts/benchmark_raspberry.py --modelos config/modelos_pi.json --carregamento resident
"""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from src.architecture_compare import load_arch_config
    from src.data import load_samples
    from src.device_benchmark import run_benchmark, summarize, write_report, device_environment
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--policies',nargs='+',default=['COMMON','HYBRID','ALWAYS3'])
    p.add_argument('--imagens',type=int,default=8,help='Quantidade de imagens de samples.csv (balanceadas por classe).')
    p.add_argument('--pasta',default=None,help='Alternativa: usa todas as imagens desta pasta.')
    p.add_argument('--modelos',default=None,help='Registro JSON de modelos (.tflite ou .onnx).')
    p.add_argument('--carregamento',choices=['sequential','resident'],default='sequential',
                   help='sequential: carrega um modelo por vez (menos RAM). resident: mantem os 3 carregados.')
    p.add_argument('--repeticoes',type=int,default=3)
    p.add_argument('--aquecimento',type=int,default=1)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--orcamento-ms',type=float,default=None,help='Meta de tempo por captura (p95).')
    p.add_argument('--orcamento-mib',type=float,default=None,help='Meta de RSS de pico do processo.')
    p.add_argument('--saida',default='results/raspberry/fluxo_completo')
    args=p.parse_args()
    cfg=load_arch_config(ROOT)
    if args.pasta:
        folder=Path(args.pasta)
        images=sorted(x for x in folder.iterdir() if x.suffix.lower() in {'.jpg','.jpeg','.png','.bmp','.tif','.tiff'})
    else:
        samples=load_samples(ROOT,cfg)
        each=max(1,args.imagens//max(1,samples['class'].nunique()))
        chosen=samples.groupby('class',group_keys=False).head(each).head(args.imagens)
        images=[ROOT/x for x in chosen.path]
    if not images:raise ValueError('Nenhuma imagem encontrada.')
    raw=run_benchmark(ROOT,cfg,images,args.policies,args.modelos,args.repeticoes,args.aquecimento,
                      args.threads,args.carregamento)
    summary=summarize(raw,args.orcamento_ms,args.orcamento_mib)
    env=device_environment()
    out=ROOT/args.saida
    write_report(out,raw,summary,env,args.modelos)
    print(summary.to_string(index=False),flush=True)
    print('Relatorio:',out/'RELATORIO.md')


if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,RuntimeError) as exc:
        print('ERRO:',exc,file=sys.stderr);raise SystemExit(2) from exc
