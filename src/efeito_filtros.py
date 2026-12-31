"""Estudo P07: os filtros ajudam frente a so recortar o campo e redimensionar (GEOMETRY)?

Mesmas bases, divisoes e descartes do P04, com a EfficientNet-B0 a 224 px. Parte A: foto original. Parte B: os
mesmos modelos, sem treino novo, em fotos reduzidas e pioradas ANTES do pre-processamento. O limiar sai SO da
validacao com foto original. Nenhuma funcao de vista, de piora ou de ativacao recebe o rotulo.
"""
from __future__ import annotations

import hashlib
import json
import random
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

from . import efficientnet as ef
from . import glaucoma_generalizacao as gg
from .architecture_compare import evaluate_policy
from .data import load_config, read_rgb
from .glaucoma_binary import MEAN, STD, auc, choose_threshold_for_sensitivity
from .multibase import TASKS
from .quality import degrade, fov_mask, resize_long, review_reasons

ORIGINAL, REFERENCIA_REDUZIDA = 'original', 'ref1024'
CRITERIO = """Efeito (regra do P04): a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem
o mesmo sinal nas tres sementes. A favor numa doenca: glaucoma, efeito em >= 2 das 3 bases; retinopatia, nas 2; DMRI,
efeito e IC95% sem o zero. "Contra" usa a mesma regra com o sinal oposto. Diferenca = braco - GEOMETRY.

| Leitura | Se | Entao |
|---|---|---|
| F1. HYBRID x GEOMETRY, foto original | a favor em alguma doenca | manter a HYBRID nela |
| F2. ALWAYS3 x GEOMETRY, foto original | a favor em alguma doenca | propor filtro fixo nela, com o custo ao lado |
| F3. os dois x GEOMETRY, por tipo de piora | a favor em >= 1 doenca em >= 2 das 4 pioras | os filtros valem como protecao para camera ruim: planejar a HYBRID v2, com o desfoque corrigido |
| F1, F2 e F3 sem nada a favor | | propor a GEOMETRY como base (revisar D12) e levar o esforco para limiar, dados e Raspberry Pi |"""


# ---------- vistas ----------
def resize_view(img, size) -> np.ndarray:
    """Mesmo redimensionamento de `glaucoma_binary.render_view`."""
    interp = cv2.INTER_AREA if max(img.shape[:2]) > size else cv2.INTER_LINEAR
    return np.ascontiguousarray(cv2.resize(img, (size, size), interpolation=interp)).astype(np.uint8)


def policy_output(rgb, arch, policy, profile):
    """(saida da politica para o perfil, motivo do bloqueio dos filtros). GEOMETRY nunca aplica filtro."""
    state, outputs, _, _ = evaluate_policy(rgb, arch, policy)
    image = next(o['image'] for o in outputs if o['profile'] == profile)
    if policy == 'GEOMETRY':
        reason = ''
    elif not state.info['fov_reliable']:
        reason = 'fov_incerto'
    else:                               # ALWAYS3 aplica o filtro especifico mesmo com alerta; a etapa comum, nao
        reason = '+'.join(review_reasons(state.initial_flags))
    return image, reason


def load_views(root, frame, arm, profile, cfg) -> dict:
    """image_id -> vista da foto original, gerada em paralelo e guardada em PNG."""
    arch, size = load_config(root), int(cfg['tamanho'])
    cache = gg._path(root, cfg['cache_dir']) / 'vistas' / f'{arm}_{profile}' / str(size)

    def one(item):
        image_id, path = item
        f = cache / f'{image_id}.png'
        if f.is_file():
            return image_id, read_rgb(f)
        view = resize_view(policy_output(read_rgb(path), arch, arm, profile)[0], size)
        gg.write_rgb(f, view)
        return image_id, view

    with ThreadPoolExecutor(6) as ex:
        return dict(ex.map(one, zip(frame.image_id, frame.path)))


# ---------- fotos pioradas ----------
def reduce_long(rgb, side) -> np.ndarray:
    """Reduz o maior lado para `side`. Nunca amplia."""
    h, w = rgb.shape[:2]
    if max(h, w) <= side:
        return rgb
    scale = side / max(h, w)
    return cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)


