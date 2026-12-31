"""Estudo P04: EfficientNet-B0 no lugar da MobileNetV3-Small, nas tres doencas.

Uma escada: cada braco muda uma coisa so (rede, resolucao, fotos das outras doencas, recorte do disco).
Cada base e o teste uma vez (as outras da mesma doenca treinam e validam); a DMRI so tem o ADAM e usa
divisao interna. Limiar e candidato saem SO da validacao. Nenhuma funcao de vista recebe o rotulo.
"""
from __future__ import annotations

import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import glaucoma_generalizacao as gg
from .diagnostic_compare import statistics
from .glaucoma_binary import MEAN, STD, auc, choose_threshold_for_sensitivity, operating_points, render_view
from .multibase import TASKS, read_bases

DOENCAS = list(TASKS)                       # ordem das saidas da rede com fotos das outras doencas
# criterio, braco A, braco B; diferenca = A - B. E5 usa o candidato da doenca.
COMPARACOES = [('E1', 'B0_224', 'MNV3_224'), ('E2', 'B0_384', 'B0_224'),
               ('E3', 'B0_384_OUTRAS', 'B0_384'), ('E4', 'B0_224_DISCO25', 'B0_224')]
CRITERIO = """Efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. A favor na doenca: efeito a favor em >= 2 das 3 bases (glaucoma),
nas 2 bases (retinopatia) ou no teste interno do ADAM (DMRI).

| Leitura | Se... | Entao... |
|---|---|---|
| E1. B0_224 x MNV3_224 | a favor | a rede atual limitava o acerto |
| E2. B0_384 x B0_224 | a favor | usar 384 px nos proximos estudos dessa doenca |
| E3. B0_384_OUTRAS x B0_384 | a favor | faltavam fotos: treinar as doencas juntas e priorizar bases novas |
| E4. B0_224_DISCO25 x B0_224 | a favor | o ganho do recorte tambem aparece na B0 |
| E5. candidato x MNV3_224 | a favor | propor o candidato como rede da doenca e medir no Raspberry Pi |

Candidato: maior AUC media de VALIDACAO; se um braco mais barato ficar a ate um desvio dele, vale o mais barato."""


# ---------- redes ----------
def create_model(name: str, seed: int, pretrained: str, outputs: int = 1):
    import torch
    from torchvision import models
    weights = {'mobilenet_v3_small': models.MobileNet_V3_Small_Weights,
               'efficientnet_b0': models.EfficientNet_B0_Weights}
    if name not in weights:
        raise ValueError(f'Rede desconhecida: {name}')
    torch.manual_seed(int(seed))
    net = getattr(models, name)(weights=weights[name].IMAGENET1K_V1 if pretrained == 'imagenet' else None)
    net.classifier[-1] = torch.nn.Linear(net.classifier[-1].in_features, int(outputs))
    return net


