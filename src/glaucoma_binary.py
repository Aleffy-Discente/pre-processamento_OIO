"""Etapa B: classificador binario glaucoma x normal, imagem inteira x recorte do disco.

O limiar e escolhido SO na validacao, como o maior limiar que atinge a sensibilidade
alvo. O teste e usado uma vez para relatar sensibilidade, especificidade, falsos
negativos (glaucoma chamado de normal) e falsos alarmes, com IC95% por bootstrap.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def choose_threshold_for_sensitivity(y, score, target: float) -> dict:
    """Maior limiar (positivo se score >= limiar) com sensibilidade >= alvo na validacao."""
    y = np.asarray(y).astype(int)
    score = np.asarray(score, float)
    pos = np.sort(score[y == 1])[::-1]
    if len(pos) == 0:
        return dict(threshold=float(score.min()) if len(score) else 0.0, val_sensitivity=float('nan'),
                    val_specificity=float('nan'), target_reached=False)
    k = min(len(pos), max(1, math.ceil(target * len(pos) - 1e-9)))
    thr = float(pos[k - 1])
    pred = score >= thr
    neg = y == 0
    return dict(threshold=thr, val_sensitivity=float(pred[y == 1].mean()),
                val_specificity=float((~pred[neg]).mean()) if neg.any() else float('nan'),
                target_reached=bool(pred[y == 1].mean() >= target - 1e-9))


def _sens_spec(y, pred):
    p, n = y == 1, y == 0
    return (float(pred[p].mean()) if p.any() else float('nan'),
            float((~pred[n]).mean()) if n.any() else float('nan'))


def operating_points(val: pd.DataFrame, test: pd.DataFrame, targets, repeats: int = 1000,
                     seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    yt, st = test.truth.to_numpy(int), test.score.to_numpy(float)
    ip, ineg = np.where(yt == 1)[0], np.where(yt == 0)[0]
    rows = []
    for target in targets:
        c = choose_threshold_for_sensitivity(val.truth, val.score, target)
        pred = st >= c['threshold']
        sens, spec = _sens_spec(yt, pred)
        bs, bp = [], []
        for _ in range(int(repeats)):
            idx = np.r_[rng.choice(ip, len(ip)) if len(ip) else ip, rng.choice(ineg, len(ineg)) if len(ineg) else ineg]
            s, p = _sens_spec(yt[idx], pred[idx])
            bs.append(s)
            bp.append(p)
        q = lambda v: np.nanquantile(v, [0.025, 0.975]) if np.isfinite(v).any() else (np.nan, np.nan)
        (sl, sh), (pl, ph) = q(np.array(bs)), q(np.array(bp))
        rows.append(dict(target=target, threshold=c['threshold'], target_reached_val=c['target_reached'],
                         val_sens=c['val_sensitivity'], val_spec=c['val_specificity'],
                         test_sens=sens, test_sens_ci_low=sl, test_sens_ci_high=sh,
                         test_spec=spec, test_spec_ci_low=pl, test_spec_ci_high=ph,
                         fn=int(((yt == 1) & ~pred).sum()), fp=int(((yt == 0) & pred).sum()),
                         n_pos=int((yt == 1).sum()), n_neg=int((yt == 0).sum())))
    return pd.DataFrame(rows)


def auc(y, score) -> float:
    y = np.asarray(y).astype(int)
    s = np.asarray(score, float)
    pos, neg = s[y == 1], s[y == 0]
    if not len(pos) or not len(neg):
        return float('nan')
    ranks = pd.Series(np.r_[pos, neg]).rank().to_numpy()
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


MASK_POLICY = 'DISCO_MASCARA'   # recorte com o disco da mascara do especialista (teto do detector)
CDR_POLICY = 'VCDR_MASCARA'     # razao vertical escavacao/disco da mascara, sem treino


def render_view(rgb, cfg, policy: str, size: int, disc=None, profile: str = 'glaucoma') -> np.ndarray:
    """Vista de glaucoma da politica: COMMON = imagem inteira; *_DISCO = recorte do disco detectado;
    DISCO_MASCARA = recorte centrado no disco dado (da mascara), mesmos parametros do recorte."""
    if policy == MASK_POLICY:
        if disc is None:
            raise ValueError('DISCO_MASCARA precisa do disco da mascara')
        from .disc_policies import load_disc_config
        from .optic_disc import disc_crop
        dc = load_disc_config()
        img = disc_crop(rgb, disc, float(dc['dd_factor']), int(dc['output_size']), float(dc['clahe_clip']))
    else:
        from .disc_policies import evaluate_disc_policy
        _, outputs, _, _ = evaluate_disc_policy(rgb, cfg, policy)
        img = next(o['image'] for o in outputs if o['profile'] == profile)
    interp = cv2.INTER_AREA if max(img.shape[:2]) > size else cv2.INTER_LINEAR
    return np.ascontiguousarray(cv2.resize(img, (size, size), interpolation=interp)).astype(np.uint8)


def mask_disc(mask_path: str):
    """Disco (centro e raio) da mascara do especialista."""
    from .optic_disc import Disc
    m = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if m is None:
        raise FileNotFoundError(mask_path)
    ys, xs = np.nonzero(m < 255)
    return Disc(float(xs.mean()), float(ys.mean()), float(ys.max() - ys.min() + 1) / 2, float('inf'), True)


def cdr_predictions(frame: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Linha de base sem treino: score = razao vertical escavacao/disco da mascara."""
    from .refuge import vertical_cdr
    part = frame[frame.split.isin(['validation', 'test'])]
    scores = [vertical_cdr(cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)) for p in part.mask_path]
    return pd.DataFrame(dict(image_id=part.image_id.values, split=part.split.values,
                             truth=part.glaucoma.astype(int).values, score=scores, seed=seed, policy=CDR_POLICY))


