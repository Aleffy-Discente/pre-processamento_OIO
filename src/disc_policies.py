"""Politicas _DISCO (Etapa A): a vista de glaucoma vira o recorte do disco optico.

| Politica       | Base    | CLAHE no recorte | So recorta se o disco for confiavel |
| COMMON_DISCO   | COMMON  | nao              | nao                                 |
| ALWAYS3_DISCO  | ALWAYS3 | sim              | nao                                 |
| HYBRID_DISCO   | HYBRID  | sim              | sim (senao, vista do HYBRID atual)  |

As vistas de RD e DMRI sao identicas as da politica-base. O recorte sai da imagem
ORIGINAL (resolucao nativa), sem as correcoes fotometricas da etapa comum.
Nao altera os arquivos da impressao digital do estudo v1.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .optic_disc import disc_crop, locate_disc

DISC_POLICIES = {'COMMON_DISCO': ('COMMON', False, False),
                 'ALWAYS3_DISCO': ('ALWAYS3', True, False),
                 'HYBRID_DISCO': ('HYBRID', True, True)}
BASE_POLICIES = ('COMMON', 'HYBRID', 'ALWAYS3')
_ROOT = Path(__file__).resolve().parents[1]


def load_disc_config(root: Path | None = None) -> dict:
    return json.loads(Path(root or _ROOT, 'config/recorte_disco.json').read_text(encoding='utf8'))


def evaluate_disc_policy(rgb, cfg, policy, disc_cfg: dict | None = None):
    """Mesmo formato de ``architecture_compare.evaluate_policy``."""
    from .architecture_compare import evaluate_policy
    if policy in BASE_POLICIES:
        return evaluate_policy(rgb, cfg, policy)
    if policy not in DISC_POLICIES:
        raise ValueError('Politica de recorte desconhecida: ' + str(policy))
    d = disc_cfg or load_disc_config()
    base, use_clahe, only_reliable = DISC_POLICIES[policy]
    start = perf_counter()
    state, outputs, common_ms, _ = evaluate_policy(rgb, cfg, base)
    disc = locate_disc(rgb, cfg, work=int(d['work']), fov_degrees=float(d['fov_degrees']),
                       min_confidence=float(d['min_confidence']))
    new = []
    for o in outputs:
        if o['profile'] != 'glaucoma':
            new.append(o)
            continue
        t = perf_counter()
        if only_reliable and not disc.reliable:
            image, actions = o['image'], tuple(o['specific_actions']) + ('disc_fallback',)
        else:
            image = disc_crop(rgb, disc, dd_factor=float(d['dd_factor']), out=int(d['output_size']),
                              clahe_clip=float(d['clahe_clip']) if use_clahe else None)
            actions = ('disc_crop',) + (('clahe_disc',) if use_clahe else ())
        new.append(dict(o, image=image, specific_actions=actions,
                        branch_ms=(perf_counter() - t) * 1000, disc_confidence=disc.confidence,
                        disc_reliable=disc.reliable))
    return state, new, common_ms, (perf_counter() - start) * 1000


def module_fingerprint(root: Path) -> str:
    h = hashlib.sha256()
    for rel in ('src/disc_policies.py', 'src/optic_disc.py', 'config/recorte_disco.json', 'src/adaptive.py',
                'src/preprocessing.py', 'src/quality.py', 'src/architecture_compare.py',
                'src/gondar_multiclass_train.py'):
        h.update(Path(root, rel).read_bytes().replace(b'\r\n', b'\n'))
    return 'disc_' + h.hexdigest()[:12]


def inspect_crops(root: Path, split: str = 'validation', per_class: int = 12, out: Path | None = None) -> dict:
    """Sem treino: folha de recortes, confianca por classe e por resolucao (vies), tempo."""
    import cv2
    from .data import load_config, read_rgb
    from .gondar_multiclass import load_settings, read_split
    root = Path(root)
    out = Path(out or root / 'results/gondar/recorte_disco_v1/inspecao')
    out.mkdir(parents=True, exist_ok=True)
    cfg, d = load_config(root), load_disc_config(root)
    frame = read_split(root, load_settings(root), check_files=False)
    frame = frame[frame.split == split] if split != 'all' else frame
    rows, tiles = [], []
    for item in frame.sort_values('image_id').itertuples(index=False):
        rgb = read_rgb(root / item.path)
        t = perf_counter()
        disc = locate_disc(rgb, cfg, work=int(d['work']), fov_degrees=float(d['fov_degrees']),
                           min_confidence=float(d['min_confidence']))
        ms = (perf_counter() - t) * 1000
        rows.append(dict(image_id=item.image_id, source_class=item.source_class,
                         resolution=f'{item.width}x{item.height}', confidence=disc.confidence,
                         reliable=disc.reliable, dd_px=disc.dd, ms=ms))
        if sum(1 for r in rows if r['source_class'] == item.source_class) <= per_class:
            tile = disc_crop(rgb, disc, float(d['dd_factor']), 160, float(d['clahe_clip']))
            cv2.putText(tile, f'{item.source_class} {disc.confidence:.1f}', (3, 14), 0, 0.4, (255, 255, 255), 1)
            tiles.append((item.source_class, tile))
    table = pd.DataFrame(rows)
    by_class = table.groupby('source_class').agg(n=('image_id', 'size'), reliable_rate=('reliable', 'mean'),
                                                 confidence_median=('confidence', 'median'),
                                                 dd_px_median=('dd_px', 'median'), ms_median=('ms', 'median')).reset_index()
    by_res = table.groupby(['resolution', 'source_class']).agg(n=('image_id', 'size'),
                                                               reliable_rate=('reliable', 'mean'),
                                                               dd_px_median=('dd_px', 'median')).reset_index()
    table.to_csv(out / 'confianca_por_imagem.csv', index=False)
    by_class.to_csv(out / 'confianca_por_classe.csv', index=False)
    by_res.to_csv(out / 'confianca_por_resolucao.csv', index=False)
    if tiles:
        classes = sorted({c for c, _ in tiles})
        grid_rows = []
        for c in classes:
            ts = [t for k, t in tiles if k == c][:per_class]
            ts += [np.zeros_like(ts[0])] * (per_class - len(ts))
            grid_rows.append(np.hstack(ts))
        cv2.imwrite(str(out / 'folha_recortes.jpg'), cv2.cvtColor(np.vstack(grid_rows), cv2.COLOR_RGB2BGR))
    fmt = lambda df: df.to_string(index=False, float_format=lambda v: f'{v:.2f}')
    (out / 'RELATORIO.md').write_text('\n'.join([
        '# Inspecao do recorte do disco no Gondar (sem treino)', '', f'Particao: {split}. Imagens: {len(table)}.', '',
        '## Confianca por classe de pasta', '', fmt(by_class), '',
        'Se `reliable_rate` difere muito entre classes, a regra do HYBRID_DISCO vira pista da classe.', '',
        '## Por resolucao', '', fmt(by_res), '',
        '`dd_px_median` pequeno (por exemplo < 40 px) indica recorte ampliado de imagem pequena.',
        '`folha_recortes.jpg` (local, nao versionar): confira se o disco esta no centro.']), encoding='utf8')
    return dict(images=len(table), output=str(out))
