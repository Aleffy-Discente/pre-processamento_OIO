"""Impacto de quase-duplicatas entre particoes (Prioridade B1 do plano de melhoria).

Le ``candidatos_duplicatas.csv`` (gerado por ``scripts/auditar_vieses_gondar.py
--buscar-semelhantes``), separa pares FORTES (distancias muito pequenas, em geral a
mesma foto reexportada) de pares FRACOS (muitos falsos positivos), junta os pares
fortes em grupos e mede:

- quantas imagens de validacao/teste tem uma copia forte no treino (vazamento);
- quantos grupos misturam classes de pasta (rotulo conflitante);
- o desempenho dos modelos ja treinados no teste COM e SEM essas imagens.

Nao altera a particao original: a semente 42 continua comparavel. Gera
``teste_limpo_ids.csv`` para reavaliar e ``grupos_quase_duplicatas.csv`` para que um
futuro split v2 mantenha cada grupo inteiro na mesma particao.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

STRONG_P = 2
STRONG_D = 4


def classify_pairs(pairs: pd.DataFrame, strong_p=STRONG_P, strong_d=STRONG_D):
    pairs = pairs.copy()
    pairs['forca'] = np.where((pairs.p_distance <= strong_p) & (pairs.d_distance <= strong_d), 'forte', 'fraco')
    return pairs


def clusters(pairs: pd.DataFrame):
    """Componentes conexas dos pares fortes (union-find). Retorna image_id -> cluster."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs[['image_id_a', 'image_id_b']].astype(str).itertuples(index=False):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return {k: 'dup_' + find(k) for k in parent}


def leakage_table(frame: pd.DataFrame, strong: pd.DataFrame):
    """Imagens de validacao/teste com copia forte em OUTRA particao anterior (treino ou validacao)."""
    cluster = clusters(strong)
    f = frame[['image_id', 'split', 'source_class']].copy()
    f['image_id'] = f.image_id.astype(str)
    f['dup_cluster'] = f.image_id.map(cluster)
    rows = []
    for cid, g in f.dropna(subset=['dup_cluster']).groupby('dup_cluster'):
        splits = set(g.split)
        classes = set(g.source_class)
        for item in g.itertuples(index=False):
            others = g[g.image_id != item.image_id]
            rows.append(dict(image_id=item.image_id, split=item.split, source_class=item.source_class,
                             dup_cluster=cid, cluster_size=len(g),
                             copy_in_train=bool((others.split == 'train').any()),
                             copy_in_validation=bool((others.split == 'validation').any()),
                             cluster_splits='+'.join(sorted(splits)),
                             cluster_classes='+'.join(sorted(classes)),
                             conflicting_labels=len(classes) > 1))
    return pd.DataFrame(rows, columns=['image_id', 'split', 'source_class', 'dup_cluster', 'cluster_size',
                                       'copy_in_train', 'copy_in_validation', 'cluster_splits',
                                       'cluster_classes', 'conflicting_labels'])


def impact_on_predictions(predictions: pd.DataFrame, leaked_ids, classes):
    """Metricas no teste completo, so nas imagens vazadas e no teste limpo."""
    from .gondar_multiclass import metrics
    leaked_ids = set(map(str, leaked_ids))
    score_cols = ['score_' + c for c in classes]
    rows = []
    test = predictions[predictions.split == 'test'].copy()
    test['image_id'] = test.image_id.astype(str)
    test['leaked'] = test.image_id.isin(leaked_ids)
    for (seed, policy), g in test.groupby(['seed', 'policy']):
        for subset, part in (('teste_completo', g), ('somente_vazadas', g[g.leaked]), ('teste_limpo', g[~g.leaked])):
            if part.empty:
                continue
            y = part.truth.to_numpy(int)
            pred = part[score_cols].to_numpy(float).argmax(1)
            row = dict(seed=seed, policy=policy, subset=subset, n=len(part), accuracy=float((pred == y).mean()))
            if part.truth.nunique() == len(classes):
                overall, per, _ = metrics(y, part[score_cols].to_numpy(float), classes)
                row['macro_f1'] = overall['macro_f1']
                for r in per.itertuples(index=False):
                    row['recall_' + r.source_class] = r.recall
            rows.append(row)
    return pd.DataFrame(rows)


