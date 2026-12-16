"""Leitura do REFUGE local (labels.csv harmonizado pela equipe).

Estruturas aceitas: ``images/{train,val,test}/{images,mask}/<nome>`` ou ``images/<nome>``
(pasta unica, mascaras opcionais em ``masks/``); mascara
0 = escavacao, 128 = disco, 255 = fundo. Rotulo de glaucoma clinico.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SPLITS = {'train': 'train', 'val': 'validation', 'validation': 'validation', 'test': 'test'}


def read_refuge(root: Path) -> pd.DataFrame:
    root = Path(root)
    labels = pd.read_csv(root / 'labels.csv')
    rows = []
    for r in labels.itertuples(index=False):
        sub = 'val' if r.orig_split in ('val', 'validation') else r.orig_split
        candidates = [root / 'images' / sub / 'images' / r.orig_name, root / 'images' / r.orig_name]
        if isinstance(getattr(r, 'file', None), str):
            candidates.append(root / r.file)
        image = next((c for c in candidates if c.is_file()), None)
        if image is None:
            raise FileNotFoundError(candidates[0])
        stem = Path(r.orig_name).stem
        masks = [root / 'images' / sub / 'mask' / f'{stem}{ext}' for ext in ('.bmp', '.png')]
        masks += [root / 'masks' / f'{stem}{ext}' for ext in ('.bmp', '.png')]
        mask = next((m for m in masks if m.is_file()), None)
        rows.append(dict(image_id=r.image_id, path=str(image), mask_path=str(mask) if mask else '',
                         split=SPLITS[r.orig_split], glaucoma=int(r.glaucoma), camera=r.camera))
    return pd.DataFrame(rows)


def resplit(frame: pd.DataFrame, fractions=(0.6, 0.2, 0.2), seed: int = 20261215,
            drop_splits=('validation',)) -> pd.DataFrame:
    """Divisao v2: estratificada por camera x glaucoma, para treino ver as duas cameras.

    Por padrao descarta a validacao oficial: o rotulo local dela veio do metadado do SMDG e
    nao bate com as mascaras (AUC da razao escavacao/disco 0,52 na validacao contra 0,94 no
    treino e no teste). Restam 800 imagens com 80 glaucomas.

    A divisao oficial do REFUGE poe so Zeiss no treino e so Canon em validacao e teste;
    com ela o modelo nao generalizou (AUC de validacao ~0,5, relatorios/18).
    """
    rng = np.random.default_rng(int(seed))
    out = frame[~frame['split'].isin(drop_splits)].reset_index(drop=True).copy()
    out['split_original'] = out['split']
    names = ('train', 'validation', 'test')
    for _, idx in out.groupby(['camera', 'glaucoma']).groups.items():
        idx = np.array(sorted(idx))
        rng.shuffle(idx)
        n = len(idx)
        cut1 = int(round(fractions[0] * n))
        cut2 = cut1 + int(round(fractions[1] * n))
        for name, part in zip(names, (idx[:cut1], idx[cut1:cut2], idx[cut2:])):
            out.loc[part, 'split'] = name
    return out


def vertical_cdr(mask: np.ndarray) -> float:
    """Razao vertical escavacao/disco da mascara REFUGE (0 = escavacao, 128 = disco, 255 = fundo)."""
    disc = np.nonzero((mask < 255).any(axis=1))[0]
    cup = np.nonzero((mask < 64).any(axis=1))[0]
    if len(disc) == 0 or len(cup) == 0:
        return 0.0
    return float((cup.max() - cup.min() + 1) / (disc.max() - disc.min() + 1))
