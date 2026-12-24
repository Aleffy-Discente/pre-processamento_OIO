"""Estudo P06: retinopatia com o APTOS. O que recupera os doentes de grau 2: mais fotos, treinar com os
graus ou mais resolucao?

Cada base e o teste uma vez; as outras treinam e validam. O grau e so alvo do treino: nenhuma funcao de
vista o recebe. Limiar SO da validacao. No APTOS o tamanho da foto quase entrega o rotulo, entao a AUC
principal usa so os dois tamanhos em que ha proporcao parecida de doentes e saudaveis.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

from . import efficientnet as ef
from . import glaucoma_generalizacao as gg
from .auditoria_rotulos import base_audit, read_base
from .disco_teto import roc_specificity
from .glaucoma_binary import MEAN, STD, auc, choose_threshold_for_sensitivity
from .leakage_audit import clusters
from .levantamento_bases import duplicates, measure_base
from .multibase import TASKS, read_bases

SAIDAS_GRAU = (1, 2, 3, 4)                  # "grau >= 1" ... "grau >= 4"
SAIDA_DOENTE = SAIDAS_GRAU.index(2)         # retinopatia referivel


# ---------- auditoria do APTOS ----------
def copy_groups(images) -> pd.DataFrame:
    """Fotos com copia exata (SHA-256). Colunas: image_id, grupo, tipo (oposta, grau_diverge, igual)."""
    f = images[images.sha256.fillna('') != '']
    rows = []
    for _, g in f.groupby('sha256'):
        if len(g) < 2:
            continue
        kind = 'oposta' if g.rotulo.nunique() > 1 else 'grau_diverge' if g.grau.nunique() > 1 else 'igual'
        rows += [dict(grupo=min(g.image_id), image_id=i, grau=d, tipo=kind) for i, d in zip(g.image_id, g.grau)]
    out = pd.DataFrame(rows, columns=['grupo', 'image_id', 'grau', 'tipo'])
    return out.sort_values(['grupo', 'image_id']).reset_index(drop=True)


def by_size(images) -> pd.DataFrame:
    """Fotos e doentes por tamanho (largura x altura)."""
    t = (images.groupby(['largura', 'altura']).agg(fotos=('rotulo', 'size'), doentes=('rotulo', 'sum'))
         .reset_index())
    t['fracao_doentes'] = t.doentes / t.fotos
    return t.sort_values('fotos', ascending=False).reset_index(drop=True)


def run_audit(root, data_root, cfg, out=None) -> pd.DataFrame:
    """Copias, pares do mesmo olho e doentes por tamanho. Grava CSVs e RELATORIO.md; devolve a concordancia."""
    from .data import load_config
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), gg._path(root, out or cfg['auditoria_root'])
    if (out / 'RELATORIO.md').is_file():
        raise FileExistsError(f'{out} ja tem uma auditoria completa. Use outra pasta (_vN).')
    a, base = cfg['auditoria'], cfg['aptos']
    with TrainingEnvironmentLog(out, label='auditoria_aptos'):
        images = measure_base(data_root, base, load_config(root), gg._path(root, cfg['cache_novas']))
        labels = pd.read_csv(Path(data_root) / base['pasta'] / 'labels.csv', low_memory=False)
        images['grau'] = images.image_id.map(labels.set_index(labels.image_id.astype(str)).dr_grade)
        print(f'APTOS medido: {len(images)} fotos', flush=True)
        old = pd.read_csv(gg._path(root, cfg['imagens']), low_memory=False,
                          dtype={'image_id': str, 'phash': str, 'dhash': str, 'sha256': str})
        old = old[old.base.isin(cfg['bases_antigas'])]
        both = pd.concat([images, old], ignore_index=True)
        dups = duplicates(both, a['hash_p'], a['hash_d'])
        dups = dups[(dups.base_a == base['nome']) | (dups.base_b == base['nome'])]
        copies = copy_groups(images)
        pairs, summary = base_audit(read_base(data_root, base), base, a['cortes'], a['corte_veredito'],
                                    a['min_pares'])
        sizes = by_size(images)
        out.mkdir(parents=True, exist_ok=True)
        for name, t in dict(imagens=images.drop(columns=['arquivo']), copias_exatas=copies, duplicatas=dups,
                            pares_mesmo_olho=pairs, concordancia=summary, doentes_por_tamanho=sizes).items():
            t.to_csv(out / f'{name}.csv', index=False)
        kinds = copies.drop_duplicates('grupo').tipo.value_counts()
        cross = dups[dups.base_a != dups.base_b]
        bad = images[~images.legivel.astype(bool)]
        fmt = lambda t: '```\n' + t.to_string(index=False, float_format=lambda v: f'{v:.3f}') + '\n```'
        lines = ['# Auditoria do APTOS (P06)', '', 'Gerado por `src/retinopatia_aptos.py`.', '',
                 f'- Fotos: {len(images)}; com problema de leitura: {len(bad)}.',
                 f'- Copias exatas: {copies.grupo.nunique()} grupos, {len(copies)} fotos. Rotulo de doenca oposto: '
                 f'{kinds.get("oposta", 0)} grupos; so o grau diverge: {kinds.get("grau_diverge", 0)}.',
                 f'- Pares quase identicos (hash visual) dentro do APTOS: {int((~dups.exata.astype(bool)).sum()) - int((~cross.exata.astype(bool)).sum())}.',
                 f'- Entre o APTOS e {" ou ".join(cfg["bases_antigas"])}: {int(cross.exata.astype(bool).sum())} copias exatas e '
                 f'{int((~cross.exata.astype(bool)).sum())} pares quase identicos.',
                 f'- AUC do tamanho da foto (largura x altura) para separar os doentes: '
                 f'{auc(images.rotulo, images.largura * images.altura):.3f}.', '',
                 '## Pares do mesmo olho com rotulos opostos', '', fmt(summary), '',
                 f'Veredito no corte de {a["corte_veredito"]} pontos. Inclui as copias exatas. Nao achar contradicao',
                 'NAO prova que o rotulo esta certo.', '',
                 '## Doentes por tamanho de foto', '', fmt(sizes)]
        (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')
    return summary


# ---------- dados e divisao ----------
def prepare(root, data_root, cfg) -> dict:
    """IDRiD e Messidor2 exatamente como no P04, mais o APTOS sem as copias de rotulo oposto.
    Precisa da auditoria (`--auditar`). Nao grava nada."""
    root, task, name = Path(root), cfg['tarefa'], cfg['aptos']['nome']
    audit = gg._path(root, cfg['auditoria_root'])
    if not (audit / 'RELATORIO.md').is_file():
        raise FileNotFoundError(f'Auditoria do APTOS nao encontrada em {audit}. Rode com --auditar.')
    text = dict(image_id=str, image_id_a=str, image_id_b=str)
    copies = pd.read_csv(audit / 'copias_exatas.csv', dtype=text)
    pairs = pd.read_csv(audit / 'pares_mesmo_olho.csv', dtype=text)
    dups = pd.read_csv(audit / 'duplicatas.csv', dtype=text, low_memory=False)
    sizes = pd.read_csv(audit / 'imagens.csv', usecols=['image_id', 'largura', 'altura'], dtype=text)

    old = ef.prepare(root, data_root, dict(cfg, doencas={task: cfg['bases_antigas']}))
    folder = Path(data_root) / cfg['aptos']['pasta']
    aptos, used = read_bases(folder.parent, task, [folder.name])
    if not len(aptos):
        raise FileNotFoundError(f'APTOS sem imagens em {folder}')
    aptos['base'] = used['base'] = name
    opposite = set(copies[copies.tipo == 'oposta'].image_id)
    gone = aptos[aptos.image_id.isin(opposite)][['base', 'image_id']].assign(motivo='copia_oposta', tarefa=task)
    aptos = aptos[~aptos.image_id.isin(opposite)].reset_index(drop=True)
    exact = copies[copies.grupo != copies.image_id].rename(columns=dict(grupo='image_id_a', image_id='image_id_b'))
    near = dups[dups.base_a == dups.base_b]
    columns = ['image_id_a', 'image_id_b']
    aptos = gg.add_groups(aptos, pd.concat([exact[columns], near[columns], pairs[columns]]), {})
    frame = pd.concat([old['frames'][task], aptos], ignore_index=True)
    if frame.image_id.duplicated().any():
        raise ValueError('image_id repetido entre bases')

    grades = {}
    for path in [gg._find_base_dir(Path(data_root), b) for b in cfg['bases_antigas']] + [folder]:
        L = pd.read_csv(path / 'labels.csv', low_memory=False)
        grades.update(zip(L.image_id.astype(str), pd.to_numeric(L.dr_grade, errors='coerce')))
    frame['grau'] = frame.image_id.map(grades)
    known = frame[frame.grau.notna()]
    if ((known.grau >= 2).astype(int) != known.label).any():
        raise ValueError('grau e rotulo de doenca se contradizem')
    diverging = set(copies[copies.tipo == 'grau_diverge'].image_id)
    frame['grau_valido'] = frame.grau.notna() & ~frame.image_id.isin(diverging)
    frame = frame.merge(sizes, on='image_id', how='left', validate='one_to_one')
    cross = dups[dups.base_a != dups.base_b][['base_a', 'image_id_a', 'base_b', 'image_id_b']]
    gone = pd.concat([old['descartadas'], gone], ignore_index=True)
    return dict(frame=frame, cruzadas=cross.reset_index(drop=True),
                usadas=pd.concat([old['usadas'], used.assign(tarefa=task)], ignore_index=True),
                descartadas=gone.sort_values(['base', 'image_id']).reset_index(drop=True))


def split_for(data, fold, cfg, with_aptos=True) -> pd.DataFrame:
    """`fold` inteira no teste; as outras 80/20 por grupo. Copia entre bases que caia em partes diferentes
    sai do treino ou da validacao (a do APTOS, quando nenhuma das duas esta no teste)."""
    frame, name = data['frame'], cfg['aptos']['nome']
    if not with_aptos:
        frame = frame[frame.base != name]
    split = ef.split_fold(frame.reset_index(drop=True), fold, cfg)
    part = split.set_index('image_id').split
    drop = set()
    for r in data['cruzadas'].itertuples(index=False):
        a, b = part.get(r.image_id_a), part.get(r.image_id_b)
        if a is None or b is None or a == b:
            continue
        if 'test' in (a, b):
            drop.add(r.image_id_b if a == 'test' else r.image_id_a)
        else:
            drop.add(r.image_id_a if r.base_a == name else r.image_id_b)
    return split[~split.image_id.isin(drop)].reset_index(drop=True)


# ---------- vistas ----------
class Views:
    """image_id -> vista RGB, lida do disco sob demanda: a 512 px as tres bases ocupam 4,6 GB."""

    def __init__(self, array, ids):
        self.array, self.index = array, {i: k for k, i in enumerate(ids)}

    def __getitem__(self, image_id):
        return self.array[self.index[image_id]]


def open_views(root, frame, vista, size, cfg, chunk=256) -> Views:
    """Junta as vistas (`efficientnet.load_views`) num arquivo unico e o abre sem carregar na memoria."""
    folder = gg._path(root, cfg['cache_novas']) / 'vistas'
    ids = frame.image_id.tolist()
    data, index = folder / f'{vista}_{size}.npy', folder / f'{vista}_{size}.json'
    if not (data.is_file() and index.is_file() and json.loads(index.read_text(encoding='utf8')) == ids):
        folder.mkdir(parents=True, exist_ok=True)
        index.unlink(missing_ok=True)
        array = None
        for start in range(0, len(ids), chunk):
            part = frame.iloc[start:start + chunk]
            views = ef.load_views(root, part, vista, size, TASKS[cfg['tarefa']][1], cfg)
            block = np.stack([views[i] for i in part.image_id])
            if array is None:
                array = np.lib.format.open_memmap(data, mode='w+', dtype=np.uint8,
                                                  shape=(len(ids), *block.shape[1:]))
            array[start:start + len(part)] = block
        array.flush()
        del array
        index.write_text(json.dumps(ids), encoding='utf8')
    return Views(np.load(data, mmap_mode='r'), ids)


# ---------- treino com os graus ----------
def grade_targets(grades) -> np.ndarray:
    """Grau 0 a 4 -> quatro respostas em ordem: ">= 1", ">= 2", ">= 3", ">= 4"."""
    g = np.asarray(grades, float).reshape(-1, 1)
    return (g >= np.array(SAIDAS_GRAU)).astype(np.float32)


def grade_loss(logits, targets, valid, pos_weight):
    """Media das quatro saidas; foto com `valid` = 0 nao conta."""
    import torch.nn.functional as F
    weight = 1 + (pos_weight - 1) * targets
    each = (F.binary_cross_entropy_with_logits(logits, targets, reduction='none') * weight).mean(dim=1)
    return (each * valid).sum() / valid.sum().clamp(min=1)


def train_grades(cfg, arm, views, split, seed):
    """Igual a `efficientnet.train_model` (aumento, parada, precisao mista), com quatro saidas em ordem.
    A nota devolvida e a da saida ">= 2"."""
    import torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    amp = device.type == 'cuda'
    mean = torch.tensor(MEAN, device=device).view(1, 3, 1, 1)
    std = torch.tensor(STD, device=device).view(1, 3, 1, 1)
    parts = {s: split[split.split == s].reset_index(drop=True) for s in ('train', 'validation', 'test')}
    loaders = {}
    for name, p in parts.items():
        data = torch.utils.data.TensorDataset(torch.arange(len(p)), torch.from_numpy(grade_targets(p.grau)),
                                              torch.tensor(p.grau_valido.to_numpy(np.float32)))
        loaders[name] = torch.utils.data.DataLoader(data, batch_size=int(cfg['batch_size']),
                                                    shuffle=name == 'train',
                                                    generator=torch.Generator().manual_seed(seed))
    ok = parts['train'][parts['train'].grau_valido]
    t = grade_targets(ok.grau)
    pos_weight = torch.tensor((t == 0).sum(0) / np.maximum(1, (t == 1).sum(0)), dtype=torch.float32, device=device)
    model = ef.create_model(arm['rede'], seed, cfg['pretrained'], len(SAIDAS_GRAU)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg['learning_rate']),
                            weight_decay=float(cfg['weight_decay']))
    scaler = torch.amp.GradScaler('cuda', enabled=amp)
    gen = torch.Generator(device=device).manual_seed(int(seed))

    def pixels(name, idx):
        x = ef._stack(views, parts[name].image_id.iloc[idx.numpy()])
        return (x.to(device).float() / 255 - mean) / std

    def infer(name):
        model.eval()
        scores, total, count = [], 0.0, 0.0
        with torch.no_grad():
            for idx, y, valid in loaders[name]:
                with torch.autocast(device.type, enabled=amp):
                    logits = model(pixels(name, idx))
                    loss = grade_loss(logits, y.to(device), valid.to(device), pos_weight)
                total += float(loss) * float(valid.sum())
                count += float(valid.sum())
                scores.append(torch.sigmoid(logits[:, SAIDA_DOENTE].float()).cpu().numpy())
        return np.concatenate(scores) if scores else np.array([]), total / max(1.0, count)

    best, best_state, bad, best_epoch, epoch = float('inf'), None, 0, 0, 0
    for epoch in range(1, int(cfg['epochs']) + 1):
        model.train()
        for idx, y, valid in loaders['train']:
            opt.zero_grad(set_to_none=True)
            x = gg.augment_batch(pixels('train', idx), gen, cfg['aumento'])
            with torch.autocast(device.type, enabled=amp):
                loss = grade_loss(model(x), y.to(device), valid.to(device), pos_weight)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
        _, val_loss = infer('validation')
        if val_loss < best - 1e-6:
            best, bad, best_epoch = val_loss, 0, epoch
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= int(cfg['patience']):
                break
    model.load_state_dict(best_state)
    rows = []
    for name in ('validation', 'test'):
        scores, _ = infer(name)
        p = parts[name]
        rows.append(pd.DataFrame(dict(image_id=p.image_id, split=name, truth=p.label.astype(int),
                                      score=scores, seed=seed, base=p.base)))
    return pd.concat(rows, ignore_index=True), dict(epocas_rodadas=epoch, melhor_epoca=best_epoch)


# ---------- tabelas ----------
# leitura, braco A, braco B; diferenca = A - B
LEITURAS = [('R1', 'B0_384', 'B0_384_SEM_APTOS'), ('R2', 'B0_384_GRAUS', 'B0_384'),
            ('R3', 'B0_512', 'B0_384'), ('R4', 'B0_384', 'MNV3_224')]
ACOES = {'R1': ('faltavam fotos: usar o APTOS e avaliar a base DDR',
                'nao misturar o APTOS; suspeitar do atalho do tamanho'),
         'R2': ('treinar com graus', 'manter duas classes'),
         'R3': ('propor 512 px e medir no Pi', 'manter 384 px'),
         'R4': ('propor a B0 na retinopatia (D19)', 'manter a rede atual')}
METRICAS = ['auc', 'auc_g2x0', 'f1', 'especificidade']
CRITERIO = """Efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. Diferenca = braco_a - braco_b.