def field_mask(rgb, arch) -> np.ndarray:
    """Mascara do campo de visao no tamanho da foto, para a piora nao alterar o fundo."""
    mask = fov_mask(resize_long(rgb, arch['work_size']), arch)[0]
    mask = cv2.resize(mask, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST)
    return mask if mask.sum() >= 32 else np.ones(rgb.shape[:2], np.uint8)


def conditions(cfg) -> list:
    return [REFERENCIA_REDUZIDA, *cfg['degradacoes']]


def degraded_photos(rgb, arch, cfg, image_id):
    """(condicao, foto): a referencia reduzida e cada piora, todas antes do pre-processamento."""
    small = reduce_long(rgb, int(cfg['lado_degradacao']))
    mask = field_mask(small, arch)
    yield REFERENCIA_REDUZIDA, small
    for kind, level in cfg['degradacoes'].items():
        yield kind, degrade(small, mask, kind, int(level), zlib.crc32(f'{image_id}|{kind}'.encode()))


def photo_views(path, image_id, arch, cfg, arms, profile):
    """Uma foto: vistas {(condicao, braco)} das condicoes pioradas e linhas de ativacao (original e pioradas)."""
    rgb, size = read_rgb(path), int(cfg['tamanho'])
    views, rows = {}, []
    photos = [(ORIGINAL, rgb), *degraded_photos(rgb, arch, cfg, image_id)]
    for cond, photo in photos:
        base = policy_output(photo, arch, cfg['referencia'], profile)[0]
        for arm in arms:
            image, reason = (base, '') if arm == cfg['referencia'] else policy_output(photo, arch, arm, profile)
            diff = np.abs(image.astype(np.int16) - base.astype(np.int16))
            rows.append((cond, arm, bool(diff.any()), float(diff.mean()), reason))
            if cond != ORIGINAL:
                views[(cond, arm)] = resize_view(image, size)
    return views, rows


def activation_table(rows) -> pd.DataFrame:
    """`rows` = (condicao, braco, alterada, mudanca media de pixel, motivo do bloqueio) por foto."""
    t = pd.DataFrame(rows, columns=['condicao', 'braco', 'alterada', 'mudanca', 'motivo'])
    out = []
    for (cond, arm), g in t.groupby(['condicao', 'braco'], sort=False):
        reasons = Counter(r for m in g.motivo if m for r in m.split('+'))
        out.append(dict(condicao=cond, braco=arm, fotos=len(g), alteradas_pct=100 * g.alterada.mean(),
                        mudanca_media=g.mudanca.mean(), bloqueadas_pct=100 * (g.motivo != '').mean(),
                        motivos=';'.join(f'{k}:{v}' for k, v in sorted(reasons.items()))))
    return pd.DataFrame(out)


# ---------- inferencia ----------
def load_model(cfg, path, device):
    import torch
    net = ef.create_model(cfg['rede'], 0, 'none', 1)
    net.load_state_dict(torch.load(path, map_location='cpu', weights_only=True))
    return net.to(device).eval()


def infer(model, views, device, batch) -> np.ndarray:
    """Mesma normalizacao e precisao mista da inferencia do treino."""
    import torch
    mean = torch.tensor(MEAN, device=device).view(1, 3, 1, 1)
    std = torch.tensor(STD, device=device).view(1, 3, 1, 1)
    out = []
    with torch.no_grad():
        for i in range(0, len(views), batch):
            x = torch.from_numpy(np.stack(views[i:i + batch]).transpose(0, 3, 1, 2).copy())
            x = (x.to(device).float() / 255 - mean) / std
            with torch.autocast(device.type, enabled=device.type == 'cuda'):
                logits = model(x)
            out.append(torch.sigmoid(logits[:, 0].float()).cpu().numpy())
    return np.concatenate(out) if out else np.array([])


