"""Estudo P01: por que o glaucoma nao generaliza entre bases.

Cada base e o teste externo uma vez; as outras duas treinam, validam e guardam um teste interno.
"Dentro" = teste interno de uma base que estava no treino. "Fora" = base que o modelo nunca viu.
Fotos muito escuras e borradas revistas saem antes da divisao; os grupos (paciente ou mesmo olho)
nunca se separam. Nenhuma funcao de vista ou de descarte recebe o rotulo.
"""
from __future__ import annotations

import json
import random
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from .disc_policies import load_disc_config
from .glaucoma_binary import MEAN, STD, _views, auc, create_model, operating_points, render_view
from .leakage_audit import clusters
from .multibase import _find_base_dir, read_bases
from .optic_disc import disc_crop, expected_disc_diameter, locate_disc
from .quality import fov_mask

VISTAS_NOVAS = ('DISCO_25', 'SEM_DISCO', 'BORRADA')
CONTROLES = ('SEM_DISCO', 'BORRADA')
# criterio, metrica, braco A, braco B; diferenca = A - B
COMPARACOES = [('C3', 'queda', 'HYBRID_DISCO', 'HYBRID'),
               ('C4', 'auc_fora', 'HYBRID_DISCO', 'HYBRID'),
               ('C5', 'auc_fora', 'ALWAYS3_DISCO', 'HYBRID_DISCO'),
               ('C6', 'auc_fora', 'COMMON_DISCO', 'ALWAYS3_DISCO'),
               ('C7', 'auc_fora', 'DISCO_25', 'ALWAYS3_DISCO'),
               ('C8', 'auc_fora', 'HYBRID', 'HYBRID-SEM_AUG'),
               ('C8', 'auc_fora', 'HYBRID_DISCO', 'HYBRID_DISCO-SEM_AUG')]
CRITERIO = """Regra de efeito: a diferenca media e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. Diferenca = braco_a - braco_b.

| Comparacao | Se... | Entao... |
|---|---|---|
| C1. SEM_DISCO, dentro | AUC >= 0,70 | a rede acerta sem ver o disco: ha pista da base ou fora do disco |
| C2. BORRADA, dentro | AUC >= 0,70 | cor e iluminacao bastam: "jeitinho" confirmado; se C1 e C2 < 0,60, a hipotese perde forca |
| C3. queda dentro -> fora, HYBRID x HYBRID_DISCO | a queda do recorte e menor | o recorte remove pista da base; perder AUC dentro e esperado |
| C4. HYBRID_DISCO x HYBRID, fora | efeito em >= 2 das 3 bases | propor o recorte (ou descarta-lo, conforme o sinal); empate: manter HYBRID |
| C5. ALWAYS3_DISCO x HYBRID_DISCO, fora | sem retorno e melhor | o retorno a imagem inteira atrapalha |
| C6. COMMON_DISCO x ALWAYS3_DISCO, fora | sem CLAHE e melhor | o CLAHE no recorte atrapalha |
| C7. DISCO_25 x ALWAYS3_DISCO, fora | 2,5 DD e melhor | 4 DD era largo demais |
| C8. com x sem aumento (HYBRID e HYBRID_DISCO), fora | com aumento e melhor em >= 2 das 3 bases | propor o aumento como padrao |
| C9. revisao visual dos recortes | erro de disco > 10% numa base | o detector e causa provavel naquela base |"""


def _path(root, p) -> Path:
    p = Path(p)
    return p if p.is_absolute() else Path(root) / p