# ---------- dados e divisao ----------
def prepare(root, data_root, cfg) -> dict:
    """Le as tres doencas, descarta (D15 e, no glaucoma, D17) e agrupa. Nao grava nada."""
    root = Path(root)
    dups = pd.read_csv(gg._path(root, cfg['duplicatas']), low_memory=False)
    exact = dups[(dups.exata.astype(str) == 'True') & (dups.base_a == dups.base_b)]
    pairs = pd.read_csv(gg._path(root, cfg['pares']), dtype={'image_id_a': str, 'image_id_b': str})
    links = pd.concat([pairs[['image_id_a', 'image_id_b']], exact[['image_id_a', 'image_id_b']].astype(str)])
    opposite = {i for pair in cfg['pares_opostos'] for i in pair}
    frames, used, gone = {}, [], []
    found = set()
    for task, bases in cfg['doencas'].items():
        raw, report = read_bases(data_root, task, bases, cfg.get('exclude_splits'))
        missing = report[report.usadas == 0].base.tolist()
        if missing:
            raise FileNotFoundError(f'Bases sem imagens em {data_root}: {", ".join(missing)}')
        used.append(report.assign(tarefa=task))
        out = raw[raw.image_id.isin(opposite)][['base', 'image_id']].assign(motivo='par_oposto')
        found |= set(out.image_id)
        frame = raw[~raw.image_id.isin(opposite)].reset_index(drop=True)
        if task == 'glaucoma':
            d = cfg['descarte']
            lista = gg.descartadas(gg._path(root, d['imagens']), gg._path(root, d['revisao']), bases,
                                   float(d['limite_p50']))
            frame, dark = gg.split_discard(frame, lista)
            out = pd.concat([out, dark])
        gone.append(out.assign(tarefa=task))
        frames[task] = gg.add_groups(frame, links, gg.read_patient_ids(data_root, bases))
    wanted = {i for pair in cfg['pares_opostos'] for i in pair if i.split('_')[0] in {
        b for bases in cfg['doencas'].values() for b in bases}}
    if wanted - found:
        raise ValueError('Pares opostos (D15) nao encontrados nas bases: ' + ', '.join(sorted(wanted - found)))
    ids = pd.concat([f.image_id for f in frames.values()])
    if ids.duplicated().any():
        raise ValueError('image_id repetido entre bases')
    twins = dups[dups.base_a.isin(['ADAM', 'REFUGE']) & dups.base_b.isin(['ADAM', 'REFUGE'])
                 & (dups.base_a != dups.base_b)]
    twins = set(twins.image_id_a.astype(str)) | set(twins.image_id_b.astype(str))
    gone = pd.concat(gone, ignore_index=True).sort_values(['tarefa', 'base', 'image_id']).reset_index(drop=True)
    return dict(frames=frames, usadas=pd.concat(used, ignore_index=True), descartadas=gone, gemeas=twins)


def split_fold(frame, fold, cfg):
    """Base de teste inteira fora e o resto 80/20 por grupo; com uma base so, 60/20/20."""
    if frame.base.nunique() > 1:
        return gg.grouped_split(frame, fold, int(cfg['split_seed']), (*cfg['fracoes'], 0.0))
    return gg.grouped_split(frame, None, int(cfg['split_seed']), tuple(cfg['fracoes_interna']))


def aux_pool(frames, task, fold, twins) -> pd.DataFrame:
    """Fotos das outras doencas. Quando o alvo e REFUGE ou ADAM, saem as que tem copia na outra."""
    parts = [f.assign(tarefa=t) for t, f in frames.items() if t != task]
    pool = pd.concat(parts, ignore_index=True)
    if fold in ('REFUGE', 'ADAM'):
        pool = pool[~pool.image_id.isin(twins)]
    return pool.reset_index(drop=True)


# ---------- vistas ----------
def load_views(root, frame, vista, size, profile, cfg) -> dict:
    """image_id -> vista RGB uint8, gerada em paralelo e guardada em PNG."""
    from .data import load_config, read_rgb
    if vista == 'DISCO_25':
        return gg.load_views(root, frame, vista, dict(cfg, input_size=size))
    arch = load_config(root)
    name = vista if profile == 'glaucoma' else f'{vista}_{profile}'
    cache = gg._path(root, cfg['cache_dir']) / name / str(size)

    def one(item):
        image_id, path = item
        f = cache / f'{image_id}.png'
        if f.is_file():
            return image_id, read_rgb(f)
        view = render_view(read_rgb(path), arch, vista, size, profile=profile)
        gg.write_rgb(f, view)
        return image_id, view

    with ThreadPoolExecutor(6) as ex:
        return dict(ex.map(one, zip(frame.image_id, frame.path)))


# ---------- treino ----------
def task_loss(logits, y, head, pos_weight):
    """Cada foto so conta na saida da propria doenca (`head`)."""
    import torch.nn.functional as F
    own = logits.gather(1, head.view(-1, 1)).view(-1)
    weight = 1 + (pos_weight[head] - 1) * y
    return (F.binary_cross_entropy_with_logits(own, y, reduction='none') * weight).mean()


def _stack(views, ids):
    import torch
    return torch.from_numpy(np.stack([views[i] for i in ids]).transpose(0, 3, 1, 2).copy())