def run(root: Path, audit_dir: Path | None = None, predictions_file: Path | None = None):
    from .gondar_multiclass import load_settings, read_split
    root = Path(root)
    settings = load_settings(root)
    audit_dir = Path(audit_dir or root / 'results/gondar/auditoria_v2')
    pairs_file = audit_dir / 'candidatos_duplicatas.csv'
    if not pairs_file.is_file():
        raise FileNotFoundError(f'{pairs_file} nao existe. Rode scripts/auditar_vieses_gondar.py --buscar-semelhantes.')
    pairs = classify_pairs(pd.read_csv(pairs_file, dtype={'image_id_a': str, 'image_id_b': str}))
    strong = pairs[pairs.forca == 'forte']
    frame = read_split(root, settings, check_files=False)
    table = leakage_table(frame, strong)
    leaked = table[table.split.isin(('validation', 'test')) & table.copy_in_train]
    test_ids = frame.loc[frame.split == 'test', 'image_id'].astype(str)
    clean = test_ids[~test_ids.isin(set(leaked.image_id))]
    pairs.to_csv(audit_dir / 'pares_classificados.csv', index=False)
    table.to_csv(audit_dir / 'grupos_quase_duplicatas.csv', index=False)
    leaked.to_csv(audit_dir / 'vazamento_val_teste.csv', index=False)
    pd.DataFrame({'image_id': clean}).to_csv(audit_dir / 'teste_limpo_ids.csv', index=False)
    predictions_file = Path(predictions_file or root / settings['output_root'] / 'all_predictions.csv')
    impact = pd.DataFrame()
    if predictions_file.is_file():
        preds = pd.read_csv(predictions_file, dtype={'image_id': str, 'group_id': str})
        impact = impact_on_predictions(preds, leaked.image_id, settings['class_names'])
        impact.to_csv(audit_dir / 'impacto_vazamento.csv', index=False)
    leaked_test = leaked[leaked.split == 'test']
    conflicting = table[table.conflicting_labels].dup_cluster.nunique() if len(table) else 0
    fmt = lambda df: df.to_string(index=False, float_format=lambda v: f'{v:.4f}') if len(df) else 'Nenhum.'
    lines = ['# Vazamento por quase-duplicatas', '',
             f'Pares candidatos: {len(pairs)}; fortes (pHash <= {STRONG_P} e dHash <= {STRONG_D}): {len(strong)}.',
             f'Grupos de quase-duplicatas fortes: {table.dup_cluster.nunique() if len(table) else 0}; '
             f'com classes de pasta diferentes: {conflicting}.',
             f'Imagens de TESTE com copia forte no treino: {len(leaked_test)} de {len(test_ids)} '
             f'({len(leaked_test) / max(1, len(test_ids)):.1%}).',
             f'Imagens de VALIDACAO com copia forte no treino: {int((leaked.split == "validation").sum())}.', '',
             'Por classe (teste):', '', fmt(leaked_test.source_class.value_counts().rename_axis('classe')
                                          .reset_index(name='n')), '',
             '## Desempenho dos modelos ja treinados', '',
             'Se `somente_vazadas` for bem melhor que `teste_limpo`, parte do acerto vem de memorizar copias.', '',
             fmt(impact), '',
             '## Como usar', '',
             '- `teste_limpo_ids.csv`: reavalie qualquer modelo apenas nessas imagens de teste.',
             '- `grupos_quase_duplicatas.csv`: num split v2, mantenha cada `dup_cluster` inteiro numa unica particao.',
             '- Pares fracos (pHash 3 a 5) tem muitos falsos positivos: revise visualmente antes de usar.',
             '- Semelhanca perceptual nao comprova mesmo paciente; e um controle minimo, nao um ID de paciente.']
    (audit_dir / 'RELATORIO_VAZAMENTO.md').write_text('\n'.join(lines), encoding='utf8')
    return dict(pairs=len(pairs), strong_pairs=len(strong), leaked_test=len(leaked_test),
                leaked_validation=int((leaked.split == 'validation').sum()), test_images=len(test_ids),
                conflicting_label_clusters=int(conflicting))