def write_rgb(path, rgb, quality=90):
    """Grava PNG ou JPG (caminhos com acento funcionam no Windows)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(path.suffix, cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR),
                           [cv2.IMWRITE_JPEG_QUALITY, quality] if path.suffix == '.jpg' else [])
    if not ok:
        raise IOError(f'Falha ao gravar {path}')
    path.write_bytes(buf.tobytes())


# ---------- descarte ----------
def descartadas(imagens_csv, revisao_csv, bases, limite_p50=30):
    """base, image_id, motivo. Muito escura pelo brilho; borrada so com veredito 'ruim' do humano."""
    q = pd.read_csv(imagens_csv, usecols=['base', 'image_id', 'p50'], dtype={'image_id': str})
    r = pd.read_csv(revisao_csv, dtype=str, keep_default_na=False)
    a = q[q.p50 < limite_p50][['base', 'image_id']].assign(motivo='muito_escura')
    b = r[(r.motivo == 'borrada') & (r.veredito.str.strip().str.lower() == 'ruim')][['base', 'image_id']].assign(motivo='borrada_revista')
    out = pd.concat([a, b]); out = out[out.base.isin(bases)]
    return out.drop_duplicates(['base', 'image_id']).sort_values(['base', 'image_id']).reset_index(drop=True)


def split_discard(frame, lista):
    """Separa (mantidas, descartadas que existem no estudo). Nao olha o rotulo."""
    chave = pd.MultiIndex.from_frame(lista[['base', 'image_id']])
    fora = pd.MultiIndex.from_frame(frame[['base', 'image_id']]).isin(chave)
    presentes = frame.loc[fora, ['base', 'image_id']].merge(lista, on=['base', 'image_id'])
    presentes = presentes.sort_values(['base', 'image_id']).reset_index(drop=True)
    return frame[~fora].reset_index(drop=True), presentes


def discard_by_class(frame, presentes):
    """Contagem por base e rotulo. So para relatar; nao decide nada."""
    f = frame.merge(presentes, on=['base', 'image_id'], how='left')
    rows = []
    for (base, y), g in f.groupby(['base', 'label']):
        me, br = int((g.motivo == 'muito_escura').sum()), int((g.motivo == 'borrada_revista').sum())
        rows.append(dict(base=base, rotulo=int(y), antes=len(g), muito_escura=me, borrada_revista=br,
                         depois=len(g) - me - br))
    return pd.DataFrame(rows)


# ---------- vistas ----------
def fill_disc(rgb, cfg, radius_dd=1.25, work=768):
    """Cobre o disco com a cor mediana ao redor. Raio fixo pelo campo, para nao vazar o tamanho do disco."""
    h, w = rgb.shape[:2]; s = work / max(h, w)
    small = cv2.resize(rgb, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
    dd = expected_disc_diameter(fov_mask(small, dict(cfg, work_size=work))[0]) / s
    d = locate_disc(rgb, cfg, work=work)
    yy, xx = np.ogrid[:h, :w]; r2 = (xx - d.cx) ** 2 + (yy - d.cy) ** 2; r = radius_dd * dd
    ring = (r2 > r * r) & (r2 <= (1.5 * r) ** 2) & (rgb.max(2) > 15)
    out = rgb.copy()
    out[r2 <= r * r] = np.median(rgb[ring], axis=0).astype(np.uint8) if ring.any() else 0
    return out

def render_vista(rgb, cfg, vista, size=224):          # cfg = src.data.load_config(root)
    if vista == 'DISCO_25':
        d = load_disc_config()
        disc = locate_disc(rgb, cfg, int(d['work']), float(d['fov_degrees']), float(d['min_confidence']))
        return disc_crop(rgb, disc, 2.5, size, float(d['clahe_clip']))
    if vista == 'SEM_DISCO':
        return render_view(fill_disc(rgb, cfg), cfg, 'HYBRID', size)
    if vista == 'BORRADA':
        x = render_view(rgb, cfg, 'HYBRID', size)
        return cv2.resize(cv2.resize(x, (16, 16), interpolation=cv2.INTER_AREA), (size, size),
                          interpolation=cv2.INTER_LINEAR)
    return render_view(rgb, cfg, vista, size)


def load_views(root, frame, vista, cfg):
    """image_id -> vista RGB uint8. Reaproveita o cache em PNG."""
    from .data import load_config, read_rgb
    arch, size = load_config(root), int(cfg['input_size'])
    if vista not in VISTAS_NOVAS:
        return _views(root, arch, frame, vista, size, _path(root, cfg['cache_dir']))
    cache = _path(root, cfg['cache_novas']) / vista / str(size)

    def one(item):
        image_id, path = item
        f = cache / f'{image_id}.png'
        if not f.is_file():
            write_rgb(f, render_vista(read_rgb(path), arch, vista, size))
        return image_id, read_rgb(f)

    with ThreadPoolExecutor(6) as ex:
        return dict(ex.map(one, zip(frame.image_id, frame.path)))


# ---------- grupos e divisao ----------
def read_patient_ids(data_root, bases) -> dict:
    """image_id -> patient_id, so onde a base informa."""
    out = {}
    for name in bases:
        d = _find_base_dir(Path(data_root), name)
        if d is None or not (d / 'labels.csv').is_file():
            continue
        L = pd.read_csv(d / 'labels.csv', dtype=str, keep_default_na=False)
        if 'patient_id' in L:
            out.update({i: f'{name}:{p.strip()}' for i, p in zip(L.image_id, L.patient_id) if p.strip()})
    return out


def add_groups(frame, pairs, patient_ids):
    """Coluna `group`: mesmo paciente ou mesmo olho. Sem ligacao, o grupo e a propria imagem."""
    out = frame.copy()
    ids = set(out.image_id)
    links = pairs[['image_id_a', 'image_id_b']].astype(str)
    links = [links[links.image_id_a.isin(ids) & links.image_id_b.isin(ids)]]
    patients = out.image_id.map(patient_ids).dropna()
    for _, idx in patients.groupby(patients).groups.items():
        same = out.loc[idx, 'image_id'].tolist()
        links.append(pd.DataFrame(dict(image_id_a=same[0], image_id_b=same[1:])))
    cluster = clusters(pd.concat(links, ignore_index=True))
    out['group'] = out.image_id.map(cluster).fillna(out.image_id)
    return out


def grouped_split(frame, test_base, seed, fr=(.6, .2, .2)):
    """test_base inteira = teste externo; nas outras, 60/20/20 por grupo. Sorteio independente por base."""
    out = frame.copy().reset_index(drop=True); out['split'] = 'test'
    for base, p in out[out.base != test_base].groupby('base'):
        rng = np.random.default_rng([seed, zlib.crc32(base.encode())])
        g = p.groupby('group').label.max()
        for _, ids in g.groupby(g).groups.items():
            ids = np.array(sorted(ids)); rng.shuffle(ids)
            a = round(fr[0] * len(ids)); b = a + round(fr[1] * len(ids))
            out.loc[p.index[p.group.isin(ids[:a])], 'split'] = 'train'
            out.loc[p.index[p.group.isin(ids[a:b])], 'split'] = 'validation'
    return out


def split_counts(split):
    """Imagens e glaucomas por base e particao."""
    return (split.groupby(['base', 'split']).agg(imagens=('label', 'size'), glaucomas=('label', 'sum'),
                                                 grupos=('group', 'nunique')).reset_index())


# ---------- aumento e treino ----------
def augment_batch(x, gen, a):
    """x normalizado, no dispositivo; gen = torch.Generator(device=x.device).manual_seed(seed). So no treino."""
    import torch
    import torch.nn.functional as F
    n, d = len(x), x.device; u = lambda *s: torch.rand(*s, generator=gen, device=d)
    m = torch.tensor(MEAN, device=d).view(1, 3, 1, 1); sd = torch.tensor(STD, device=d).view(1, 3, 1, 1)
    r = (u(n) * 2 - 1) * np.deg2rad(a['giro_graus']); fl = torch.where(u(n) < .5, -1., 1.)
    th = torch.zeros(n, 2, 3, device=d)
    th[:, 0, 0] = torch.cos(r) * fl; th[:, 0, 1] = -torch.sin(r)
    th[:, 1, 0] = torch.sin(r) * fl; th[:, 1, 1] = torch.cos(r)
    p = F.grid_sample(x * sd + m, F.affine_grid(th, x.shape, align_corners=False), align_corners=False)  # fora = preto
    lo, hi = a['sigma_px']                                                       # desfoque
    s = torch.where(u(n) < a['p_desfoque'], lo + (hi - lo) * u(n), torch.full((n,), .01, device=d))
    k = torch.exp(-torch.arange(-6, 7, device=d) ** 2 / (2 * s[:, None] ** 2))
    k = (k / k.sum(1, keepdim=True)).repeat_interleave(3, 0)
    h, w = p.shape[2:]; q = F.pad(p, (6, 6, 6, 6), mode='replicate').reshape(1, 3 * n, h + 12, w + 12)
    q = F.conv2d(F.conv2d(q, k[:, None, :, None], groups=3 * n), k[:, None, None, :], groups=3 * n)
    p = q.reshape(n, 3, h, w); campo = p.amax(1, keepdim=True) > .06
    c = a['cor_contraste']
    p = p * (1 - c + 2 * c * u(n, 3, 1, 1))                                      # ganho por canal
    mu = p.mean((1, 2, 3), keepdim=True)
    p = (p - mu) * (1 - c + 2 * c * u(n, 1, 1, 1)) + mu                          # contraste
    lo, hi = a['fator_escuro']                                                   # escurecer
    e = torch.where(u(n) < a['p_escuro'], lo + (hi - lo) * u(n), torch.ones(n, device=d))
    p = (p * e.view(-1, 1, 1, 1)).clamp(0, 1) * campo                            # fundo continua preto
    return (p - m) / sd


def train_views(root, cfg, views, frame, seed, augment):
    """Mesmo laco de glaucoma_binary.train_binary, com vistas prontas e aumento opcional so no treino.
    Devolve (previsoes de validacao e teste, dict com epocas_rodadas e melhor_epoca)."""
    import torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    def loader(part, shuffle):
        x = np.stack([views[i] for i in part.image_id]).astype(np.float32) / 255
        x = torch.from_numpy(((x - MEAN) / STD).transpose(0, 3, 1, 2).copy())
        y = torch.tensor(part['label'].to_numpy(np.float32)).view(-1, 1)
        return torch.utils.data.DataLoader(torch.utils.data.TensorDataset(x, y), batch_size=int(cfg['batch_size']),
                                           shuffle=shuffle, generator=torch.Generator().manual_seed(seed))

    parts = {s: frame[frame.split == s].reset_index(drop=True) for s in ('train', 'validation', 'test')}
    loaders = {s: loader(p, s == 'train') for s, p in parts.items()}
    tr = parts['train']['label']
    pos_weight = torch.tensor([(tr == 0).sum() / max(1, (tr == 1).sum())], dtype=torch.float32, device=device)
    model = create_model(seed, cfg['pretrained']).to(device)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg['learning_rate']),
                            weight_decay=float(cfg['weight_decay']))
    gen = torch.Generator(device=device).manual_seed(int(seed))

    def infer(dl):
        model.eval()
        scores, total = [], 0.0
        with torch.no_grad():
            for x, y in dl:
                logits = model(x.to(device))
                total += float(loss_fn(logits, y.to(device)).item()) * len(y)
                scores.append(torch.sigmoid(logits).cpu().numpy().ravel())
        return np.concatenate(scores) if scores else np.array([]), total / max(1, len(dl.dataset))

    best, best_state, bad, best_epoch, epoch = float('inf'), None, 0, 0, 0
    for epoch in range(1, int(cfg['epochs']) + 1):
        model.train()
        for x, y in loaders['train']:
            x = x.to(device)
            if augment:
                x = augment_batch(x, gen, cfg['aumento'])
            opt.zero_grad(set_to_none=True)
            loss_fn(model(x), y.to(device)).backward()
            opt.step()
        _, val_loss = infer(loaders['validation'])
        if val_loss < best - 1e-6:
            best, bad, best_epoch = val_loss, 0, epoch
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= int(cfg['patience']):
                break
    model.load_state_dict(best_state)
    rows = []
    for split in ('validation', 'test'):
        scores, _ = infer(loaders[split])
        p = parts[split]
        rows.append(pd.DataFrame(dict(image_id=p.image_id, split=split, truth=p['label'].astype(int),
                                      score=scores, seed=seed, base=p.base)))
    return pd.concat(rows, ignore_index=True), dict(epocas_rodadas=epoch, melhor_epoca=best_epoch)


# ---------- tabelas ----------
def _auc_of(part):
    return auc(part.truth, part.score) if len(part) else float('nan')


def inside_outside(preds) -> pd.DataFrame:
    """AUC dentro e fora, por base, braco e semente (ver o cabecalho do modulo)."""
    test, rows = preds[preds.split == 'test'], []
    for (base, arm, seed), g in test.groupby(['base', 'braco', 'seed']):
        inner, outer = g[g.fold != base], g[g.fold == base]
        per_fold = [_auc_of(p) for _, p in inner.groupby('fold')]
        inside = float(np.mean(per_fold)) if per_fold else float('nan')
        same = _auc_of(outer[outer.image_id.isin(inner.image_id)])
        rows.append(dict(base=base, braco=arm, seed=int(seed), auc_dentro=inside, auc_fora_mesmas=same,
                         auc_fora=_auc_of(outer), queda=inside - same))
    return pd.DataFrame(rows)


def effect(a, b) -> dict:
    """Regra de efeito sobre dois vetores pareados por semente."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    std = float(max(a.std(ddof=1), b.std(ddof=1))) if len(d) > 1 else float('nan')
    same = bool((d > 0).all() or (d < 0).all())
    if len(d) < 3 or not np.isfinite(d).all():
        verdict = 'sementes insuficientes'
    else:
        verdict = 'efeito' if abs(d.mean()) > std and same else 'empate'
    return dict(media_a=float(a.mean()), media_b=float(b.mean()), diferenca=float(d.mean()), maior_desvio=std,
                mesmo_sinal='sim' if same else 'nao', veredito=verdict)