def train_model(cfg, arm, views, split, seed, task='glaucoma', aux=None, salvar=None):
    """Devolve (previsoes de validacao e teste da doenca-alvo, epocas). `aux` = fotos das outras doencas
    (colunas image_id, label, tarefa); elas so entram no treino. `salvar` = arquivo para os pesos da melhor
    epoca (state_dict); sem ele, nenhum arquivo e criado."""
    import torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    amp = device.type == 'cuda'
    batch = int(cfg['batch_size'])
    mean = torch.tensor(MEAN, device=device).view(1, 3, 1, 1)
    std = torch.tensor(STD, device=device).view(1, 3, 1, 1)
    norm = lambda x: (x.to(device).float() / 255 - mean) / std
    heads = DOENCAS if aux is not None else [task]
    target = heads.index(task)

    parts = {s: split[split.split == s].reset_index(drop=True) for s in ('train', 'validation', 'test')}
    loaders = {}
    for name, p in parts.items():
        data = torch.utils.data.TensorDataset(_stack(views, p.image_id),
                                              torch.tensor(p.label.to_numpy(np.float32)))
        loaders[name] = torch.utils.data.DataLoader(data, batch_size=batch, shuffle=name == 'train',
                                                    generator=torch.Generator().manual_seed(seed))

    def weight_of(labels):
        labels = np.asarray(labels)
        return float((labels == 0).sum() / max(1, (labels == 1).sum()))

    weights = [weight_of(parts['train'].label) if h == task else
               weight_of(aux[aux.tarefa == h].label) if (aux.tarefa == h).any() else 1.0 for h in heads]
    pos_weight = torch.tensor(weights, dtype=torch.float32, device=device)
    if aux is not None:
        aux_x = _stack(views, aux.image_id)
        aux_y = torch.tensor(aux.label.to_numpy(np.float32))
        aux_head = torch.tensor([heads.index(t) for t in aux.tarefa], dtype=torch.long)
        rng = np.random.default_rng(int(seed))
    model = create_model(arm['rede'], seed, cfg['pretrained'], len(heads)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg['learning_rate']),
                            weight_decay=float(cfg['weight_decay']))
    scaler = torch.amp.GradScaler('cuda', enabled=amp)
    gen = torch.Generator(device=device).manual_seed(int(seed))

    def backward(x, y, head, factor):
        x = gg.augment_batch(norm(x), gen, cfg['aumento'])
        with torch.autocast(device.type, enabled=amp):
            loss = task_loss(model(x), y.to(device), head.to(device), pos_weight) * factor
        scaler.scale(loss).backward()

    def infer(dl):
        model.eval()
        scores, total = [], 0.0
        with torch.no_grad():
            for x, y in dl:
                head = torch.full((len(y),), target, dtype=torch.long, device=device)
                with torch.autocast(device.type, enabled=amp):
                    logits = model(norm(x))
                    total += float(task_loss(logits, y.to(device), head, pos_weight).item()) * len(y)
                scores.append(torch.sigmoid(logits[:, target].float()).cpu().numpy())
        return np.concatenate(scores) if scores else np.array([]), total / max(1, len(dl.dataset))

    best, best_state, bad, best_epoch, epoch = float('inf'), None, 0, 0, 0
    for epoch in range(1, int(cfg['epochs']) + 1):
        model.train()
        for x, y in loaders['train']:
            opt.zero_grad(set_to_none=True)
            head = torch.full((len(y),), target, dtype=torch.long)
            backward(x, y, head, 1.0 if aux is None else .5)
            if aux is not None:                              # segunda passagem: nao aumenta a memoria
                pick = torch.from_numpy(rng.choice(len(aux_y), size=min(batch, len(aux_y)), replace=False))
                backward(aux_x[pick], aux_y[pick], aux_head[pick], .5)
            scaler.step(opt)
            scaler.update()
        _, val_loss = infer(loaders['validation'])
        if val_loss < best - 1e-6:
            best, bad, best_epoch = val_loss, 0, epoch
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= int(cfg['patience']):
                break
    model.load_state_dict(best_state)
    if salvar is not None:
        salvar = Path(salvar)
        salvar.parent.mkdir(parents=True, exist_ok=True)
        tmp = salvar.with_suffix('.tmp')
        torch.save(best_state, tmp)
        tmp.replace(salvar)
    rows = []
    for name in ('validation', 'test'):
        scores, _ = infer(loaders[name])
        p = parts[name]
        rows.append(pd.DataFrame(dict(image_id=p.image_id, split=name, truth=p.label.astype(int),
                                      score=scores, seed=seed, base=p.base)))
    return pd.concat(rows, ignore_index=True), dict(epocas_rodadas=epoch, melhor_epoca=best_epoch)


