"""Avalia o localizador de disco contra as mascaras do REFUGE (Experimento 1 da equipe).

Acerto = centro predito a menos de 0,5 diametro de disco (DD) do centro da mascara.
"""
from __future__ import annotations

from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

from .data import read_rgb
from .optic_disc import locate_disc


def disc_from_mask(mask: np.ndarray):
    """Centro e diametro vertical do disco (pixels < 255)."""
    ys, xs = np.nonzero(mask < 255)
    if len(xs) == 0:
        return float('nan'), float('nan'), float('nan')
    return float(xs.mean()), float(ys.mean()), float(ys.max() - ys.min() + 1)


def evaluate_detector(frame: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    rows = []
    for r in frame.itertuples(index=False):
        mask = cv2.imread(r.mask_path, cv2.IMREAD_GRAYSCALE) if r.mask_path else None
        if mask is None:
            continue
        gx, gy, gdd = disc_from_mask(mask)
        rgb = read_rgb(r.path)
        t = perf_counter()
        d = locate_disc(rgb, cfg)
        ms = (perf_counter() - t) * 1000
        dist = float(np.hypot(d.cx - gx, d.cy - gy) / gdd) if gdd > 0 else float('nan')
        rows.append(dict(image_id=r.image_id, split=r.split, camera=r.camera, glaucoma=r.glaucoma,
                         pred_cx=d.cx, pred_cy=d.cy, pred_dd=d.dd, true_cx=gx, true_cy=gy, true_dd=gdd,
                         dist_dd=dist, hit=bool(dist < 0.5), radius_error_rel=float((d.dd - gdd) / gdd),
                         confidence=d.confidence, reliable=d.reliable, ms=ms))
    return pd.DataFrame(rows)


def summarize(result: pd.DataFrame) -> pd.DataFrame:
    def agg(g):
        rel = g[g.reliable]
        return pd.Series(dict(n=len(g), hit_rate=g.hit.mean(), median_dist_dd=g.dist_dd.median(),
                              reliable_rate=g.reliable.mean(),
                              hit_rate_reliable=rel.hit.mean() if len(rel) else float('nan'),
                              hit_rate_unreliable=g[~g.reliable].hit.mean() if (~g.reliable).any() else float('nan'),
                              median_radius_error_rel=g.radius_error_rel.median(), median_ms=g.ms.median()))
    parts = [result.assign(group='todas')]
    parts += [result.assign(group='split=' + result.split), result.assign(group='camera=' + result.camera),
              result.assign(group='glaucoma=' + result.glaucoma.astype(str))]
    return pd.concat(parts).groupby('group').apply(agg, include_groups=False).reset_index()


def confidence_thresholds(result: pd.DataFrame, thresholds=(2.5, 3.0, 3.5, 3.8, 4.0, 4.5),
                          splits=('train', 'validation')) -> pd.DataFrame:
    """Calibra a trava de confianca SO com treino e validacao: quanto cada limiar bloqueia
    e quantos erros do detector ele pega. O teste nao entra."""
    r = result[result.split.isin(splits)]
    rows = []
    for t in thresholds:
        blocked = r.confidence < t
        rows.append(dict(threshold=t, n=len(r), blocked_rate=float(blocked.mean()) if len(r) else float('nan'),
                         misses=int((~r.hit).sum()), misses_blocked=int((blocked & ~r.hit).sum()),
                         hit_rate_kept=float(r[~blocked].hit.mean()) if (~blocked).any() else float('nan')))
    return pd.DataFrame(rows)


def worst_cases_sheet(frame: pd.DataFrame, result: pd.DataFrame, out: Path, n: int = 12):
    """Folha com os piores casos: verde = mascara, vermelho = predito. Fica local (imagem clinica)."""
    from .data import read_rgb
    tiles = []
    paths = frame.set_index('image_id').path
    for r in result.sort_values('dist_dd', ascending=False).head(n).itertuples(index=False):
        img = read_rgb(paths[r.image_id])
        s = 300 / max(img.shape[:2])
        small = cv2.resize(img, (round(img.shape[1] * s), round(img.shape[0] * s)))
        tile = np.zeros((300, 300, 3), np.uint8)
        tile[:small.shape[0], :small.shape[1]] = small
        cv2.circle(tile, (int(r.true_cx * s), int(r.true_cy * s)), max(2, int(r.true_dd * s / 2)), (0, 255, 0), 2)
        cv2.circle(tile, (int(r.pred_cx * s), int(r.pred_cy * s)), max(2, int(r.pred_dd * s / 2)), (255, 0, 0), 2)
        cv2.putText(tile, f'{r.dist_dd:.2f} DD c={r.confidence:.1f}', (4, 16), 0, 0.45, (255, 255, 255), 1)
        tiles.append(tile)
    if tiles:
        while len(tiles) % 4:
            tiles.append(np.zeros_like(tiles[0]))
        grid = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])
        cv2.imwrite(str(out), cv2.cvtColor(grid, cv2.COLOR_RGB2BGR))


def run(root: Path, refuge_root: Path, out: Path, max_images: int = 0):
    from .data import load_config
    from .refuge import read_refuge
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    frame = read_refuge(refuge_root)
    if max_images:
        frame = frame.groupby('split', group_keys=False).head(max(1, max_images // 3))
    result = evaluate_detector(frame, load_config(root))
    summary = summarize(result)
    result.to_csv(out / 'por_imagem.csv', index=False)
    summary.to_csv(out / 'resumo.csv', index=False)
    thresholds = confidence_thresholds(result)
    thresholds.to_csv(out / 'limiares_confianca.csv', index=False)
    worst_cases_sheet(frame, result, out / 'piores_casos.jpg')
    fmt = summary.to_string(index=False, float_format=lambda v: f'{v:.3f}')
    (out / 'RELATORIO.md').write_text('\n'.join([
        '# Detector de disco no REFUGE', '',
        'Acerto = centro a menos de 0,5 DD do centro da mascara (criterio do Experimento 1).',
        '`reliable` = confianca >= 2,5 e campo confiavel. `hit_rate_reliable` mostra se a trava separa bem os erros.',
        '', fmt, '', '## Calibracao da trava de confianca (so treino e validacao)', '',
        thresholds.to_string(index=False, float_format=lambda v: f'{v:.3f}'), '',
        'Escolha o menor limiar que bloqueia quase todos os erros sem bloquear imagens demais; registre em D11.',
        '', '`piores_casos.jpg` (local, nao versionar): verde = mascara, vermelho = predito.']),
        encoding='utf8')
    return summary