def group_bootstrap(groups, truth, stat, repeats, seed):
    """IC95% reamostrando grupos inteiros, separados em com e sem doente. `stat` recebe indices."""
    rng = np.random.default_rng(int(seed))
    code, _ = pd.factorize(pd.Series(groups).to_numpy())
    members = [np.flatnonzero(code == k) for k in range(code.max() + 1)]
    sick = np.array([np.asarray(truth)[m].max() == 1 for m in members])
    pos, neg = np.flatnonzero(sick), np.flatnonzero(~sick)
    values = []
    for _ in range(int(repeats)):
        pick = np.r_[rng.choice(pos, len(pos)) if len(pos) else pos, rng.choice(neg, len(neg)) if len(neg) else neg]
        values.append(stat(np.concatenate([members[k] for k in pick])))
    values = np.array(values, float)
    if not np.isfinite(values).any():
        return float('nan'), float('nan')
    low, high = np.nanquantile(values, [.025, .975])
    return float(low), float(high)


class _Scores:
    """Nota media das sementes, por rodada, base e braco."""

    def __init__(self, preds):
        t = preds[preds.split == 'test']
        self.mean = {k: g.groupby('image_id').score.mean() for k, g in t.groupby(['fold', 'base', 'braco'])}
        self.truth = t.drop_duplicates('image_id').set_index('image_id').truth
        self.folds = sorted(t.fold.unique())

    def metric(self, base, arm, metric):
        """(ids, funcao dos indices) para auc_dentro, auc_fora ou queda; None se faltar rodada."""
        inner = [self.mean[(f, base, arm)] for f in self.folds if f != base and (f, base, arm) in self.mean]
        outer = self.mean.get((base, base, arm))
        if (metric != 'auc_fora' and not inner) or (metric != 'auc_dentro' and outer is None):
            return None
        ids = outer.index if metric == 'auc_fora' else inner[0].index
        y = self.truth.loc[ids].to_numpy()
        columns = [] if metric == 'auc_fora' else [s.loc[ids].to_numpy() for s in inner]
        out = None if metric == 'auc_dentro' else outer.loc[ids].to_numpy()

        def stat(i):
            inside = np.mean([auc(y[i], c[i]) for c in columns]) if columns else 0.0
            outside = auc(y[i], out[i]) if out is not None else 0.0
            return outside if metric == 'auc_fora' else inside - outside
        return ids, stat