# ---------- tabelas ----------
def f1_of(truth, pred) -> float:
    truth, pred = np.asarray(truth) == 1, np.asarray(pred, bool)
    total = truth.sum() + pred.sum()
    return float(2 * (truth & pred).sum() / total) if total else 0.0


def f1_threshold(truth, score) -> float:
    """Limiar de maior F1 (positivo se score >= limiar); no empate, o maior limiar. So na validacao."""
    values = np.unique(np.asarray(score, float))[::-1]
    return float(max(values, key=lambda t: f1_of(truth, np.asarray(score) >= t)))


def per_seed(preds, target) -> pd.DataFrame:
    """Uma linha por doenca, base de teste, braco e semente."""
    rows = []
    for (task, fold, arm, seed), g in preds.groupby(['tarefa', 'fold', 'braco', 'seed']):
        val, test = g[g.split == 'validation'], g[g.split == 'test']
        t = f1_threshold(val.truth, val.score)
        m = statistics(test.truth, test.score, t)
        op = operating_points(val, test, [target], 1, int(seed)).iloc[0]
        rows.append(dict(tarefa=task, base=fold, braco=arm, seed=int(seed), auc_val=auc(val.truth, val.score),
                         auc=m['roc_auc'], auprc=m['pr_auc'], f1=m['f1'], limiar_f1=t,
                         sensibilidade=op.test_sens, especificidade=op.test_spec, fn=int(op.fn),
                         n_pos=int(op.n_pos), n_neg=int(op.n_neg)))
    return pd.DataFrame(rows)


def results_table(seeds_table) -> pd.DataFrame:
    g = seeds_table.groupby(['tarefa', 'base', 'braco'])
    out = g.agg(auc=('auc', 'mean'), auc_dp=('auc', 'std'), auprc=('auprc', 'mean'), f1=('f1', 'mean'),
                f1_dp=('f1', 'std'), sensibilidade=('sensibilidade', 'mean'),
                especificidade=('especificidade', 'mean'), fn=('fn', 'mean'), n_pos=('n_pos', 'first'),
                n_neg=('n_neg', 'first'), sementes=('seed', 'nunique'))
    return out.reset_index()


def candidates(preds, arms) -> pd.DataFrame:
    """AUC de validacao por doenca e braco e o candidato. Nao le o teste. `arms` em ordem de custo."""
    val = preds[preds.split == 'validation']
    rows = [dict(tarefa=t, base=f, braco=a, seed=s, auc=auc(g.truth, g.score))
            for (t, f, a, s), g in val.groupby(['tarefa', 'fold', 'braco', 'seed'])]
    by_seed = pd.DataFrame(rows).groupby(['tarefa', 'braco', 'seed']).auc.mean()
    out = []
    for task, t in by_seed.groupby(level='tarefa'):
        stats = t.groupby(level='braco').agg(['mean', 'std'])
        stats = stats.reindex([a for a in arms if a in stats.index]).fillna(0)
        best = stats['mean'].idxmax()
        near = [a for a, r in stats.iterrows()
                if stats.loc[best, 'mean'] - r['mean'] <= max(stats.loc[best, 'std'], r['std'])]
        for a, r in stats.iterrows():
            out.append(dict(tarefa=task, braco=a, auc_val=r['mean'], auc_val_dp=r['std'],
                            candidato='sim' if a == near[0] else ''))
    return pd.DataFrame(out)