def evaluate_degraded(root, cfg, test, arms, seeds, weights, task, chunk=128):
    """Parte B de uma base de teste. `test` = image_id, path, label, base. Devolve (previsoes, ativacao)."""
    import torch
    arch, profile = load_config(root), TASKS[task][1]
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    models = {(a, s): load_model(cfg, weights[(a, s)], device) for a in arms for s in seeds}
    conds = conditions(cfg)
    scores = {(c, a, s): [] for c in conds for a in arms for s in seeds}
    rows = []
    with ThreadPoolExecutor(6) as ex:
        for start in range(0, len(test), chunk):
            part = test.iloc[start:start + chunk]
            done = list(ex.map(lambda r: photo_views(r[1], r[0], arch, cfg, arms, profile),
                               zip(part.image_id, part.path)))
            for _, r in done:
                rows += r
            for c in conds:
                for a in arms:
                    views = [v[(c, a)] for v, _ in done]
                    for s in seeds:
                        scores[(c, a, s)].append(infer(models[(a, s)], views, device, int(cfg['batch_size'])))
    preds = [pd.DataFrame(dict(image_id=test.image_id.to_numpy(), condicao=c, braco=a, seed=s,
                               truth=test.label.to_numpy(int), score=np.concatenate(v), base=test.base.to_numpy()))
             for (c, a, s), v in scores.items()]
    return pd.concat(preds, ignore_index=True), activation_table(rows)


# ---------- custo ----------
def measure_cost(frames, arch, cfg) -> pd.DataFrame:
    """Tempo do pre-processamento (as tres vistas) por base e politica, em ordem sorteada."""
    c = cfg['custo']
    rng = random.Random(int(c['semente']))
    rows = []
    for base, frame in frames:
        picks = rng.sample(range(len(frame)), min(int(c['fotos']), len(frame)))
        images = [read_rgb(frame.path.iloc[i]) for i in picks]
        jobs = [(p, i) for p in c['politicas'] for i in range(len(images))] * int(c['repeticoes'])
        rng.shuffle(jobs)
        times = {p: [] for p in c['politicas']}
        for policy, i in jobs:
            t = perf_counter()
            evaluate_policy(images[i], arch, policy)
            times[policy].append((perf_counter() - t) * 1000)
        rows += [dict(base=base, politica=p, ms_mediana=float(np.median(v)), ms_p90=float(np.quantile(v, .9)),
                      medicoes=len(v)) for p, v in times.items()]
    return pd.DataFrame(rows)


# ---------- tabelas ----------
def seeds_table(preds_a, preds_b, target) -> pd.DataFrame:
    """Uma linha por doenca, base, condicao, braco e semente. Limiar SO da validacao com foto original."""
    original = ef.per_seed(preds_a, target).assign(condicao=ORIGINAL)
    if preds_b is None or not len(preds_b):
        return original
    val = {k: g for k, g in preds_a[preds_a.split == 'validation'].groupby(['tarefa', 'fold', 'braco', 'seed'])}
    rows = []
    for (task, fold, cond, arm, seed), g in preds_b.groupby(['tarefa', 'fold', 'condicao', 'braco', 'seed']):
        v = val[(task, fold, arm, seed)]
        limit = choose_threshold_for_sensitivity(v.truth, v.score, target)['threshold']
        pred, y = g.score.to_numpy() >= limit, g.truth.to_numpy(int)
        rows.append(dict(tarefa=task, base=fold, condicao=cond, braco=arm, seed=int(seed), auc=auc(y, g.score),
                         sensibilidade=float(pred[y == 1].mean()), especificidade=float((~pred[y == 0]).mean()),
                         fn=int(((y == 1) & ~pred).sum()), n_pos=int((y == 1).sum()), n_neg=int((y == 0).sum())))
    return pd.concat([original, pd.DataFrame(rows)], ignore_index=True)


def degraded_table(seeds) -> pd.DataFrame:
    part = seeds[seeds.condicao != ORIGINAL]
    return (part.groupby(['tarefa', 'base', 'condicao', 'braco'])
            .agg(auc=('auc', 'mean'), auc_dp=('auc', 'std'), sensibilidade=('sensibilidade', 'mean'),
                 especificidade=('especificidade', 'mean'), fn=('fn', 'mean'), n_pos=('n_pos', 'first'),
                 n_neg=('n_neg', 'first'), sementes=('seed', 'nunique')).reset_index())