| Leitura | A favor se | Entao | Senao |
|---|---|---|---|
| R1. com x sem APTOS (B0_384) | efeito no Messidor2 e nenhum efeito contra no IDRiD | faltavam fotos: usar o APTOS e avaliar a base DDR | nao misturar o APTOS; suspeitar do atalho |
| R2. B0_384_GRAUS x B0_384 | efeito em >= 2 das 3 bases | treinar com graus | manter duas classes |
| R3. B0_512 x B0_384 | efeito em >= 2 das 3 bases | propor 512 px e medir no Pi | manter 384 px |
| R4. B0_384 x MNV3_224, no APTOS | efeito e IC95% que nao inclua o zero | propor a B0 na retinopatia (D19) | manter a rede atual |

So a parte medida no APTOS e confirmacao: IDRiD e Messidor2 ja foram usados em estudos anteriores."""


def main_sizes(info, sizes) -> pd.Series:
    """True nas fotos com um dos tamanhos (largura, altura) da AUC principal do APTOS."""
    wanted = {tuple(s) for s in sizes}
    return pd.Series([(w, h) in wanted for w, h in zip(info.largura, info.altura)], index=info.index)


def main_test(preds, info, cfg) -> pd.DataFrame:
    """Previsoes com o teste do APTOS restrito aos tamanhos principais; o resto nao muda."""
    keep = set(info.index[main_sizes(info, cfg['tamanhos_principais'])])
    out = (preds.split == 'test') & (preds.fold == cfg['aptos']['nome']) & ~preds.image_id.isin(keep)
    return preds[~out].reset_index(drop=True)


def _runs(preds):
    """(base de teste, braco, semente), validacao e teste de cada treino."""
    for key, g in preds.groupby(['fold', 'braco', 'seed']):
        yield key, g[g.split == 'validation'], g[g.split == 'test']


def auc_grade(test, grades, grade) -> float:
    """AUC de um grau contra o grau 0."""
    g = test.image_id.map(grades)
    part = test[g.isin([0, grade])]
    return auc(part.image_id.map(grades) == grade, part.score)


def per_seed(preds, grades, target) -> pd.DataFrame:
    """Uma linha por base de teste, braco e semente. `espec_roc` usa o limiar do proprio teste: so descritiva."""
    extra = [dict(base=fold, braco=arm, seed=int(seed), auc_g2x0=auc_grade(test, grades, 2),
                  limiar_sens=choose_threshold_for_sensitivity(val.truth, val.score, target)['threshold'],
                  espec_roc=roc_specificity(test.truth, test.score, target))
             for (fold, arm, seed), val, test in _runs(preds)]
    return ef.per_seed(preds, target).merge(pd.DataFrame(extra), on=['base', 'braco', 'seed'])


def results_table(seeds_table) -> pd.DataFrame:
    extra = (seeds_table.groupby(['tarefa', 'base', 'braco'])
             .agg(auc_g2x0=('auc_g2x0', 'mean'), espec_roc=('espec_roc', 'mean')).reset_index())
    return ef.results_table(seeds_table).merge(extra, on=['tarefa', 'base', 'braco'])


def by_grade(preds, grades, target) -> pd.DataFrame:
    """Por grau: AUC contra o grau 0 e fotos marcadas como doentes, com o limiar da validacao.
    `fn` so existe nos graus 2 a 4."""
    rows = []
    for (fold, arm, seed), val, test in _runs(preds):
        limit = choose_threshold_for_sensitivity(val.truth, val.score, target)['threshold']
        g = test.image_id.map(grades)
        for grade in range(5):
            part = test[g == grade]
            flagged = int((part.score >= limit).sum())
            rows.append(dict(base=fold, braco=arm, grau=grade, seed=seed, fotos=len(part),
                             auc_vs_g0=auc_grade(test, grades, grade) if grade else np.nan, marcadas=flagged,
                             fn=len(part) - flagged if grade >= 2 else np.nan))
    return (pd.DataFrame(rows).groupby(['base', 'braco', 'grau'])
            .agg(fotos=('fotos', 'first'), auc_vs_g0=('auc_vs_g0', 'mean'), marcadas=('marcadas', 'mean'),
                 fn=('fn', 'mean')).reset_index())


def aptos_by_size(preds, info, cfg) -> pd.DataFrame:
    """AUC no teste do APTOS com todas as fotos, nos tamanhos principais e em cada tamanho."""
    test = preds[(preds.split == 'test') & (preds.fold == cfg['aptos']['nome'])]
    columns = ['tamanho', 'braco', 'fotos', 'doentes', 'auc']
    if not len(test):
        return pd.DataFrame(columns=columns)
    size = test.image_id.map(info.largura.astype(str) + 'x' + info.altura.astype(str))
    main = test.image_id.isin(info.index[main_sizes(info, cfg['tamanhos_principais'])])
    groups = [('todas', test), ('principais', test[main])]
    groups += [(s, test[size == s]) for s in size.value_counts().index]
    rows = [dict(ordem=k, tamanho=name, braco=arm, fotos=len(g), doentes=int(g.truth.sum()),
                 auc=auc(g.truth, g.score))
            for k, (name, part) in enumerate(groups) for (arm, _), g in part.groupby(['braco', 'seed'])]
    return (pd.DataFrame(rows).groupby(['ordem', 'tamanho', 'braco'])
            .agg(fotos=('fotos', 'first'), doentes=('doentes', 'first'), auc=('auc', 'mean')).reset_index()[columns])


def validation_by_base(preds) -> pd.DataFrame:
    """AUC de validacao separada por base de origem (o APTOS domina a mistura)."""
    rows = [dict(teste=fold, braco=arm, base_validacao=b, fotos=len(g), doentes=int(g.truth.sum()),
                 auc=auc(g.truth, g.score))
            for (fold, arm, _), val, _ in _runs(preds) for b, g in val.groupby('base')]
    return (pd.DataFrame(rows).groupby(['teste', 'braco', 'base_validacao'])
            .agg(fotos=('fotos', 'first'), doentes=('doentes', 'first'), auc=('auc', 'mean')).reset_index())


def compare_arms(seeds_table, preds, groups, grades, cfg) -> pd.DataFrame:
    """R1 a R4 em cada base, com IC95% por reamostragem de grupos. A nota de cada foto e a media das sementes;
    F1 e especificidade usam o limiar de cada semente."""
    test = preds[preds.split == 'test']
    scores = {k: g.pivot(index='image_id', columns='seed', values='score')
              for k, g in test.groupby(['fold', 'braco'])}
    truth = test.drop_duplicates('image_id').set_index('image_id').truth
    limits = seeds_table.set_index(['base', 'braco', 'seed'])
    rows = []
    for base, t in seeds_table.groupby('base'):
        for name, a, b in LEITURAS:
            if (base, a) not in scores or (base, b) not in scores:
                continue
            sa = scores[(base, a)]
            sb = scores[(base, b)].loc[sa.index]
            seeds = sorted(set(sa.columns) & set(sb.columns))
            if not seeds:
                continue
            y, g = truth.loc[sa.index].to_numpy(int), sa.index.map(grades).to_numpy(float)

            def stats_of(arm, s):
                mean = s[seeds].mean(axis=1).to_numpy()
                f1_pred = [s[k].to_numpy() >= limits.limiar_f1[(base, arm, k)] for k in seeds]
                pred = [s[k].to_numpy() >= limits.limiar_sens[(base, arm, k)] for k in seeds]

                def grade2(i):
                    i = i[np.isin(g[i], [0, 2])]
                    return auc(g[i] == 2, mean[i])
                return dict(auc=lambda i: auc(y[i], mean[i]), auc_g2x0=grade2,
                            f1=lambda i: np.mean([ef.f1_of(y[i], p[i]) for p in f1_pred]),
                            especificidade=lambda i: np.mean([(~p[i][y[i] == 0]).mean() for p in pred]))

            fa, fb = stats_of(a, sa), stats_of(b, sb)
            for metric in METRICAS:
                v = t[t.braco.isin([a, b])].pivot(index='seed', columns='braco', values=metric).loc[seeds]
                low, high = gg.group_bootstrap(groups.loc[sa.index], y, lambda i: fa[metric](i) - fb[metric](i),
                                               int(cfg['bootstrap_repeats']), int(cfg['bootstrap_seed']))
                rows.append(dict(leitura=name, metrica=metric, base=base, braco_a=a, braco_b=b,
                                 **gg.effect(v[a], v[b]), ic95_baixo=low, ic95_alto=high, sementes=len(seeds)))
    return pd.DataFrame(rows, columns=['leitura', 'metrica', 'base', 'braco_a', 'braco_b', 'media_a', 'media_b',
                                       'diferenca', 'maior_desvio', 'mesmo_sinal', 'veredito', 'ic95_baixo',
                                       'ic95_alto', 'sementes'])


def read_criteria(comparisons, cfg) -> pd.DataFrame:
    """Resposta de R1 a R4, so pela AUC."""
    name = cfg['aptos']['nome']
    every = [*cfg['bases_antigas'], name]
    needed = dict(R1=cfg['bases_antigas'], R2=every, R3=every, R4=[name])
    rows = []
    for key, a, b in LEITURAS:
        c = comparisons[(comparisons.leitura == key) & (comparisons.metrica == 'auc')
                        & comparisons.base.isin(needed[key])].set_index('base')
        effect = c.veredito == 'efeito'
        favor, against = set(c.index[effect & (c.diferenca > 0)]), set(c.index[effect & (c.diferenca < 0)])
        if len(c) < len(needed[key]) or (c.veredito == 'sementes insuficientes').any():
            answer = 'incompleto'
        else:
            yes = {'R1': 'Messidor2' in favor and 'IDRiD' not in against,
                   'R4': name in favor and bool((c.ic95_baixo > 0).all())}.get(key, len(favor) >= 2)
            answer = 'a favor' if yes else 'nao'
        action = '' if answer == 'incompleto' else ACOES[key][0 if answer == 'a favor' else 1]
        rows.append(dict(leitura=key, braco_a=a, braco_b=b, bases_a_favor=' '.join(sorted(favor)),
                         bases_contra=' '.join(sorted(against)), resposta=answer, acao=action))
    return pd.DataFrame(rows)


def check_p04(results, reference, cfg) -> pd.DataFrame:
    """AUC do B0_384 sem o APTOS contra a do P04."""
    old = reference[(reference.tarefa == cfg['tarefa']) & (reference.braco == 'B0_384')].set_index('base').auc
    new = results[results.braco == 'B0_384_SEM_APTOS'].set_index('base').auc
    t = pd.DataFrame(dict(auc_p04=old, auc=new)).rename_axis('base').reset_index()
    t['diferenca'] = t.auc - t.auc_p04
    t['confere'] = np.where(t.diferenca.abs() <= float(cfg['tolerancia_p04']), 'sim', 'nao')
    return t


def write_tables(root, out, cfg, data) -> dict:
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
    info = data['frame'].set_index('image_id')
    main, target = main_test(preds, info, cfg), float(cfg['primary_target'])
    seeds_table = per_seed(main, info.grau, target)
    comparisons = compare_arms(seeds_table, main, info.group, info.grau, cfg)
    tables = dict(all_predictions=preds, epocas=pd.DataFrame(epochs), por_semente=seeds_table,
                  resultado=results_table(seeds_table), comparacoes=comparisons,
                  leitura=read_criteria(comparisons, cfg), por_grau=by_grade(main, info.grau, target),
                  aptos_por_tamanho=aptos_by_size(preds, info, cfg), validacao_por_base=validation_by_base(preds))
    for name, t in tables.items():
        t.to_csv(out / f'{name}.csv', index=False)
    _write_report(out, cfg, data, tables)
    return tables


def _write_report(out, cfg, data, t):
    fmt = lambda df: '```\n' + (df.to_string(index=False, float_format=lambda v: f'{v:.3f}') if len(df)
                                else '(sem dados)') + '\n```'
    sizes = ' e '.join(f'{w} x {h}' for w, h in cfg['tamanhos_principais'])
    late = int((t['epocas'].aviso != '').sum())
    gone = data['descartadas']
    lines = ['# Retinopatia com o APTOS (P06)', '',
             'Exploratorio. Doente = grau 2 ou mais. Cada base e o teste uma vez; o limiar sai SO da validacao.',
             f'No APTOS, todas as tabelas usam so as fotos de {sizes} (tamanho e rotulo andam juntos nas outras),',
             'exceto `aptos_por_tamanho.csv`.', '',
             '## Criterio de leitura', '', CRITERIO, '', '## Leitura (AUC)', '', fmt(t['leitura']), '',
             '## Resultado no teste (media das sementes)', '', fmt(t['resultado']), '',
             f'`f1` usa o limiar de maior F1 na validacao; `sensibilidade`, `especificidade` e `fn`, o limiar da',
             f'validacao para sensibilidade {cfg["primary_target"]}. `auc_g2x0`: grau 2 contra grau 0. `espec_roc`: '
             'especificidade',
             f'com sensibilidade {cfg["primary_target"]} no limiar do proprio teste; so descritiva.', '',
             '## Comparacoes', '', fmt(t['comparacoes']), '', '## Por grau', '', fmt(t['por_grau']), '',
             '## APTOS por tamanho de foto (descritivo)', '',
             fmt(t['aptos_por_tamanho'].query('tamanho in ["todas", "principais"]')), '',
             'Cada tamanho em separado: `aptos_por_tamanho.csv`.', '',
             '## AUC de validacao por base', '', fmt(t['validacao_por_base']), '',
             'Nao escolher braco pela validacao do APTOS: ela pode premiar o atalho do tamanho.', '',
             '## Bases e descarte', '', fmt(data['usadas']), '',
             fmt(gone.groupby(['base', 'motivo']).size().reset_index(name='fotos')), '',
             f'Fotos fora das saidas de grau (copias com graus diferentes): {int((~data["frame"].grau_valido).sum())}.',
             'O APTOS nao informa o paciente: os dois olhos podem cair em partes diferentes.', '', '## Epocas', '',
             f'{late} de {len(t["epocas"])} treinos tiveram a melhor epoca nas 2 ultimas permitidas '
             f'({cfg["epochs"]}).' + (' AVISO: o limite de epocas pode ter cortado o treino.' if late else '')]
    (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')


# ---------- estudo ----------
def jobs_for(cfg, arms=None, folds=None) -> list:
    """(braco, base de teste). O braco sem o APTOS nao tem o teste do APTOS: seria igual ao com APTOS."""
    known, name = {b['nome']: b for b in cfg['bracos']}, cfg['aptos']['nome']
    every = [name, *cfg['bases_antigas']]
    for given, options, what in ((arms, known, 'Braco'), (folds, every, 'Base')):
        unknown = [x for x in given or [] if x not in options]
        if unknown:
            raise ValueError(f'{what} desconhecido(a): {", ".join(unknown)}. Opcoes: {", ".join(options)}')
    chosen = sorted((known[a] for a in arms or known), key=lambda b: b['tamanho'])
    return [(arm, fold) for arm in chosen for fold in folds or every if arm['com_aptos'] or fold != name]


def run_study(root, data_root, cfg, arms=None, seeds=None, folds=None, out=None) -> Path:
    """Treina braco x base de teste x semente, reaproveitando o que ja existe, e escreve as tabelas."""
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), gg._path(root, out or cfg['output_root'])
    seeds = [int(s) for s in (seeds or cfg['seeds'])]
    jobs = jobs_for(cfg, arms, folds)
    data = prepare(root, data_root, cfg)
    gg.check_resume(out, data, cfg)
    out.mkdir(parents=True, exist_ok=True)
    names = list(dict.fromkeys(arm['nome'] for arm, _ in jobs))
    with TrainingEnvironmentLog(out, label='retinopatia_aptos', seeds=seeds, bracos=names):
        data['descartadas'].to_csv(out / 'descartadas.csv', index=False)
        data['usadas'].to_csv(out / 'bases_usadas.csv', index=False)
        (out / 'config_usada.json').write_text(json.dumps(gg._resumable_config(cfg), indent=2, ensure_ascii=False),
                                               encoding='utf8')
        splits, counts = {}, []
        for with_aptos in (True, False):                      # todas as divisoes, mesmo sem treinar
            for fold in [cfg['aptos']['nome'], *cfg['bases_antigas']][0 if with_aptos else 1:]:
                split = splits[(fold, with_aptos)] = split_for(data, fold, cfg, with_aptos)
                label = fold if with_aptos else f'{fold}_SEM_APTOS'
                split[['image_id', 'base', 'group', 'label', 'grau', 'grau_valido', 'split']].to_csv(
                    out / f'divisao_{label}.csv', index=False)
                counts.append(gg.split_counts(split).rename(columns=dict(glaucomas='doentes')).assign(
                    teste=fold, com_aptos='sim' if with_aptos else 'nao'))
        pd.concat(counts, ignore_index=True).to_csv(out / 'contagens.csv', index=False)
        opened, views = None, None
        for arm, fold in jobs:
            for seed in seeds:
                f = out / f'teste_{fold}' / f'seed_{seed}' / arm['nome'] / 'predictions.csv'
                if f.is_file():
                    continue
                if opened != (arm['vista'], arm['tamanho']):
                    opened = (arm['vista'], arm['tamanho'])
                    print(f'Vistas {arm["vista"]} {arm["tamanho"]} px', flush=True)
                    views = open_views(root, data['frame'], *opened, cfg)
                split = splits[(fold, arm['com_aptos'])]
                print(f'teste={fold} {arm["nome"]} seed={seed}', flush=True)
                p, info = (train_grades(cfg, arm, views, split, seed) if arm['graus'] else
                           ef.train_model(cfg, arm, views, split, seed, cfg['tarefa']))
                f.parent.mkdir(parents=True, exist_ok=True)
                (f.parent / 'epocas.json').write_text(json.dumps(info), encoding='utf8')
                tmp = f.with_suffix('.tmp')                     # so vira predictions.csv se terminou de gravar
                p.assign(tarefa=cfg['tarefa'], fold=fold, braco=arm['nome']).to_csv(tmp, index=False)
                tmp.replace(f)
        write_tables(root, out, cfg, data)
    return out