def compare_arms(table, preds, groups, repeats, seed) -> pd.DataFrame:
    """C3 a C8, por base externa."""
    scores, rows = _Scores(preds), []
    for name, metric, a, b in COMPARACOES:
        for base in sorted(table.base.unique()):
            t = table[table.base == base].pivot(index='seed', columns='braco', values=metric)
            if a not in t or b not in t:
                continue
            t = t[[a, b]].dropna()
            sa, sb = scores.metric(base, a, metric), scores.metric(base, b, metric)
            if not len(t) or sa is None or sb is None:
                continue
            ids = sa[0]
            low, high = group_bootstrap(groups.loc[ids], scores.truth.loc[ids].to_numpy(),
                                        lambda i: sa[1](i) - sb[1](i), repeats, seed)
            rows.append(dict(comparacao=name, metrica=metric, base=base, braco_a=a, braco_b=b,
                             **effect(t[a], t[b]), ic95_baixo=low, ic95_alto=high, sementes=len(t)))
    return pd.DataFrame(rows, columns=['comparacao', 'metrica', 'base', 'braco_a', 'braco_b', 'media_a', 'media_b',
                                       'diferenca', 'maior_desvio', 'mesmo_sinal', 'veredito', 'ic95_baixo',
                                       'ic95_alto', 'sementes'])


