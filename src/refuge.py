"""Leitura do REFUGE local (labels.csv harmonizado pela equipe).

Estrutura esperada: ``images/{train,val,test}/{images,mask}/<nome>``; mascara
0 = escavacao, 128 = disco, 255 = fundo. Rotulo de glaucoma clinico.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

SPLITS = {'train': 'train', 'val': 'validation', 'validation': 'validation', 'test': 'test'}


def read_refuge(root: Path) -> pd.DataFrame:
    root = Path(root)
    labels = pd.read_csv(root / 'labels.csv')
    rows = []
    for r in labels.itertuples(index=False):
        sub = 'val' if r.orig_split in ('val', 'validation') else r.orig_split
        image = root / 'images' / sub / 'images' / r.orig_name
        if not image.is_file():
            raise FileNotFoundError(image)
        stem = Path(r.orig_name).stem
        masks = [root / 'images' / sub / 'mask' / f'{stem}{ext}' for ext in ('.bmp', '.png')]
        mask = next((m for m in masks if m.is_file()), None)
        rows.append(dict(image_id=r.image_id, path=str(image), mask_path=str(mask) if mask else '',
                         split=SPLITS[r.orig_split], glaucoma=int(r.glaucoma), camera=r.camera))
    return pd.DataFrame(rows)
