"""Exporta um modelo treinado do estudo de quatro pastas para ONNX (para medir no Raspberry Pi).

Exemplo:
  python scripts/exportar_modelo_onnx.py --seed 42 --policy ALWAYS3
Gera models/gondar_multiclass_ALWAYS3_seed42.onnx, com entrada [1,3,3,224,224].
O modelo continua sendo um classificador EXPLORATORIO de pastas, nao um diagnostico.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--policy',default='ALWAYS3')
    p.add_argument('--saida',default=None)
    args=p.parse_args()
    import torch
    from src.gondar_multiclass import load_settings
    from src.gondar_multiclass_train import create_model
    settings=load_settings(ROOT)
    folder=ROOT/settings['output_root']/f'seed_{args.seed}'/args.policy
    state=folder/'model_state.pt'
    if not state.is_file():raise FileNotFoundError(state)
    settings=dict(settings,pretrained='none')  # os pesos vem do arquivo treinado
    model=create_model(args.seed,settings)
    model.load_state_dict(torch.load(state,map_location='cpu'))
    model.eval()
    size=int(settings['input_size'])
    out=Path(args.saida) if args.saida else ROOT/'models'/f'gondar_multiclass_{args.policy}_seed{args.seed}.onnx'
    out.parent.mkdir(parents=True,exist_ok=True)
    torch.onnx.export(model,torch.zeros(1,3,3,size,size),str(out),input_names=['views'],output_names=['logits'],
                      opset_version=17)
    registry=out.with_suffix('.registro.json')
    registry.write_text(json.dumps({'format':'multiview','models':{args.policy:out.relative_to(ROOT).as_posix()}},indent=2))
    print('Modelo:',out);print('Registro para o benchmark:',registry)


if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,RuntimeError) as exc:
        print('ERRO:',exc,file=sys.stderr);raise SystemExit(2) from exc