def comparison_name(arm, cond) -> str:
    if cond == ORIGINAL:
        return {'HYBRID': 'F1', 'ALWAYS3': 'F2'}.get(arm, arm)
    return 'ref' if cond == REFERENCIA_REDUZIDA else 'F3'


def compare(seeds, preds, groups, cfg) -> pd.DataFrame:
    """Cada braco contra a referencia, por base e condicao, na AUC, com IC95% por reamostragem de grupos."""
    reference = cfg['referencia']
    test = preds[preds.split == 'test']
    scores = {k: g.pivot(index='image_id', columns='seed', values='score')
              for k, g in test.groupby(['fold', 'condicao', 'braco'])}
    truth = test.drop_duplicates('image_id').set_index('image_id').truth
    rows = []
    for (task, base, cond), t in seeds.groupby(['tarefa', 'base', 'condicao']):
        for arm in cfg['bracos']:
            if arm == reference or (base, cond, arm) not in scores or (base, cond, reference) not in scores:
                continue
            sa = scores[(base, cond, arm)]
            sb = scores[(base, cond, reference)].loc[sa.index]
            common = sorted(set(sa.columns) & set(sb.columns))
            v = {m: t[t.braco.isin([arm, reference])].pivot(index='seed', columns='braco', values=m).loc[common]
                 for m in ('auc', 'especificidade', 'fn')}
            y = truth.loc[sa.index].to_numpy(int)
            ma, mb = sa[common].mean(axis=1).to_numpy(), sb[common].mean(axis=1).to_numpy()
            low, high = gg.group_bootstrap(groups.loc[sa.index], y, lambda i: auc(y[i], ma[i]) - auc(y[i], mb[i]),
                                           int(cfg['bootstrap_repeats']), int(cfg['bootstrap_seed']))
            rows.append(dict(comparacao=comparison_name(arm, cond), condicao=cond, braco=arm, tarefa=task, base=base,
                             **gg.effect(v['auc'][arm], v['auc'][reference]), ic95_baixo=low, ic95_alto=high,
                             fn=v['fn'][arm].mean(), fn_ref=v['fn'][reference].mean(),
                             especificidade=v['especificidade'][arm].mean(),
                             especificidade_ref=v['especificidade'][reference].mean(), sementes=len(common)))
    columns = ['comparacao', 'condicao', 'braco', 'tarefa', 'base', 'media_a', 'media_b', 'diferenca', 'maior_desvio',
               'mesmo_sinal', 'veredito', 'ic95_baixo', 'ic95_alto', 'fn', 'fn_ref', 'especificidade',
               'especificidade_ref', 'sementes']
    return pd.DataFrame(rows, columns=columns)


def disease_answer(rows, task, cfg) -> str:
    """'a favor', 'contra', 'nao' ou 'incompleto' para as bases de uma doenca numa comparacao e condicao."""
    if len(rows) < len(cfg['doencas'][task]) or (rows.veredito == 'sementes insuficientes').any():
        return 'incompleto'
    effect = rows.veredito == 'efeito'
    favor, against = effect & (rows.diferenca > 0), effect & (rows.diferenca < 0)
    if task == 'amd':                                   # uma base so: exige tambem o IC95% sem o zero
        favor, against = favor & (rows.ic95_baixo > 0), against & (rows.ic95_alto < 0)
    need = int(cfg['bases_necessarias'][task])
    return 'a favor' if favor.sum() >= need else 'contra' if against.sum() >= need else 'nao'


def read_criteria(comparisons, cfg) -> pd.DataFrame:
    """F1 e F2 (foto original) e F3 (pioras) por doenca."""
    c = comparisons
    rows = []
    for task in cfg['doencas']:
        for arm in cfg['bracos']:
            if arm == cfg['referencia']:
                continue
            part = c[(c.tarefa == task) & (c.braco == arm)]
            name = comparison_name(arm, ORIGINAL)
            rows.append(dict(leitura=name, braco=arm, tarefa=task,
                             resposta=disease_answer(part[part.condicao == ORIGINAL], task, cfg), detalhe=''))
            answers = {k: disease_answer(part[part.condicao == k], task, cfg) for k in cfg['degradacoes']}
            count = Counter(answers.values())
            answer = ('a favor' if count['a favor'] >= 2 else 'incompleto' if count['incompleto']
                      else 'contra' if count['contra'] >= 2 else 'nao')
            rows.append(dict(leitura='F3', braco=arm, tarefa=task, resposta=answer,
                             detalhe='; '.join(f'{k}: {v}' for k, v in answers.items())))
    return pd.DataFrame(rows).sort_values(['leitura', 'tarefa', 'braco'], kind='stable').reset_index(drop=True)


