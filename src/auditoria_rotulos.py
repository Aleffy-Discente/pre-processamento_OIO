"""Pares de fotos do mesmo olho e concordancia dos rotulos entre elas.

Duas fotos do mesmo olho tem os mesmos vasos. Se os rotulos de muitos desses pares sao
opostos, o rotulo nao corresponde a imagem. O inverso nao vale: nao achar contradicao
nao prova que o rotulo esta certo. O rotulo so e usado na concordancia, nunca na imagem.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from .training_environment import TrainingEnvironmentLog

K = 250
MIN_INLIERS = 20


def eye_features(path):
    """Pontos ORB e descritores (+-1) dos vasos no canal verde. Imagem ilegivel devolve zeros."""
    X = np.zeros((K, 2), np.float32)
    B = np.zeros((K, 256), np.float32)
    data = np.fromfile(str(path), np.uint8)
    im = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if im is None:
        return X, B
    h, w = im.shape[:2]
    s = 512 / max(h, w)
    if s < 1:
        im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    g = cv2.createCLAHE(3, (8, 8)).apply(im[..., 1])
    m = cv2.erode((g > 25).astype(np.uint8), np.ones((41, 41), np.uint8)) * 255  # ignora a borda do campo
    k, d = cv2.ORB_create(K, fastThreshold=5).detectAndCompute(g, m)
    if d is not None:
        n = min(K, len(d))
        X[:n] = np.float32([q.pt for q in k])[:n]
        B[:n] = np.unpackbits(d[:n], axis=1) * 2. - 1
    return X, B


def same_eye_pairs(paths, min_inliers=MIN_INLIERS):
    """DataFrame i, j, inliers: pares de indices de `paths` com os vasos alinhados."""
    import torch
    columns = ['i', 'j', 'inliers']
    if len(paths) < 2:
        return pd.DataFrame(columns=columns)
    cv2.setRNGSeed(0)
    with ThreadPoolExecutor(6) as ex:
        F = list(ex.map(eye_features, paths))
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    X = np.stack([f[0] for f in F])
    D = torch.tensor(np.stack([f[1] for f in F])).to(dev)
    if dev == 'cuda':
        D = D.half()
    P = []
    for i in range(len(F) - 1):
        for a in range(i + 1, len(F), 256):
            S = torch.einsum('kd,nmd->nkm', D[i], D[a:a + 256])  # 256 - 2 * hamming
            v, q = S.max(2)
            r = S.max(1).indices
            ok = (v > 156) & (r.gather(1, q) == torch.arange(K, device=dev)[None])
            for c in torch.nonzero(ok.sum(1) >= 12).flatten().tolist():
                j = a + c
                o = ok[c].cpu().numpy()
                A, inl = cv2.estimateAffinePartial2D(X[i][o], X[j][q[c].cpu().numpy()[o]],
                                                     method=cv2.RANSAC, ransacReprojThreshold=4)
                if inl is None:
                    continue
                z, n = np.hypot(A[0, 0], A[1, 0]), int(inl.sum())
                if n >= min_inliers and .8 < z < 1.25:
                    P.append((i, j, n))
    return pd.DataFrame(P, columns=columns)


def agreement(pairs, labels, cuts=(20, 30, 40)):
    """Por corte de inliers: pares com os dois rotulos em {0, 1}, quantos sao opostos e o acaso 2p(1-p)."""
    y = np.asarray(labels, float)
    known = y[np.isin(y, [0, 1])]
    p = float(known.mean()) if known.size else 0.0
    rows = []
    for cut in cuts:
        z = pairs[pairs.inliers >= cut]
        a, b = y[z.i.to_numpy(int)], y[z.j.to_numpy(int)]
        ok = np.isin(a, [0, 1]) & np.isin(b, [0, 1])
        n, k = int(ok.sum()), int((a[ok] != b[ok]).sum())
        rows.append(dict(corte=cut, n_pares=n, discordantes=k, taxa=k / n if n else np.nan,
                         acaso=2 * p * (1 - p)))
    return pd.DataFrame(rows)


def wilson(k, n, z=1.96):
    """Intervalo de confianca de Wilson para uma proporcao."""
    if not n:
        return 0.0, 1.0
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return float(max(0.0, mid - half)), float(min(1.0, mid + half))


def verdict(discordant, n, chance, min_pairs=5):
    """Compara o IC95% da taxa de rotulos opostos com a metade do esperado ao acaso."""
    if n < min_pairs:
        return 'sem pares suficientes'
    lo, hi = wilson(discordant, n)
    if lo > chance / 2:
        return 'ROTULO NAO CORRESPONDE'
    if hi < chance / 2:
        return 'sem indicio de troca'
    return 'inconclusivo'


def read_base(data_root, base):
    """labels.csv da base, so com as linhas cujo arquivo existe, na ordem do CSV."""
    folder = Path(data_root) / base['pasta']
    L = pd.read_csv(folder / 'labels.csv', low_memory=False)
    L['path'] = [str(folder / str(f)) for f in L.file]
    return L[[os.path.isfile(p) for p in L.path]].reset_index(drop=True)


def base_audit(L, base, cuts, corte_veredito=30, min_pairs=5, finder=same_eye_pairs):
    """Pares (com IDs, particoes e rotulos) e linhas de concordancia de uma base ja lida."""
    pairs = finder(list(L.path))
    y = pd.to_numeric(L[base['rotulo']], errors='coerce').to_numpy(float)
    split = L.orig_split.astype(object).where(L.orig_split.notna(), '').astype(str).to_numpy()
    pid = L.patient_id.astype(object).where(L.patient_id.notna(), '').astype(str).to_numpy()
    ids = L.image_id.astype(str).to_numpy()
    rows = [dict(base=base['nome'], image_id_a=ids[i], image_id_b=ids[j], inliers=int(n),
                 split_a=split[i], split_b=split[j], rotulo_a=y[i], rotulo_b=y[j],
                 mesmo_paciente=(pid[i] == pid[j]) if pid[i] and pid[j] else '')
            for i, j, n in pairs[['i', 'j', 'inliers']].itertuples(index=False)]
    table = pd.DataFrame(rows, columns=['base', 'image_id_a', 'image_id_b', 'inliers', 'split_a', 'split_b',
                                        'rotulo_a', 'rotulo_b', 'mesmo_paciente'])
    groups = [(base['nome'], y, pairs)]
    separate = base.get('particao_separada')
    if separate:
        inside = split == separate
        i, j = pairs.i.to_numpy(int), pairs.j.to_numpy(int)
        groups = [(base['nome'], np.where(inside, np.nan, y), pairs),
                  (f"{base['nome']} ({separate})", np.where(inside, y, np.nan), pairs[inside[i] & inside[j]])]
    summary = []
    for name, labels, subset in groups:
        t = agreement(subset, labels, cuts)
        t.insert(0, 'base', name)
        lo_hi = [wilson(k, n) for k, n in zip(t.discordantes, t.n_pares)]
        t['ic95_inf'] = [v[0] for v in lo_hi]
        t['ic95_sup'] = [v[1] for v in lo_hi]
        t['veredito'] = [verdict(k, n, c, min_pairs) if cut == corte_veredito else ''
                         for cut, k, n, c in zip(t.corte, t.discordantes, t.n_pares, t.acaso)]
        summary.append(t)
    return table, pd.concat(summary, ignore_index=True)


def complete(out):
    return (Path(out) / 'RELATORIO.md').is_file()


def run(data_root, bases, out, cuts=(20, 30, 40), corte_veredito=30, min_pairs=5, limit=0, seed=42,
        finder=same_eye_pairs, overwrite=False):
    """Grava pares_mesmo_olho.csv, concordancia.csv e RELATORIO.md em `out`."""
    out = Path(out)
    if complete(out) and not overwrite:
        raise FileExistsError(f'{out} ja tem uma auditoria completa. Use outra pasta.')
    pairs, summary = [], []
    with TrainingEnvironmentLog(out, label='auditoria_rotulos'):
        for base in bases:
            L = read_base(data_root, base)
            if limit and len(L) > limit:
                L = L.sample(limit, random_state=seed).sort_index().reset_index(drop=True)
            p, s = base_audit(L, base, cuts, corte_veredito, min_pairs, finder)
            pairs.append(p)
            summary.append(s)
            print(f"{base['nome']}: {len(L)} imagens, {len(p)} pares", flush=True)
        pairs = pd.concat(pairs, ignore_index=True)
        summary = pd.concat(summary, ignore_index=True)
        out.mkdir(parents=True, exist_ok=True)
        pairs.to_csv(out / 'pares_mesmo_olho.csv', index=False)
        summary.to_csv(out / 'concordancia.csv', index=False)
        lines = ['# Auditoria de rotulos por pares do mesmo olho', '',
                 'Gerado por `src/auditoria_rotulos.py`. Vereditos no corte de inliers '
                 f'{corte_veredito}: IC95% da taxa de rotulos opostos contra a metade do acaso.', '',
                 'Nao achar contradicao NAO prova que o rotulo esta certo. Em RD e DMRI a doenca pode '
                 'mudar entre exames do mesmo olho.', '', '```',
                 summary.to_string(index=False, float_format=lambda v: f'{v:.3f}'), '```', '']
        (out / 'RELATORIO.md').write_text('\n'.join(lines), encoding='utf-8')
    return pairs, summary