def create_model(seed: int, pretrained: str):
    import torch
    from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
    torch.manual_seed(int(seed))
    net = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained == 'imagenet' else None)
    net.classifier[-1] = torch.nn.Linear(net.classifier[-1].in_features, 1)
    return net


def _views(root, cfg, frame, policy, size, cache_dir, profile='glaucoma'):
    from .data import read_rgb
    name = policy if profile == 'glaucoma' else f'{policy}_{profile}'
    cache = Path(cache_dir) / name / str(size)
    cache.mkdir(parents=True, exist_ok=True)
    out = {}
    for r in frame.itertuples(index=False):
        f = cache / f'{r.image_id}.png'
        if f.is_file():
            out[r.image_id] = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2RGB)
        else:
            extra = dict(disc=mask_disc(r.mask_path)) if policy == MASK_POLICY else {}
            if profile != 'glaucoma':
                extra['profile'] = profile
            v = render_view(read_rgb(r.path), cfg, policy, size, **extra)
            cv2.imwrite(str(f), cv2.cvtColor(v, cv2.COLOR_RGB2BGR))
            out[r.image_id] = v
    return out


def train_binary(root, cfg_bin: dict, policy: str, seed: int, frame: pd.DataFrame) -> pd.DataFrame:
    """Treina e devolve previsoes (validacao e teste) com score = P(glaucoma)."""
    import torch
    from .data import load_config
    root = Path(root)
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    cache_dir = Path(cfg_bin['cache_dir'])
    cache_dir = cache_dir if cache_dir.is_absolute() else root / cache_dir
    label = cfg_bin.get('label_column', 'glaucoma')
    views = _views(root, load_config(root), frame, policy, int(cfg_bin['input_size']), cache_dir,
                   cfg_bin.get('profile', 'glaucoma'))

    def loader(part, shuffle):
        x = np.stack([views[i] for i in part.image_id]).astype(np.float32) / 255
        x = torch.from_numpy(((x - MEAN) / STD).transpose(0, 3, 1, 2).copy())
        y = torch.tensor(part[label].to_numpy(np.float32)).view(-1, 1)
        ds = torch.utils.data.TensorDataset(x, y)
        return torch.utils.data.DataLoader(ds, batch_size=int(cfg_bin['batch_size']), shuffle=shuffle,
                                           generator=torch.Generator().manual_seed(seed))

    parts = {s: frame[frame.split == s].reset_index(drop=True) for s in ('train', 'validation', 'test')}
    loaders = {s: loader(p, s == 'train') for s, p in parts.items()}
    tr = parts['train'][label]
    pos_weight = torch.tensor([(tr == 0).sum() / max(1, (tr == 1).sum())], dtype=torch.float32, device=device)
    model = create_model(seed, cfg_bin['pretrained']).to(device)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg_bin['learning_rate']),
                            weight_decay=float(cfg_bin['weight_decay']))

    def infer(dl):
        model.eval()
        scores, total = [], 0.0
        with torch.no_grad():
            for x, y in dl:
                logits = model(x.to(device))
                total += float(loss_fn(logits, y.to(device)).item()) * len(y)
                scores.append(torch.sigmoid(logits).cpu().numpy().ravel())
        return np.concatenate(scores) if scores else np.array([]), total / max(1, len(dl.dataset))

    best, best_state, bad = float('inf'), None, 0
    for _ in range(int(cfg_bin['epochs'])):
        model.train()
        for x, y in loaders['train']:
            opt.zero_grad(set_to_none=True)
            loss_fn(model(x.to(device)), y.to(device)).backward()
            opt.step()
        _, val_loss = infer(loaders['validation'])
        if val_loss < best - 1e-6:
            best, bad = val_loss, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= int(cfg_bin['patience']):
                break
    model.load_state_dict(best_state)
    rows = []
    for split in ('validation', 'test'):
        scores, _ = infer(loaders[split])
        p = parts[split]
        rows.append(pd.DataFrame(dict(image_id=p.image_id, split=split, truth=p[label].astype(int),
                                      score=scores, seed=seed, policy=policy)))
    return pd.concat(rows, ignore_index=True)