def conclusion(reading) -> str:
    if (reading.resposta == 'incompleto').any():
        return 'Leitura incompleta: faltam bases, sementes, bracos ou a Parte B.'
    favor = reading[reading.resposta == 'a favor']
    if not len(favor):
        return 'F1, F2 e F3 sem nada a favor: propor a GEOMETRY como base (revisar D12).'
    text = {'F1': 'manter a HYBRID', 'F2': 'propor filtro fixo, com o custo ao lado',
            'F3': 'os filtros valem como protecao para camera ruim (planejar a HYBRID v2)'}
    return ' '.join(f'{r.leitura} a favor em {r.tarefa} ({r.braco}): {text[r.leitura]}.' for r in favor.itertuples())


def file_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _weights_path(root, cfg, out, fold, arm, seed) -> Path:
    return gg._path(root, cfg['cache_dir']) / 'pesos' / Path(out).name / f'teste_{fold}' / f'{arm}_seed{seed}.pt'


def write_tables(root, out, cfg, data):
    """Todas as tabelas, a partir de tudo o que ja foi gravado em `out`."""
    root, out = Path(root), Path(out)
    files = sorted(out.glob('teste_*/seed_*/*/predictions.csv'))
    preds_a = pd.concat([pd.read_csv(f, dtype={'image_id': str}) for f in files], ignore_index=True)
    epochs, weights = [], []
    for f in files:
        fold, seed, arm = f.parents[2].name.removeprefix('teste_'), int(f.parents[1].name.removeprefix('seed_')), \
            f.parent.name
        info = json.loads((f.parent / 'epocas.json').read_text(encoding='utf8'))
        epochs.append(dict(base=fold, braco=arm, seed=seed, **info,
                           aviso='perto do limite' if info['melhor_epoca'] >= int(cfg['epochs']) - 1 else ''))
        w = _weights_path(root, cfg, out, fold, arm, seed)
        if w.is_file():
            relative = w.relative_to(root) if w.is_relative_to(root) else Path(w.name)
            weights.append(dict(base=fold, braco=arm, seed=seed, arquivo=relative.as_posix(), sha256=file_sha256(w)))
    epochs = pd.DataFrame(epochs)

    def joined(folder):
        parts = sorted((out / folder).glob('teste_*.csv'))
        return pd.concat([pd.read_csv(f, dtype={'image_id': str}) for f in parts], ignore_index=True) if parts else None

    preds_b, activation = joined('degradacao'), joined('ativacao')
    groups = pd.concat([f.set_index('image_id').group for f in data['frames'].values()])
    seeds = seeds_table(preds_a, preds_b, float(cfg['primary_target']))
    original = seeds[seeds.condicao == ORIGINAL]
    results = ef.results_table(original)
    degraded = degraded_table(seeds)
    everything = preds_a.assign(condicao=ORIGINAL)
    if preds_b is not None:
        everything = pd.concat([everything, preds_b.assign(split='test')], ignore_index=True)
    comparisons = compare(seeds, everything, groups, cfg)
    reading = read_criteria(comparisons, cfg)
    tables = dict(all_predictions=preds_a, epocas=epochs, pesos=pd.DataFrame(weights), por_semente=seeds,
                  resultado=results, degradadas=degraded, comparacoes=comparisons, leitura=reading)
    if activation is not None:
        tables['ativacao'] = activation
    for name, t in tables.items():
        t.to_csv(out / f'{name}.csv', index=False)
    cost = pd.read_csv(out / 'custo.csv') if (out / 'custo.csv').is_file() else None
    _write_report(out, cfg, data, tables, cost)