def compare_arms(seeds_table, preds, groups, chosen, repeats, seed) -> pd.DataFrame:
    """E1 a E5 em AUC e F1, por base, com IC95% por reamostragem de grupos."""
    test = preds[preds.split == 'test']
    scores = {k: g.pivot(index='image_id', columns='seed', values='score')
              for k, g in test.groupby(['fold', 'braco'])}
    truth = test.drop_duplicates('image_id').set_index('image_id').truth
    limits = seeds_table.set_index(['base', 'braco', 'seed']).limiar_f1
    best = chosen[chosen.candidato == 'sim'].set_index('tarefa').braco.to_dict()
    rows = []
    for (task, base), t in seeds_table.groupby(['tarefa', 'base']):
        extra = [('E5', best[task], 'MNV3_224')] if best.get(task, 'MNV3_224') != 'MNV3_224' else []
        for name, a, b in COMPARACOES + extra:
            if (base, a) not in scores or (base, b) not in scores:
                continue
            sa, sb = scores[(base, a)], scores[(base, b)].loc[scores[(base, a)].index]
            seeds = sorted(set(sa.columns) & set(sb.columns))
            ids = sa.index
            y = truth.loc[ids].to_numpy(int)
            ma, mb = sa[seeds].mean(axis=1).to_numpy(), sb[seeds].mean(axis=1).to_numpy()
            pa = [sa[s].to_numpy() >= limits[(base, a, s)] for s in seeds]
            pb = [sb[s].to_numpy() >= limits[(base, b, s)] for s in seeds]
            stats = {'auc': lambda i: auc(y[i], ma[i]) - auc(y[i], mb[i]),
                     'f1': lambda i: (np.mean([f1_of(y[i], p[i]) for p in pa])
                                      - np.mean([f1_of(y[i], p[i]) for p in pb]))}
            for metric, stat in stats.items():
                v = t[t.braco.isin([a, b])].pivot(index='seed', columns='braco', values=metric).loc[seeds]
                low, high = gg.group_bootstrap(groups.loc[ids], y, stat, repeats, seed)
                rows.append(dict(comparacao=name, metrica=metric, tarefa=task, base=base, braco_a=a, braco_b=b,
                                 **gg.effect(v[a], v[b]), ic95_baixo=low, ic95_alto=high, sementes=len(seeds)))
    return pd.DataFrame(rows, columns=['comparacao', 'metrica', 'tarefa', 'base', 'braco_a', 'braco_b', 'media_a',
                                       'media_b', 'diferenca', 'maior_desvio', 'mesmo_sinal', 'veredito',
                                       'ic95_baixo', 'ic95_alto', 'sementes'])


def read_criteria(comparisons, chosen, cfg) -> pd.DataFrame:
    """Resposta de E1 a E5 por doenca, so pela AUC."""
    best = chosen[chosen.candidato == 'sim'].set_index('tarefa').braco.to_dict()
    arms = {b['nome']: b.get('doencas', list(cfg['doencas'])) for b in cfg['bracos']}
    rows = []
    for task, bases in cfg['doencas'].items():
        if task not in best:
            continue
        for name, a, b in COMPARACOES + [('E5', best[task], 'MNV3_224')]:
            if task not in arms.get(a, []):
                continue
            c = comparisons[(comparisons.comparacao == name) & (comparisons.tarefa == task)
                            & (comparisons.metrica == 'auc')]
            favor = int(((c.veredito == 'efeito') & (c.diferenca > 0)).sum())
            need = int(cfg['bases_necessarias'][task])
            if a == b:
                answer = 'nao (o candidato e a propria referencia)'
            elif len(c) < len(bases) or (c.veredito == 'sementes insuficientes').any():
                answer = 'incompleto'
            else:
                answer = 'a favor' if favor >= need else 'nao'
            rows.append(dict(tarefa=task, comparacao=name, braco_a=a, braco_b=b, bases_a_favor=favor,
                             bases_avaliadas=len(c), necessarias=need, resposta=answer))
    return pd.DataFrame(rows)


def adam_by_resolution(preds, images_csv, size) -> pd.DataFrame:
    """AUC no teste do ADAM so com as fotos de uma resolucao (relatorio 20)."""
    q = pd.read_csv(images_csv, usecols=['image_id', 'largura', 'altura'], dtype={'image_id': str})
    keep = set(q[(q.largura == size[0]) & (q.altura == size[1])].image_id)
    part = preds[(preds.split == 'test') & (preds.fold == 'ADAM') & preds.image_id.isin(keep)]
    rows = [dict(braco=a, seed=s, auc=auc(g.truth, g.score), imagens=len(g), doentes=int(g.truth.sum()))
            for (a, s), g in part.groupby(['braco', 'seed'])]
    if not rows:
        return pd.DataFrame(columns=['braco', 'auc', 'imagens', 'doentes'])
    return (pd.DataFrame(rows).groupby('braco')
            .agg(auc=('auc', 'mean'), imagens=('imagens', 'first'), doentes=('doentes', 'first')).reset_index())