def usable_policies(policies, frame: pd.DataFrame) -> list:
    """Tira as politicas que dependem das mascaras quando a base nao as tem."""
    has_masks = bool((frame['mask_path'].astype(str) != '').all())
    keep = [p for p in policies if has_masks or p not in (MASK_POLICY, CDR_POLICY)]
    if len(keep) < len(policies):
        print('Sem mascaras: ignorando ' + ', '.join(p for p in policies if p not in keep), flush=True)
    return keep


def run_study(root, cfg_bin: dict, frame: pd.DataFrame, policies=None, seeds=None) -> Path:
    from .training_environment import TrainingEnvironmentLog
    root = Path(root)
    out = Path(cfg_bin['output_root'])
    out = out if out.is_absolute() else root / out
    out.mkdir(parents=True, exist_ok=True)
    policies = usable_policies(list(policies or cfg_bin['policies']), frame)
    seeds = [int(s) for s in (seeds or cfg_bin['seeds'])]
    preds = []
    with TrainingEnvironmentLog(out, label='glaucoma_binario', seeds=seeds, policies=policies):
        for seed in seeds:
            for policy in policies:
                f = out / f'seed_{seed}' / policy / 'predictions.csv'
                if f.is_file():
                    preds.append(pd.read_csv(f, dtype={'image_id': str}))
                    continue
                if policy == CDR_POLICY:
                    p = cdr_predictions(frame, seed)
                else:
                    print(f'Treinando {policy} seed={seed}', flush=True)
                    p = train_binary(root, cfg_bin, policy, seed, frame)
                f.parent.mkdir(parents=True, exist_ok=True)
                p.to_csv(f, index=False)
                preds.append(p)
    preds = pd.concat(preds, ignore_index=True)
    preds.to_csv(out / 'all_predictions.csv', index=False)
    tables = []
    for (seed, policy), g in preds.groupby(['seed', 'policy']):
        t = operating_points(g[g.split == 'validation'], g[g.split == 'test'], cfg_bin['sensitivity_targets'],
                             int(cfg_bin['bootstrap_repeats']), int(cfg_bin['bootstrap_seed']) + int(seed))
        t.insert(0, 'policy', policy)
        t.insert(0, 'seed', seed)
        t['test_auc'] = auc(g[g.split == 'test'].truth, g[g.split == 'test'].score)
        tables.append(t)
    table = pd.concat(tables, ignore_index=True)
    table.to_csv(out / 'pontos_de_operacao.csv', index=False)
    mean = (table.groupby(['policy', 'target'])
            .agg(test_sens=('test_sens', 'mean'), test_spec=('test_spec', 'mean'), fn=('fn', 'mean'),
                 fp=('fp', 'mean'), test_auc=('test_auc', 'mean'), n_seeds=('seed', 'nunique')).reset_index())
    mean.to_csv(out / 'pontos_de_operacao_media.csv', index=False)
    n_pos = int(table.n_pos.iloc[0]); n_neg = int(table.n_neg.iloc[0])
    fmt = lambda df: df.to_string(index=False, float_format=lambda v: f'{v:.3f}')
    primary = table[table.target == float(cfg_bin['primary_target'])]
    (out / 'RELATORIO.md').write_text('\n'.join([
        '# Glaucoma x normal: imagem inteira x recorte do disco', '',
        f'Teste: {n_pos} glaucomas e {n_neg} normais. Limiar escolhido SO na validacao.',
        f'Com {n_pos} positivos, cada falso negativo muda a sensibilidade em {100 / max(1, n_pos):.1f} pontos.', '',
        '## Media das sementes por ponto de operacao', '', fmt(mean), '',
        f'## Alvo principal ({cfg_bin["primary_target"]}) por semente', '',
        fmt(primary[['seed', 'policy', 'threshold', 'test_sens', 'test_sens_ci_low', 'test_sens_ci_high',
                     'test_spec', 'fn', 'fp', 'test_auc']]), '',
        '`fn` = glaucoma chamado de normal (o erro que nao pode acontecer). `fp` = normal encaminhado.',
        'Se o alvo foi atingido na validacao mas nao no teste, o limiar nao generalizou: relate isso.']),
        encoding='utf8')
    return out