def _write_report(out, cfg, data, tables, cost):
    fmt = lambda df: '```\n' + (df.to_string(index=False, float_format=lambda v: f'{v:.3f}')
                                if df is not None and len(df) else '(sem dados)') + '\n```'
    epochs, reading, activation = tables['epocas'], tables['leitura'], tables.get('ativacao')
    late = int((epochs.aviso != '').sum())
    little, blind = 'sem medida', 'sem medida'
    if activation is not None:
        a = activation[(activation.braco == 'HYBRID') & (activation.alteradas_pct < 10)]
        little = ', '.join(sorted(a[a.condicao == ORIGINAL].base)) or 'nenhuma'
        pairs = a[a.condicao.isin(cfg['degradacoes'])]
        blind = '; '.join(f'{b}: {", ".join(g.condicao)}' for b, g in pairs.groupby('base')) or 'nenhuma'
    gone = data['descartadas']
    lines = ['# Os filtros ajudam? GEOMETRY x HYBRID x ALWAYS3 (P07)', '',
             'Exploratorio: as seis bases ja foram testadas em estudos anteriores. A piora e artificial e NAO simula a',
             'camera do OIO+: a Parte B indica, nao prova. Limiar SO da validacao com foto original.', '',
             '## Criterio de leitura', '', CRITERIO, '',
             '## Leitura', '', f'**{conclusion(reading)}**', '', fmt(reading), '',
             'Bases em que a HYBRID altera menos de 10% das fotos originais (nelas F1 nao testa o filtro): '
             + little + '.',
             f'Fotos pioradas em que ela altera menos de 10% (nelas F3 nao testa o filtro da HYBRID): {blind}.', '',
             '## Foto original (media das sementes)', '', fmt(tables['resultado']), '',
             '`sensibilidade`, `especificidade` e `fn` usam o limiar da validacao para sensibilidade '
             f'{cfg["primary_target"]}.', '',
             '## Fotos reduzidas e pioradas', '', fmt(tables['degradadas']), '',
             '## Comparacoes com a GEOMETRY (AUC)', '', fmt(tables['comparacoes']), '',
             '## Ativacao dos filtros', '', fmt(activation), '',
             '## Custo do pre-processamento neste computador (ms)', '', fmt(cost), '',
             '## Bases e descarte', '', fmt(data['usadas']), '',
             fmt(gone.groupby(['tarefa', 'base', 'motivo']).size().reset_index(name='fotos')), '',
             '## Pesos e epocas', '',
             f'Pesos fora do Git, listados em `pesos.csv` ({len(tables["pesos"])} arquivos).', '',
             f'{late} de {len(epochs)} treinos tiveram a melhor epoca nas 2 ultimas permitidas ({cfg["epochs"]}).'
             + (' AVISO: o limite de epocas pode ter cortado o treino.' if late else '')]
    (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')


def check_reference(results, reference_csv, cfg) -> pd.DataFrame:
    """P6: a HYBRID deste estudo contra a B0_224 do P04, base a base."""
    c = cfg['conferencia']
    old = pd.read_csv(reference_csv)
    old = old[old.braco == c['braco_p04']].set_index('base').auc
    new = results[results.braco == c['braco']].set_index('base').auc
    t = pd.DataFrame(dict(auc_p04=old.loc[new.index], auc=new))
    t['diferenca'] = t.auc - t.auc_p04
    t['ok'] = t.diferenca.abs() <= float(c['tolerancia'])
    return t.reset_index()


# ---------- estudo ----------
def run_study(root, data_root, cfg, arms=None, seeds=None, folds=None, out=None, degraded=True, cost=True) -> Path:
    """Treina base de teste x braco x semente, avalia a Parte B e escreve as tabelas; reaproveita o que ja existe."""
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), gg._path(root, out or cfg['output_root'])
    arms = list(arms or cfg['bracos'])
    unknown = [a for a in arms if a not in cfg['bracos']]
    if unknown:
        raise ValueError(f'Braco desconhecido: {", ".join(unknown)}. Opcoes: {", ".join(cfg["bracos"])}')
    every = {fold: task for task, bases in cfg['doencas'].items() for fold in bases}
    folds = list(folds or every)
    unknown = [f for f in folds if f not in every]
    if unknown:
        raise ValueError(f'Base desconhecida: {", ".join(unknown)}. Opcoes: {", ".join(every)}')
    seeds = [int(s) for s in (seeds or cfg['seeds'])]
    data = ef.prepare(root, data_root, cfg)
    frames = data['frames']
    gg.check_resume(out, data, cfg)
    out.mkdir(parents=True, exist_ok=True)
    with TrainingEnvironmentLog(out, label='efeito_filtros', seeds=seeds, bracos=arms, testes=folds):
        data['descartadas'].to_csv(out / 'descartadas.csv', index=False)
        data['usadas'].to_csv(out / 'bases_usadas.csv', index=False)
        (out / 'config_usada.json').write_text(json.dumps(gg._resumable_config(cfg), indent=2, ensure_ascii=False),
                                               encoding='utf8')
        splits, counts = {}, []
        for fold, task in every.items():                     # divisoes de todas, mesmo sem treinar
            split = ef.split_fold(frames[task], fold, cfg)
            split[['image_id', 'base', 'group', 'label', 'split']].to_csv(out / f'divisao_{fold}.csv', index=False)
            counts.append(gg.split_counts(split).assign(tarefa=task, teste=fold))
            splits[fold] = split
        pd.concat(counts, ignore_index=True).to_csv(out / 'contagens.csv', index=False)
        arm_cfg = dict(rede=cfg['rede'])
        for task in cfg['doencas']:
            for arm in arms:
                views = None
                for fold in (f for f in folds if every[f] == task):
                    for seed in seeds:
                        f = out / f'teste_{fold}' / f'seed_{seed}' / arm / 'predictions.csv'
                        w = _weights_path(root, cfg, out, fold, arm, seed)
                        if f.is_file() and w.is_file():
                            continue
                        if views is None:
                            print(f'Vistas {arm}: {task}', flush=True)
                            views = load_views(root, frames[task], arm, TASKS[task][1], cfg)
                        for stale in ('degradacao', 'ativacao'):      # modelo novo invalida a Parte B da base
                            (out / stale / f'teste_{fold}.csv').unlink(missing_ok=True)
                        print(f'[{task}] teste={fold} {arm} seed={seed}', flush=True)
                        p, info = ef.train_model(cfg, arm_cfg, views, splits[fold], seed, task, salvar=w)
                        f.parent.mkdir(parents=True, exist_ok=True)
                        (f.parent / 'epocas.json').write_text(json.dumps(info), encoding='utf8')
                        tmp = f.with_suffix('.tmp')                   # so vira predictions.csv se gravou tudo
                        p.assign(tarefa=task, fold=fold, braco=arm).to_csv(tmp, index=False)
                        tmp.replace(f)
        if degraded:
            for fold in folds:
                task = every[fold]
                files = [out / name / f'teste_{fold}.csv' for name in ('degradacao', 'ativacao')]
                if all(f.is_file() for f in files):
                    continue
                print(f'Fotos pioradas: teste={fold}', flush=True)
                split = splits[fold]
                ids = split[split.split == 'test'].image_id
                test = frames[task].set_index('image_id').loc[ids].reset_index()
                weights = {(a, s): _weights_path(root, cfg, out, fold, a, s) for a in arms for s in seeds}
                preds, activation = evaluate_degraded(root, cfg, test, arms, seeds, weights, task)
                tables = (preds.assign(tarefa=task, fold=fold), activation.assign(tarefa=task, base=fold))
                for f, t in zip(files, tables):
                    f.parent.mkdir(exist_ok=True)
                    tmp = f.with_suffix('.tmp')
                    t.to_csv(tmp, index=False)
                    tmp.replace(f)
        if cost and not (out / 'custo.csv').is_file():
            print('Custo do pre-processamento', flush=True)
            bases = [(fold, frames[every[fold]][frames[every[fold]].base == fold]) for fold in folds]
            measure_cost(bases, load_config(root), cfg).to_csv(out / 'custo.csv', index=False)
        write_tables(root, out, cfg, data)
    return out
