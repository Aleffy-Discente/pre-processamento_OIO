"""Estudo multibase: COMMON x HYBRID x ALWAYS3 (e recorte do disco) por doenca, com base externa.

Cada doenca vira uma tarefa binaria (doente x nao doente) DENTRO das mesmas bases, para que a
resolucao ou a camera nao entreguem a resposta (o problema do Gondar, relatorios 13 e 18).
Com duas ou mais bases, cada base e o teste uma vez (as outras treinam e validam). O limiar e
escolhido na validacao para a sensibilidade alvo; o teste e uma base que o modelo nunca viu.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

# tarefa: (coluna no labels.csv, perfil da arquitetura, bases)
TASKS = {
    'glaucoma': ('glaucoma', 'glaucoma', ['REFUGE', 'ORIGA', 'G1020', 'PAPILA']),
    'rdr': ('rdr', 'dr', ['IDRiD', 'Messidor2']),
    'amd': ('amd', 'amd', ['ADAM']),
}
BASE_POLICIES = ['COMMON', 'HYBRID', 'ALWAYS3']
DISC_POLICIES = ['COMMON_DISCO', 'HYBRID_DISCO', 'ALWAYS3_DISCO']


def _find_base_dir(root: Path, name: str):
    for d in root.iterdir() if root.is_dir() else []:
        if d.is_dir() and d.name.lower() == name.lower():
            return d
    return None


def read_bases(root, task: str, bases=None, exclude_splits=None):
    """Junta as bases da tarefa. Descarta imagens que faltam no disco e rotulos incertos (-1 ou vazio)."""
    root = Path(root)
    column = TASKS[task][0]
    bases = list(bases or TASKS[task][2])
    frames, report = [], []
    for name in bases:
        d = _find_base_dir(root, name)
        if d is None or not (d / 'labels.csv').is_file():
            report.append(dict(base=name, rotuladas=0, faltando=0, incertos=0, usadas=0, positivos=0))
            continue
        L = pd.read_csv(d / 'labels.csv', low_memory=False)
        drop = (exclude_splits or {}).get(name, [])
        if drop and 'orig_split' in L:
            L = L[~L['orig_split'].astype(str).isin(drop)].reset_index(drop=True)
        y = pd.to_numeric(L.get(column), errors='coerce')
        have = set(os.listdir(d / 'images')) if (d / 'images').is_dir() else set()
        names = L['file'].astype(str).map(os.path.basename) if 'file' in L else L['orig_name'].astype(str)
        present = names.isin(have)
        certain = y.isin([0, 1])
        keep = present & certain
        f = pd.DataFrame(dict(image_id=L.loc[keep, 'image_id'].astype(str).values,
                              path=[str(d / 'images' / n) for n in names[keep]],
                              mask_path='', base=name,
                              camera=L.loc[keep, 'camera'].fillna('').astype(str).values if 'camera' in L else '',
                              label=y[keep].astype(int).values))
        frames.append(f)
        report.append(dict(base=name, rotuladas=int(certain.sum()), faltando=int((~present & certain).sum()),
                           incertos=int((~certain).sum()), usadas=int(keep.sum()), positivos=int(f.label.sum())))
    frame = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(
        columns=['image_id', 'path', 'mask_path', 'base', 'camera', 'label'])
    return frame, pd.DataFrame(report)


def folds(bases):
    """Uma rodada por base de teste; com uma base so, divisao interna (None)."""
    return list(bases) if len(bases) > 1 else [None]


def external_split(frame: pd.DataFrame, test_base, val_frac: float = 0.2, seed: int = 20261216,
                   internal=(0.6, 0.2, 0.2)) -> pd.DataFrame:
    """test_base vira o teste inteiro; o resto e dividido treino/validacao estratificado por base x rotulo.
    Sem test_base, divide a(s) base(s) em treino/validacao/teste."""
    rng = np.random.default_rng(int(seed))
    out = frame.copy().reset_index(drop=True)
    out['split'] = 'train'
    fr = (1 - val_frac, val_frac, 0.0) if test_base is not None else internal
    if test_base is not None:
        out.loc[out.base == test_base, 'split'] = 'test'
    pool = out[out.split == 'train']
    for _, idx in pool.groupby(['base', 'label']).groups.items():
        idx = np.array(sorted(idx))
        rng.shuffle(idx)
        n = len(idx)
        a = int(round(fr[0] * n))
        b = a + max(1, int(round(fr[1] * n))) if n > 2 else a + (1 if n > 1 else 0)
        out.loc[idx[a:b], 'split'] = 'validation'
        if test_base is None:
            out.loc[idx[b:], 'split'] = 'test'
    return out


def measure_cost(images, cfg, policies, repeats: int = 3) -> pd.DataFrame:
    """Tempo do pre-processamento da arquitetura inteira (as tres vistas) por imagem, nesta maquina."""
    from .disc_policies import evaluate_disc_policy
    rows = []
    for policy in policies:
        times = []
        for _ in range(int(repeats)):
            for rgb in images:
                t = perf_counter()
                evaluate_disc_policy(rgb, cfg, policy)
                times.append((perf_counter() - t) * 1000)
        rows.append(dict(policy=policy, ms_median=float(np.median(times)), ms_p90=float(np.quantile(times, .9)),
                         n=len(times)))
    t = pd.DataFrame(rows)
    ref = t.loc[t.policy == 'COMMON', 'ms_median']
    t['ms_vs_common'] = t.ms_median / float(ref.iloc[0]) if len(ref) else np.nan
    return t


def summarize(preds: pd.DataFrame, targets, repeats: int = 1000, seed: int = 0):
    """Pontos de operacao por (tarefa, rodada, politica, semente) e a media por politica."""
    from .glaucoma_binary import auc, operating_points
    tables = []
    for (task, fold, policy, s), g in preds.groupby(['task', 'fold', 'policy', 'seed'], dropna=False):
        t = operating_points(g[g.split == 'validation'], g[g.split == 'test'], targets, repeats, seed + int(s))
        t.insert(0, 'seed', s); t.insert(0, 'policy', policy); t.insert(0, 'fold', fold); t.insert(0, 'task', task)
        t['test_auc'] = auc(g[g.split == 'test'].truth, g[g.split == 'test'].score)
        tables.append(t)
    table = pd.concat(tables, ignore_index=True)
    mean = (table.groupby(['task', 'policy', 'target'])
            .agg(test_auc=('test_auc', 'mean'), test_sens=('test_sens', 'mean'), test_spec=('test_spec', 'mean'),
                 fn=('fn', 'sum'), fp=('fp', 'sum'), n_pos=('n_pos', 'sum'), n_neg=('n_neg', 'sum'),
                 n_folds=('fold', 'nunique'), n_seeds=('seed', 'nunique')).reset_index())
    return table, mean


def run_study(root, data_root, cfg: dict, tasks=None, policies=None, seeds=None, cost_images: int = 30) -> Path:
    """Treina todas as combinacoes (com cache por arquivo) e escreve o relatorio."""
    from .data import load_config, read_rgb
    from .glaucoma_binary import train_binary
    from .training_environment import TrainingEnvironmentLog
    root = Path(root)
    out = Path(cfg['output_root']); out = out if out.is_absolute() else root / out
    out.mkdir(parents=True, exist_ok=True)
    tasks = list(tasks or cfg['tasks'])
    seeds = [int(s) for s in (seeds or cfg['seeds'])]
    preds, reports, costs = [], [], []
    with TrainingEnvironmentLog(out, label='multibase', seeds=seeds, tasks=tasks):
        for task in tasks:
            column, profile, bases = TASKS[task]
            frame, rep = read_bases(data_root, task, cfg.get('bases', {}).get(task, bases), cfg.get('exclude_splits'))
            rep.insert(0, 'task', task)
            reports.append(rep)
            used = [b for b in rep[rep.usadas > 0].base]
            pol = list(policies or cfg['policies'].get(task, BASE_POLICIES))
            if not used:
                print(f'[{task}] nenhuma base disponivel; pulando', flush=True)
                continue
            sample = frame.sample(frac=1, random_state=0).groupby('base').head(max(1, cost_images // len(used)))
            arch = load_config(root)
            costs.append(measure_cost([read_rgb(p) for p in sample.path], arch, pol, repeats=1).assign(task=task))
            for fold in folds(used):
                split = external_split(frame, fold, seed=int(cfg.get('split_seed', 20261216)))
                split = split.rename(columns={'label': column}) if column != 'label' else split
                if column != 'label':
                    split['label'] = split[column]
                fname = fold or 'interna'
                for seed in seeds:
                    for policy in pol:
                        f = out / task / f'teste_{fname}' / f'seed_{seed}' / policy / 'predictions.csv'
                        if f.is_file():
                            preds.append(pd.read_csv(f, dtype={'image_id': str}))
                            continue
                        print(f'[{task}] teste={fname} {policy} seed={seed}', flush=True)
                        c = dict(cfg, profile=profile, label_column=column)
                        p = train_binary(root, c, policy, seed, split).assign(fold=fname, task=task)
                        f.parent.mkdir(parents=True, exist_ok=True)
                        p.to_csv(f, index=False)
                        preds.append(p)
    report = pd.concat(reports, ignore_index=True)
    report.to_csv(out / 'bases_usadas.csv', index=False)
    cost = pd.concat(costs, ignore_index=True) if costs else pd.DataFrame()
    cost.to_csv(out / 'custo_preprocessamento.csv', index=False)
    if not preds:
        return out
    preds = pd.concat(preds, ignore_index=True)
    preds.to_csv(out / 'all_predictions.csv', index=False)
    table, mean = summarize(preds, cfg['sensitivity_targets'], int(cfg['bootstrap_repeats']),
                            int(cfg['bootstrap_seed']))
    table.to_csv(out / 'pontos_de_operacao.csv', index=False)
    mean.to_csv(out / 'pontos_de_operacao_media.csv', index=False)
    _write_report(out, report, cost, mean, float(cfg['primary_target']))
    return out


def _write_report(out: Path, report, cost, mean, target):
    fmt = lambda df: df.to_string(index=False, float_format=lambda v: f'{v:.3f}')
    prim = mean[mean.target == target].copy()
    if len(cost):
        prim = prim.merge(cost[['task', 'policy', 'ms_median', 'ms_vs_common']], on=['task', 'policy'], how='left')
    lines = ['# COMMON x HYBRID x ALWAYS3 por doenca, com base externa', '',
             'Cada base e o teste uma vez (as outras treinam e validam). Limiar escolhido SO na validacao.',
             f'`fn` e `fp` sao somados em todas as rodadas e sementes; alvo de sensibilidade = {target}.', '',
             '## Bases usadas', '', fmt(report), '',
             '## Acerto e custo no alvo principal', '', fmt(prim), '',
             '`ms_median` = pre-processamento das tres vistas por imagem nesta maquina (CPU); `ms_vs_common` = custo',
             'relativo ao COMMON. No Raspberry Pi 4 os tempos sao maiores, mas a proporcao costuma se manter;',
             'confirme com `oio.bat raspberry`.', '',
             '## Todos os pontos de operacao (media)', '', fmt(mean)]
    (out / 'RELATORIO.md').write_text('\n'.join(lines), encoding='utf8')