def write_tables(root, out, cfg, data):
    """Todas as tabelas, a partir de todas as previsoes ja gravadas em `out`."""
    out = Path(out)
    files = sorted(out.glob('teste_*/seed_*/*/predictions.csv'))
    preds = pd.concat([pd.read_csv(f, dtype={'image_id': str}) for f in files], ignore_index=True)
    epochs = []
    for f in files:
        info = json.loads((f.parent / 'epocas.json').read_text(encoding='utf8'))
        epochs.append(dict(base=f.parents[2].name.removeprefix('teste_'), braco=f.parent.name,
                           seed=int(f.parents[1].name.removeprefix('seed_')), **info,
                           aviso='perto do limite' if info['melhor_epoca'] >= int(cfg['epochs']) - 1 else ''))
    epochs = pd.DataFrame(epochs)
    groups = pd.concat([f.set_index('image_id').group for f in data['frames'].values()])
    seeds_table = per_seed(preds, float(cfg['primary_target']))
    results = results_table(seeds_table)
    chosen = candidates(preds, [b['nome'] for b in cfg['bracos']])
    comparisons = compare_arms(seeds_table, preds, groups, chosen, int(cfg['bootstrap_repeats']),
                               int(cfg['bootstrap_seed']))
    reading = read_criteria(comparisons, chosen, cfg)
    adam = adam_by_resolution(preds, gg._path(root, cfg['descarte']['imagens']), cfg['resolucao_adam'])
    for name, t in dict(all_predictions=preds, epocas=epochs, por_semente=seeds_table, resultado=results,
                        candidato=chosen, comparacoes=comparisons, leitura=reading,
                        adam_por_resolucao=adam).items():
        t.to_csv(out / f'{name}.csv', index=False)
    _write_report(out, cfg, data, epochs, results, chosen, comparisons, reading, adam)


