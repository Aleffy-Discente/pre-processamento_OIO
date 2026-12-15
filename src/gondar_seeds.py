"""Consolidacao de varias sementes do estudo exploratorio de quatro pastas (Gondar).

Responde a Prioridade A do plano de melhoria (relatorios/07):
- descobre TODAS as sementes ja treinadas no disco, sem depender de
  ``training_seeds`` do JSON (assim treinar 43 e 44 nao apaga a comparacao da 42);
- calcula media, desvio e amplitude das metricas de teste por politica;
- mede se a diferenca pareada entre politicas tem o mesmo sinal em todas as sementes;
- registra, a partir de ``training_history.csv``, a epoca escolhida pela menor perda
  de validacao (criterio pre-definido) e a que seria escolhida pelo maior F1 de
  validacao, sem trocar o criterio depois de ver o teste;
- reavalia as previsoes por resolucao original (Prioridade B2), reaproveitando
  ``gondar_followup.predictions_tables``.

Nada aqui treina, altera particoes ou escolhe vencedor clinico.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .gondar_multiclass import compare_predictions

SEED_DIR = re.compile(r'^seed_(\d+)$')
SUMMARY_METRICS = ('accuracy', 'macro_f1', 'balanced_accuracy', 'macro_roc_auc_ovr')


def discover_predictions(output_root: Path, policies=None):
    """Retorna (DataFrame com todas as previsoes, inventario de arquivos)."""
    output_root = Path(output_root)
    rows, inventory = [], []
    if not output_root.is_dir():
        raise FileNotFoundError(output_root)
    for seed_dir in sorted(output_root.iterdir()):
        match = SEED_DIR.match(seed_dir.name)
        if not match or not seed_dir.is_dir():
            continue
        seed = int(match.group(1))
        for policy_dir in sorted(p for p in seed_dir.iterdir() if p.is_dir()):
            if policies and policy_dir.name not in policies:
                continue
            file = policy_dir / 'predictions.csv'
            meta_file = policy_dir / 'model_metadata.json'
            meta = json.loads(meta_file.read_text(encoding='utf8')) if meta_file.is_file() else {}
            inventory.append(dict(seed=seed, policy=policy_dir.name, predictions=file.is_file(),
                                  training_device=meta.get('training_device', ''),
                                  training_epochs=meta.get('training_epochs', np.nan),
                                  preprocess_fingerprint=meta.get('preprocess_fingerprint', ''),
                                  split_sha256=meta.get('split_sha256', '')))
            if file.is_file():
                rows.append(pd.read_csv(file, dtype={'image_id': str, 'group_id': str}))
    if not rows:
        raise FileNotFoundError('Nenhum predictions.csv encontrado em ' + str(output_root))
    return pd.concat(rows, ignore_index=True), pd.DataFrame(inventory)


def check_comparability(inventory: pd.DataFrame):
    """Sinaliza sementes treinadas com particao ou pre-processamento diferente."""
    problems = []
    for column in ('split_sha256', 'preprocess_fingerprint'):
        values = set(inventory[column].dropna()) - {''}
        if len(values) > 1:
            problems.append(f'{column} difere entre execucoes: {sorted(values)}')
    return problems


def checkpoint_criteria(output_root: Path, policies=None):
    """Compara, por semente e politica, a epoca de menor perda e a de maior F1 na validacao."""
    rows = []
    for history_file in sorted(Path(output_root).glob('seed_*/*/training_history.csv')):
        policy = history_file.parent.name
        if policies and policy not in policies:
            continue
        seed = int(SEED_DIR.match(history_file.parent.parent.name).group(1))
        h = pd.read_csv(history_file)
        if h.empty:
            continue
        by_loss = h.loc[h.validation_loss.idxmin()]
        by_f1 = h.loc[h.validation_macro_f1.idxmax()]
        rows.append(dict(seed=seed, policy=policy, epochs_run=len(h),
                         epoch_min_val_loss=int(by_loss.epoch),
                         val_f1_at_min_loss=float(by_loss.validation_macro_f1),
                         epoch_max_val_f1=int(by_f1.epoch),
                         val_f1_max=float(by_f1.validation_macro_f1),
                         same_epoch=bool(int(by_loss.epoch) == int(by_f1.epoch)),
                         total_training_s=float(h.elapsed_s.sum()) if 'elapsed_s' in h else np.nan,
                         selected_criterion='menor perda de validacao (pre-definido)'))
    return pd.DataFrame(rows)


def seed_stability(overall: pd.DataFrame, per_class: pd.DataFrame, split='test'):
    """Media, desvio, minimo e maximo entre sementes, por politica."""
    o = overall[overall.split == split]
    rows = []
    for policy, g in o.groupby('policy'):
        row = dict(policy=policy, n_seeds=int(g.seed.nunique()), seeds=' '.join(map(str, sorted(g.seed.unique()))))
        for m in SUMMARY_METRICS:
            values = g[m].astype(float)
            row[m + '_mean'] = float(values.mean())
            row[m + '_sd'] = float(values.std(ddof=1)) if len(values) > 1 else float('nan')
            row[m + '_min'] = float(values.min())
            row[m + '_max'] = float(values.max())
        pc = per_class[(per_class.split == split) & (per_class.policy == policy)]
        for cls, gc in pc.groupby('source_class'):
            row['recall_' + cls + '_mean'] = float(gc.recall.mean())
            row['recall_' + cls + '_min'] = float(gc.recall.min())
        rows.append(row)
    return pd.DataFrame(rows)


def paired_consistency(deltas: pd.DataFrame):
    """Para cada par e metrica: quantas sementes favorecem A e quantas tem IC95 sem o zero."""
    if deltas.empty:
        return pd.DataFrame()
    rows = []
    for (a, b, metric), g in deltas.groupby(['policy_a', 'policy_b', 'metric']):
        d = g.delta_a_minus_b.astype(float)
        rows.append(dict(policy_a=a, policy_b=b, metric=metric, n_seeds=int(g.seed.nunique()),
                         mean_delta=float(d.mean()), min_delta=float(d.min()), max_delta=float(d.max()),
                         seeds_a_better=int((d > 0).sum()), seeds_b_better=int((d < 0).sum()),
                         seeds_ci_excludes_zero=int(((g.ci95_low > 0) | (g.ci95_high < 0)).sum()),
                         same_sign_all_seeds=bool((d > 0).all() or (d < 0).all())))
    return pd.DataFrame(rows)


def _fmt(df):
    return df.to_string(index=False, float_format=lambda v: f'{v:.4f}') if len(df) else 'Nenhum dado.'


def consolidate(root: Path, settings: dict, output_root: Path | None = None, policies=None):
    """Gera os CSV e o RELATORIO_SEMENTES.md na pasta de resultados."""
    root = Path(root)
    out = Path(output_root) if output_root else root / settings['output_root']
    policies = list(policies or settings['policies'])
    predictions, inventory = discover_predictions(out, policies)
    settings = dict(settings, policies=policies)
    # Somente sementes em que TODAS as politicas existem entram na comparacao pareada.
    complete = predictions.groupby('seed').policy.nunique()
    complete_seeds = sorted(int(s) for s in complete[complete == predictions.policy.nunique()].index)
    incomplete = sorted(set(predictions.seed.astype(int)) - set(complete_seeds))
    predictions = predictions[predictions.seed.isin(complete_seeds)]
    overall, per_class, matrices, deltas = compare_predictions(predictions, settings)
    stability = seed_stability(overall, per_class)
    consistency = paired_consistency(deltas)
    checkpoints = checkpoint_criteria(out, policies)
    problems = check_comparability(inventory)
    files = {'sementes_inventario.csv': inventory, 'metrics_overall.csv': overall,
             'metrics_per_class.csv': per_class, 'confusion_matrices.csv': matrices,
             'paired_delta_bootstrap.csv': deltas, 'estabilidade_entre_sementes.csv': stability,
             'consistencia_pareada_entre_sementes.csv': consistency,
             'criterio_checkpoint.csv': checkpoints}
    try:
        from .gondar_followup import predictions_tables, load_study
        _, frame = load_study(root)
        by_res_class, by_res, ctrl512, _ = predictions_tables(frame, predictions)
        files.update({'acertos_por_resolucao_e_classe.csv': by_res_class,
                      'acertos_por_resolucao.csv': by_res, 'reanalise_512_tres_classes.csv': ctrl512})
    except (FileNotFoundError, ValueError, KeyError) as exc:
        problems.append('Reanalise por resolucao nao executada: ' + str(exc))
        ctrl512 = pd.DataFrame()
    for name, df in files.items():
        df.to_csv(out / name, index=False)
    n = len(complete_seeds)
    lines = ['# Consolidacao entre sementes (estudo EXPLORATORIO de quatro pastas)', '',
             f'Sementes completas usadas: {", ".join(map(str, complete_seeds)) or "nenhuma"}.',
             f'Sementes incompletas (ignoradas na comparacao): {", ".join(map(str, incomplete)) or "nenhuma"}.', '']
    if n < 3:
        lines += [f'**ATENCAO:** apenas {n} semente(s). O plano pede pelo menos 42, 43 e 44 antes de '
                  'falar em estabilidade. Rode `scripts\\treinar_sementes.bat`.', '']
    if problems:
        lines += ['## Avisos de comparabilidade', ''] + ['- ' + p for p in problems] + ['']
    lines += ['## Estabilidade no teste (media, desvio, minimo, maximo)', '', _fmt(stability), '',
              '## Diferencas pareadas: consistencia entre sementes', '',
              'Uma vantagem so e candidata a estavel se tiver o mesmo sinal em todas as sementes.', '',
              _fmt(consistency[consistency.metric.isin(('macro_f1', 'recall_glaucoma'))]
                   if len(consistency) else consistency), '',
              '## Criterio de selecao do checkpoint', '',
              'O criterio pre-definido continua sendo a MENOR PERDA de validacao. A coluna de F1 serve apenas '
              'para transparencia: trocar o criterio depois de ver o teste introduz vies de selecao.', '',
              _fmt(checkpoints), '',
              '## Reanalise no recorte 512x512 (normal, RD, glaucoma)', '', _fmt(ctrl512), '',
              '## Limites', '',
              '- Rotulos sao pastas de origem, nao diagnosticos independentes.',
              '- O teste ja foi consultado; serve para estabilidade, nao para confirmacao.',
              '- Nao declarar vencedor clinico com base neste relatorio.']
    (out / 'RELATORIO_SEMENTES.md').write_text('\n'.join(lines), encoding='utf8')
    return dict(output=str(out), complete_seeds=complete_seeds, incomplete_seeds=incomplete,
                warnings=problems)