def summary_inside_outside(table, preds, groups, repeats, seed) -> pd.DataFrame:
    """Media das sementes, com IC95% da AUC dentro (leitura de C1 e C2)."""
    scores, rows = _Scores(preds), []
    for (base, arm), g in table.groupby(['base', 'braco']):
        s, low, high = scores.metric(base, arm, 'auc_dentro'), float('nan'), float('nan')
        if s is not None:
            low, high = group_bootstrap(groups.loc[s[0]], scores.truth.loc[s[0]].to_numpy(), s[1], repeats, seed)
        rows.append(dict(base=base, braco=arm, auc_dentro=g.auc_dentro.mean(), dentro_ic95_baixo=low,
                         dentro_ic95_alto=high, auc_fora_mesmas=g.auc_fora_mesmas.mean(),
                         auc_fora=g.auc_fora.mean(), queda=g.queda.mean(), sementes=g.seed.nunique()))
    return pd.DataFrame(rows)


def operating_table(preds, by_class, cfg) -> pd.DataFrame:
    """Limiar na validacao da rodada; teste = SO a base externa. FN ao lado dos doentes descartados."""
    lost = by_class[by_class.rotulo == 1].set_index('base')
    lost = (lost.antes - lost.depois).to_dict()
    tables = []
    for (fold, arm, seed), g in preds.groupby(['fold', 'braco', 'seed']):
        test = g[(g.split == 'test') & (g.base == fold)]
        t = operating_points(g[g.split == 'validation'], test, cfg['sensitivity_targets'],
                             int(cfg['bootstrap_repeats']), int(cfg['bootstrap_seed']) + int(seed))
        t.insert(0, 'seed', seed); t.insert(0, 'braco', arm); t.insert(0, 'base', fold)
        t['test_auc'] = _auc_of(test)
        t['doentes_descartados'] = int(lost.get(fold, 0))
        tables.append(t)
    return pd.concat(tables, ignore_index=True)


def reference_v1(path, frame, bases, cfg) -> pd.DataFrame:
    """v1 nas imagens que sobraram. O limiar continua o da validacao completa do v1; muda so o teste."""
    path = Path(path)
    columns = ['base', 'braco', 'seed', 'auc', 'fn', 'n_pos', 'especificidade', 'n']
    if not path.is_file():
        return pd.DataFrame(columns=columns)
    v = pd.read_csv(path, dtype={'image_id': str})
    v = v[(v.task == 'glaucoma') & v.policy.isin(['HYBRID', 'HYBRID_DISCO']) & v.fold.isin(bases)]
    rows = []
    for (fold, policy, seed), g in v.groupby(['fold', 'policy', 'seed']):
        test = g[(g.split == 'test') & g.image_id.isin(frame[frame.base == fold].image_id)]
        if not len(test):
            continue
        p = operating_points(g[g.split == 'validation'], test, [float(cfg['primary_target'])], 1, 0).iloc[0]
        rows.append(dict(base=fold, braco=policy, seed=int(seed), auc=_auc_of(test), fn=int(p.fn),
                         n_pos=int(p.n_pos), especificidade=p.test_spec, n=len(test)))
    return pd.DataFrame(rows, columns=columns)


