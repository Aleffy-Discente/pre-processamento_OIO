"""Etapa A do recorte do disco: inspecao (sem treino) e treino pareado das politicas _DISCO.

Exemplos:
  python scripts/recorte_disco.py --inspecionar
  python scripts/recorte_disco.py --treinar --exigir-gpu
  python scripts/recorte_disco.py --treinar --seeds 42 --policies COMMON COMMON_DISCO
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DEFAULT = ['COMMON', 'COMMON_DISCO', 'ALWAYS3', 'ALWAYS3_DISCO', 'HYBRID', 'HYBRID_DISCO']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--inspecionar', action='store_true')
    p.add_argument('--particao', default='validation', choices=['train', 'validation', 'test', 'all'])
    p.add_argument('--treinar', action='store_true')
    p.add_argument('--policies', nargs='+', default=DEFAULT)
    p.add_argument('--seeds', nargs='+', type=int, default=[42, 43, 44])
    p.add_argument('--epochs', type=int, default=None)
    p.add_argument('--piloto', action='store_true')
    p.add_argument('--sobrescrever', action='store_true')
    p.add_argument('--exigir-gpu', action='store_true')
    a = p.parse_args()
    if not (a.inspecionar or a.treinar):
        p.error('Escolha --inspecionar e/ou --treinar.')
    if a.inspecionar:
        from src.disc_policies import inspect_crops
        print(json.dumps(inspect_crops(ROOT, a.particao), indent=2), flush=True)
    if a.treinar:
        from src.disc_policies import DISC_POLICIES, BASE_POLICIES, evaluate_disc_policy, module_fingerprint
        from src.filter_isolation import train_isolation
        from src.gondar_multiclass import load_settings
        from src.gondar_seeds import consolidate
        from src.training_environment import TrainingEnvironmentLog
        out = ROOT / 'results/gondar/recorte_disco_v1'
        with TrainingEnvironmentLog(out, label='recorte_disco', seeds=a.seeds, policies=a.policies) as env:
            if a.exigir_gpu and not env.info.get('cuda_available'):
                raise RuntimeError('--exigir-gpu: CUDA nao detectado.')
            result = train_isolation(ROOT, a.policies, a.seeds, a.epochs, None, a.piloto, a.sobrescrever,
                                     evaluator=evaluate_disc_policy,
                                     known_policies=set(DISC_POLICIES) | set(BASE_POLICIES),
                                     output_name='recorte_disco_v1', fingerprint=module_fingerprint)
        if len(a.policies) >= 2:
            summary = consolidate(ROOT, load_settings(ROOT), Path(result), policies=a.policies)
            print('Consolidado:', summary['complete_seeds'], '->', Path(result) / 'RELATORIO_SEMENTES.md', flush=True)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print('ERRO:', exc, file=sys.stderr)
        raise SystemExit(2) from exc