def _write_report(out, cfg, data, epochs, results, chosen, comparisons, reading, adam):
    fmt = lambda df: '```\n' + (df.to_string(index=False, float_format=lambda v: f'{v:.3f}') if len(df)
                                else '(sem dados)') + '\n```'
    late = int((epochs.aviso != '').sum())
    gone = data['descartadas']
    lines = ['# EfficientNet-B0 x MobileNetV3-Small nas tres doencas (P04)', '',
             'Exploratorio: as seis bases ja foram testadas em estudos anteriores. Cada base e o teste uma vez;',
             'na DMRI (so ADAM) o teste e interno. Limiar e candidato saem SO da validacao.', '',
             '## Criterio de leitura', '', CRITERIO, '',
             '## Leitura por doenca (AUC)', '', fmt(reading), '',
             '## Resultado no teste (media das sementes)', '', fmt(results), '',
             '`f1` usa o limiar de maior F1 na validacao. `sensibilidade`, `especificidade` e `fn` usam o limiar',
             f'da validacao para sensibilidade {cfg["primary_target"]}. O F1 depende da proporcao de doentes:',
             'compare entre bracos na mesma base, nunca entre bases.', '',
             '## Candidato (AUC de validacao)', '', fmt(chosen), '',
             '## Comparacoes em AUC e F1', '', fmt(comparisons), '',
             '## ADAM so nas fotos de maior resolucao', '', fmt(adam), '',
             '## Bases e descarte', '', fmt(data['usadas']), '',
             fmt(gone.groupby(['tarefa', 'base', 'motivo']).size().reset_index(name='fotos')), '',
             '## Epocas', '',
             f'{late} de {len(epochs)} treinos tiveram a melhor epoca nas 2 ultimas permitidas ({cfg["epochs"]}).'
             + (' AVISO: o limite de epocas pode ter cortado o treino.' if late else '')]
    (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')


# ---------- estudo ----------
def arms_for(cfg, task, names):
    known = {b['nome']: b for b in cfg['bracos']}
    unknown = [a for a in names if a not in known]
    if unknown:
        raise ValueError(f'Braco desconhecido: {", ".join(unknown)}. Opcoes: {", ".join(known)}')
    return [known[a] for a in names if task in known[a].get('doencas', [task])]


def run_study(root, data_root, cfg, arms=None, seeds=None, tasks=None, folds=None, out=None) -> Path:
    """Treina doenca x base de teste x braco x semente, reaproveitando o que ja existe, e escreve as tabelas."""
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), gg._path(root, out or cfg['output_root'])
    arms = list(arms or [b['nome'] for b in cfg['bracos']])
    tasks = list(tasks or cfg['doencas'])
    unknown = [t for t in tasks if t not in cfg['doencas']]
    if unknown:
        raise ValueError(f'Doenca desconhecida: {", ".join(unknown)}. Opcoes: {", ".join(cfg["doencas"])}')
    seeds = [int(s) for s in (seeds or cfg['seeds'])]
    data = prepare(root, data_root, cfg)
    frames = data['frames']
    gg.check_resume(out, data, cfg)
    out.mkdir(parents=True, exist_ok=True)
    with TrainingEnvironmentLog(out, label='efficientnet', seeds=seeds, bracos=arms, doencas=tasks):
        data['descartadas'].to_csv(out / 'descartadas.csv', index=False)
        data['usadas'].to_csv(out / 'bases_usadas.csv', index=False)
        (out / 'config_usada.json').write_text(json.dumps(gg._resumable_config(cfg), indent=2, ensure_ascii=False),
                                               encoding='utf8')
        jobs, counts = [], []
        for task, frame in frames.items():                    # divisoes de todas, mesmo sem treinar
            for fold in cfg['doencas'][task]:
                split = split_fold(frame, fold, cfg)
                split[['image_id', 'base', 'group', 'label', 'split']].to_csv(out / f'divisao_{fold}.csv',
                                                                              index=False)
                counts.append(gg.split_counts(split).assign(tarefa=task, teste=fold))
                if task in tasks and fold in (folds or cfg['doencas'][task]):
                    jobs.append((task, fold, split))
        pd.concat(counts, ignore_index=True).to_csv(out / 'contagens.csv', index=False)
        cache = {}                                            # um tamanho por vez na memoria

        def views_for(arm, task):
            key = (arm['vista'], arm['tamanho'])
            stored = cache.get(key, {})
            cache.clear()
            cache[key] = stored
            needed = list(frames) if arm['outras'] else [task]
            for t in needed:
                if not frames[t].image_id.iloc[0] in stored:
                    print(f'Vistas {arm["vista"]} {arm["tamanho"]} px: {t}', flush=True)
                    stored.update(load_views(root, frames[t], arm['vista'], arm['tamanho'], TASKS[t][1], cfg))
            return stored

        order = sorted({(a['vista'], a['tamanho']) for a in cfg['bracos']}, key=lambda k: (k[1], k[0] != 'HYBRID'))
        for key in order:
            for task, fold, split in jobs:
                for arm in arms_for(cfg, task, arms):
                    if (arm['vista'], arm['tamanho']) != key:
                        continue
                    for seed in seeds:
                        f = out / f'teste_{fold}' / f'seed_{seed}' / arm['nome'] / 'predictions.csv'
                        if f.is_file():
                            continue
                        views = views_for(arm, task)
                        aux = aux_pool(frames, task, fold, data['gemeas']) if arm['outras'] else None
                        print(f'[{task}] teste={fold} {arm["nome"]} seed={seed}', flush=True)
                        p, info = train_model(cfg, arm, views, split, seed, task, aux)
                        f.parent.mkdir(parents=True, exist_ok=True)
                        (f.parent / 'epocas.json').write_text(json.dumps(info), encoding='utf8')
                        tmp = f.with_suffix('.tmp')             # so vira predictions.csv se terminou de gravar
                        p.assign(tarefa=task, fold=fold, braco=arm['nome']).to_csv(tmp, index=False)
                        tmp.replace(f)
        write_tables(root, out, cfg, data)
    return out