# ---------- estudo ----------
def prepare(root, data_root, cfg) -> dict:
    """Le as bases, descarta e agrupa. Nao grava nada."""
    raw, used = read_bases(data_root, 'glaucoma', cfg['bases'], cfg.get('exclude_splits'))
    missing = used[used.usadas == 0].base.tolist()
    if missing:
        raise FileNotFoundError(f'Bases sem imagens em {data_root}: {", ".join(missing)}')
    if raw.image_id.duplicated().any():
        raise ValueError('image_id repetido entre bases')
    d = cfg['descarte']
    lista = descartadas(_path(root, d['imagens']), _path(root, d['revisao']), cfg['bases'], float(d['limite_p50']))
    frame, presentes = split_discard(raw, lista)
    pairs = pd.read_csv(_path(root, cfg['pares']), dtype={'image_id_a': str, 'image_id_b': str})
    frame = add_groups(frame, pairs, read_patient_ids(data_root, cfg['bases']))
    return dict(frame=frame, usadas=used, descartadas=presentes, por_classe=discard_by_class(raw, presentes))


def _resumable_config(cfg):
    """O que nao pode mudar entre o inicio e a retomada (sementes e pasta das bases podem)."""
    keep = {k: v for k, v in cfg.items() if k not in ('dataset_root', 'seeds', 'output_root')}
    return json.loads(json.dumps(keep))


def check_resume(out, data, cfg):
    """Recusa misturar treinos com descarte ou configuracao diferentes dos ja gravados."""
    out = Path(out)
    if not any(out.glob('teste_*/seed_*/*/predictions.csv')):
        return
    f = out / 'descartadas.csv'
    old = pd.read_csv(f, dtype=str, keep_default_na=False) if f.is_file() else None
    new = data['descartadas'].astype(str)
    if old is None or old.values.tolist() != new.values.tolist():
        raise RuntimeError(f'O descarte atual e diferente do gravado em {f}. Os treinos ja feitos usaram outra '
                           'lista; restaure a revisao.csv daquele momento ou use uma pasta de saida nova.')
    f = out / 'config_usada.json'
    if not f.is_file() or json.loads(f.read_text(encoding='utf8')) != _resumable_config(cfg):
        raise RuntimeError(f'A configuracao atual e diferente da gravada em {f}. Use a mesma ou uma pasta nova.')


def run_study(root, data_root, cfg, arms=None, seeds=None, folds=None, out=None) -> Path:
    """Treina base externa x braco x semente, reaproveitando o que ja existe, e escreve as tabelas."""
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), _path(root, out or cfg['output_root'])
    known = {b['nome']: b for b in cfg['bracos']}
    arms = list(arms or known)
    unknown = [a for a in arms if a not in known]
    if unknown:
        raise ValueError(f'Braco desconhecido: {", ".join(unknown)}. Opcoes: {", ".join(known)}')
    seeds, folds = [int(s) for s in (seeds or cfg['seeds'])], list(folds or cfg['bases'])
    data = prepare(root, data_root, cfg)
    check_resume(out, data, cfg)
    out.mkdir(parents=True, exist_ok=True)
    with TrainingEnvironmentLog(out, label='glaucoma_generalizacao', seeds=seeds, bracos=arms, folds=folds):
        data['descartadas'].to_csv(out / 'descartadas.csv', index=False)
        data['por_classe'].to_csv(out / 'descarte_por_classe.csv', index=False)
        data['usadas'].to_csv(out / 'bases_usadas.csv', index=False)
        (out / 'config_usada.json').write_text(json.dumps(_resumable_config(cfg), indent=2, ensure_ascii=False),
                                               encoding='utf8')
        splits = {f: grouped_split(data['frame'], f, int(cfg['split_seed'])) for f in folds}
        for fold, s in splits.items():
            s[['image_id', 'base', 'group', 'label', 'split']].to_csv(out / f'divisao_{fold}.csv', index=False)
        for arm in arms:
            views = None
            for fold in folds:
                for seed in seeds:
                    f = out / f'teste_{fold}' / f'seed_{seed}' / arm / 'predictions.csv'
                    if f.is_file():
                        continue
                    if views is None:
                        print(f'Vistas de {arm} ({known[arm]["vista"]})', flush=True)
                        views = load_views(root, data['frame'], known[arm]['vista'], cfg)
                    print(f'teste={fold} {arm} seed={seed}', flush=True)
                    p, info = train_views(root, cfg, views, splits[fold], seed, bool(known[arm]['aumento']))
                    f.parent.mkdir(parents=True, exist_ok=True)
                    (f.parent / 'epocas.json').write_text(json.dumps(info), encoding='utf8')
                    tmp = f.with_suffix('.tmp')                 # so vira predictions.csv se terminou de gravar
                    p.assign(fold=fold, braco=arm).to_csv(tmp, index=False)
                    tmp.replace(f)
        write_tables(root, out, cfg, data)
    return out


def write_tables(root, out, cfg, data):
    """Todas as tabelas, a partir de todas as previsoes ja gravadas em `out`."""
    files = sorted(Path(out).glob('teste_*/seed_*/*/predictions.csv'))
    preds = pd.concat([pd.read_csv(f, dtype={'image_id': str}) for f in files], ignore_index=True)
    preds.to_csv(out / 'all_predictions.csv', index=False)
    epochs = []
    for f in files:
        info = json.loads((f.parent / 'epocas.json').read_text(encoding='utf8'))
        epochs.append(dict(fold=f.parents[2].name.removeprefix('teste_'), braco=f.parent.name,
                           seed=int(f.parents[1].name.removeprefix('seed_')), **info,
                           aviso='perto do limite' if info['melhor_epoca'] >= int(cfg['epochs']) - 1 else ''))
    epochs = pd.DataFrame(epochs)
    epochs.to_csv(out / 'epocas.csv', index=False)
    groups = data['frame'].set_index('image_id').group
    repeats, seed = int(cfg['bootstrap_repeats']), int(cfg['bootstrap_seed'])
    table = inside_outside(preds)
    table.to_csv(out / 'auc_dentro_fora.csv', index=False)
    summary = summary_inside_outside(table, preds, groups, repeats, seed)
    summary.to_csv(out / 'resumo_dentro_fora.csv', index=False)
    points = operating_table(preds, data['por_classe'], cfg)
    points.to_csv(out / 'pontos_de_operacao.csv', index=False)
    comparisons = compare_arms(table, preds, groups, repeats, seed)
    comparisons.to_csv(out / 'comparacoes.csv', index=False)
    v1 = reference_v1(_path(root, cfg['previsoes_v1']), data['frame'], cfg['bases'], cfg)
    v1.to_csv(out / 'referencia_v1.csv', index=False)
    _write_report(Path(out), cfg, data, epochs, summary, points, comparisons, v1)


def _write_report(out, cfg, data, epochs, summary, points, comparisons, v1):
    fmt = lambda df: '```\n' + (df.to_string(index=False, float_format=lambda v: f'{v:.3f}') if len(df)
                                else '(sem dados)') + '\n```'
    target = float(cfg['primary_target'])
    main = (points[points.target == target].groupby(['base', 'braco'])
            .agg(auc=('test_auc', 'mean'), fn=('fn', 'mean'), n_pos=('n_pos', 'first'),
                 doentes_descartados=('doentes_descartados', 'first'), sensibilidade=('test_sens', 'mean'),
                 especificidade=('test_spec', 'mean'), sementes=('seed', 'nunique')).reset_index())
    old = v1.groupby(['base', 'braco']).agg(auc=('auc', 'mean'), fn=('fn', 'mean'), n_pos=('n_pos', 'first'),
                                            especificidade=('especificidade', 'mean'),
                                            sementes=('seed', 'nunique')).reset_index()
    late = int((epochs.aviso != '').sum())
    detector = out / 'detector_por_base.csv'
    lines = ['# Glaucoma: por que nao generaliza entre bases (P01)', '',
             'Exploratorio: as tres bases ja foram vistas no v1. Limiar escolhido SO na validacao.',
             '`dentro` = teste interno de base que estava no treino; `fora` = base nunca vista.',
             f'Controles, nunca candidatos: {", ".join(CONTROLES)}.', '',
             '## Criterio de leitura', '', CRITERIO, '',
             '## Bases e descarte', '', fmt(data['usadas']), '', fmt(data['por_classe']), '',
             '## AUC dentro e fora (media das sementes)', '', fmt(summary), '',
             '`auc_fora_mesmas` usa as mesmas imagens de `auc_dentro`; queda = auc_dentro - auc_fora_mesmas.',
             'IC95% por reamostragem de grupos sobre a nota media das sementes. Poucos doentes no teste interno:',
             'nao concluir por uma base so.', '',
             '## Comparacoes (C3 a C8)', '', fmt(comparisons), '',
             'Em C3 a metrica e a queda: diferenca negativa = o recorte cai menos.', '',
             f'## Base externa, alvo de sensibilidade {target} (media das sementes)', '', fmt(main), '',
             '`fn` = glaucoma chamado de normal, entre os `n_pos` avaliados. `doentes_descartados` sairam antes do',
             'teste e nao entram no `fn`.', '',
             '## Referencia: v1 nas mesmas imagens', '', fmt(old), '',
             'So contexto: divisao, bases de treino, aumento e epocas tambem mudaram; a diferenca nao tem causa unica.', '',
             '## Epocas', '',
             f'{late} de {len(epochs)} treinos tiveram a melhor epoca nas 2 ultimas permitidas ({cfg["epochs"]}).'
             + (' AVISO: o limite de epocas pode ter cortado o treino.' if late else ''), '',
             '## Revisao dos recortes (C9)', '',
             fmt(pd.read_csv(detector)) if detector.is_file() else 'Pendente: preencha a revisao dos recortes.']
    (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')


# ---------- folhas para revisao humana ----------
def _grid(tiles, columns):
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % columns)
    return np.vstack([np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)])


def augment_sheet(root, cfg, frame, path, images=6, variations=4, seed=42):
    """Uma linha por imagem: a vista HYBRID original e as variacoes do aumento."""
    import torch
    rows = frame.sample(frac=1, random_state=seed).groupby('base').head(-(-images // frame.base.nunique()))
    rows = rows.sort_values('base').head(images)
    views = load_views(root, rows, 'HYBRID', cfg)
    x = np.stack([views[i] for i in rows.image_id]).astype(np.float32) / 255
    x = torch.from_numpy(((x - MEAN) / STD).transpose(0, 3, 1, 2).copy())
    gen = torch.Generator().manual_seed(int(seed))
    columns = [x] + [augment_batch(x, gen, cfg['aumento']) for _ in range(variations)]
    show = lambda t: np.clip((t.numpy().transpose(0, 2, 3, 1) * STD + MEAN) * 255, 0, 255).astype(np.uint8)
    columns = [show(c) for c in columns]
    write_rgb(path, _grid([c[i] for i in range(len(rows)) for c in columns], variations + 1))


def crop_review(root, data_root, cfg, per_base=40, seed=42, size=400) -> Path:
    """Folhas com o disco detectado (circulo) e a borda do recorte (quadrado). Mostra so um codigo neutro."""
    from .data import load_config, read_rgb
    out = _path(root, cfg['cache_novas']) / 'revisao'
    review = out / 'revisao_recortes.csv'
    if review.is_file() and (pd.read_csv(review, dtype=str, keep_default_na=False).disco_ok.str.strip() != '').any():
        raise RuntimeError(f'{review} ja tem respostas; nao vou sobrescrever.')
    frame = prepare(root, data_root, cfg)['frame']
    arch, d = load_config(root), load_disc_config()
    pick = pd.concat([g.sample(min(per_base, len(g)), random_state=seed) for _, g in frame.groupby('base', sort=False)],
                     ignore_index=True)
    pick['codigo'] = [f'R{i:03d}' for i in range(1, len(pick) + 1)]

    def tile(item):
        rgb = read_rgb(item.path)
        disc = locate_disc(rgb, arch, int(d['work']), float(d['fov_degrees']), float(d['min_confidence']))
        s = size / max(rgb.shape[:2])
        small = cv2.resize(rgb, (round(rgb.shape[1] * s), round(rgb.shape[0] * s)), interpolation=cv2.INTER_AREA)
        img = np.zeros((size, size, 3), np.uint8)
        img[:small.shape[0], :small.shape[1]] = small
        c, half = (round(disc.cx * s), round(disc.cy * s)), round(float(d['dd_factor']) * disc.dd * s / 2)
        cv2.circle(img, c, max(2, round(disc.radius * s)), (0, 255, 0), 1)
        cv2.rectangle(img, (c[0] - half, c[1] - half), (c[0] + half, c[1] + half), (0, 200, 255), 1)
        bar = np.full((28, size, 3), 70, np.uint8)               # codigo acima da foto a que pertence
        cv2.putText(bar, item.codigo, (6, 21), cv2.FONT_HERSHEY_SIMPLEX, .65, (255, 255, 255), 1, cv2.LINE_AA)
        return np.vstack([bar, img])

    for base, g in pick.groupby('base', sort=False):
        with ThreadPoolExecutor(6) as ex:
            write_rgb(out / f'recortes_{base}.jpg', _grid(list(ex.map(tile, g.itertuples())), 5))
    pick[['codigo', 'base', 'image_id']].to_csv(out / 'chave.csv', index=False)
    pick[['codigo', 'base']].assign(disco_ok='').to_csv(review, index=False)
    return out


def summarize_review(root, data_root, cfg) -> pd.DataFrame:
    """Taxa de erro do detector por base e por classe, das respostas s/n do humano."""
    folder = _path(root, cfg['cache_novas']) / 'revisao'
    r = pd.read_csv(folder / 'revisao_recortes.csv', dtype=str, keep_default_na=False)
    r['disco_ok'] = r.disco_ok.str.strip().str.lower()
    invalid = r[~r.disco_ok.isin(['s', 'n', ''])]
    if len(invalid):
        raise ValueError('Use so s ou n em disco_ok: ' + ', '.join(invalid.codigo))
    if (r.disco_ok == '').all():
        raise ValueError('Nenhuma resposta em disco_ok; preencha s ou n antes.')
    raw, _ = read_bases(data_root, 'glaucoma', cfg['bases'], cfg.get('exclude_splits'))
    r = r.merge(pd.read_csv(folder / 'chave.csv', dtype=str)[['codigo', 'image_id']], on='codigo')
    r = r.merge(raw[['image_id', 'label']], on='image_id')
    rows = []
    for base, g in r.groupby('base', sort=False):
        for name, p in [('todas', g)] + [('glaucoma' if y else 'nao_glaucoma', q) for y, q in g.groupby('label')]:
            done = p[p.disco_ok != '']
            wrong = int((done.disco_ok == 'n').sum())
            rows.append(dict(base=base, classe=name, revisadas=len(done), sem_resposta=len(p) - len(done), erros=wrong,
                             taxa_erro=wrong / len(done) if len(done) else float('nan')))
    t = pd.DataFrame(rows)
    out = _path(root, cfg['output_root'])
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / 'detector_por_base.csv', index=False)
    return t
