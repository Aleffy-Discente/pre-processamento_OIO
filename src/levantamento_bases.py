"""Levantamento das bases: integridade, coerencia do labels.csv, qualidade, duplicatas e folhas de revisao.

Nada aqui altera os arquivos das bases. As medicoes de imagem nao recebem o rotulo. As listas
de suspeitas sao para revisao humana: estar numa lista nao significa que a imagem e ruim.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageFile

from .data import read_rgb
from .gondar_followup import phash_and_dhash
from .leakage_audit import clusters
from .quality import degrade, prepare, quality
from .training_environment import TrainingEnvironmentLog

# motivo: (metrica, quanto menor pior)
MOTIVOS = {'borrada': ('nitidez', True), 'escura': ('p50', True), 'clara': ('p50', False),
           'baixo_contraste': ('contrast', True), 'iluminacao_irregular': ('shade', False),
           'reflexo': ('white_fraction', False)}
DEFEITOS = {'blur': 'nitidez', 'dark': 'p50', 'contrast': 'contrast'}
FORMATOS = {'.jpg': 'JPEG', '.jpeg': 'JPEG', '.png': 'PNG', '.bmp': 'BMP', '.tif': 'TIFF', '.tiff': 'TIFF'}
METRICAS = ['nitidez', 'laplacian', 'p50', 'contrast', 'shade', 'white_fraction']


# ---------- integridade e medicoes por imagem ----------

def check_file(path):
    """Leitura estrita: um JPEG truncado, que o OpenCV aceita, aqui e erro."""
    path = Path(path)
    row = dict(existe=path.is_file(), legivel=False, erro='', sha256='', bytes=0, largura=0, altura=0,
               canais=0, formato='', extensao_errada=False)
    if not row['existe']:
        row['erro'] = 'arquivo ausente'
        return row
    data = path.read_bytes()
    row.update(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    previous = ImageFile.LOAD_TRUNCATED_IMAGES
    ImageFile.LOAD_TRUNCATED_IMAGES = False
    try:
        with Image.open(io.BytesIO(data)) as im:
            row['formato'] = im.format or ''
            im.load()
            row.update(largura=im.width, altura=im.height, canais=len(im.getbands()), legivel=True)
    except Exception as exc:  # o erro e o proprio resultado da checagem
        row['erro'] = f'{type(exc).__name__}: {str(exc)[:120]}'
    finally:
        ImageFile.LOAD_TRUNCATED_IMAGES = previous
    expected = FORMATOS.get(path.suffix.lower())
    row['extensao_errada'] = bool(row['formato'] and expected and row['formato'] != expected)
    return row


def metrics_of(image, mask, cfg):
    q = quality(image, mask, cfg)
    q['nitidez'] = q['laplacian'] / max(q['contrast'], 1.0) ** 2
    return q


def measure(path, cfg):
    """Integridade, qualidade a 512 px e hashes visuais de uma imagem. Nao recebe rotulo."""
    row = check_file(path)
    if not row['existe']:
        return row
    try:
        image, mask, info = prepare(read_rgb(path), cfg)
        row.update(metrics_of(image, mask, cfg), campo_confiavel=info['fov_reliable'])
        p, d = phash_and_dhash(Path(path))
        row.update(phash=f'{p:016x}', dhash=f'{d:016x}')
    except Exception as exc:
        row['erro'] = row['erro'] or f'{type(exc).__name__}: {str(exc)[:120]}'
    return row


# ---------- coerencia do labels.csv ----------

def coherence(labels, folder, base):
    """Contradicoes no labels.csv completo de uma base. Uma linha por verificacao."""
    L, folder = labels.reset_index(drop=True), Path(folder)
    ids = L.image_id.astype(str)
    out = []

    def add(check, mask=None, examples=None):
        examples = list(ids[mask]) if examples is None else list(examples)
        out.append(dict(base=base, verificacao=check, n=len(examples), exemplos=' '.join(examples[:5])))

    add('linha_sem_arquivo', ~L.file.map(lambda f: (folder / str(f)).is_file()).astype(bool))
    listed = {os.path.basename(str(f)) for f in L.file}
    images = folder / 'images'
    add('arquivo_sem_linha', examples=sorted(p.name for p in images.iterdir() if p.name not in listed)
        if images.is_dir() else [])
    add('image_id_repetido', ids.duplicated(keep=False))
    num = {c: pd.to_numeric(L[c], errors='coerce') for c in
           ('dr_grade', 'rdr', 'dme', 'gradable', 'glaucoma', 'amd') if c in L}
    domains = dict(dr_grade=[0, 1, 2, 3, 4], rdr=[-1, 0, 1], dme=[-1, 0, 1], gradable=[0, 1],
                   glaucoma=[-1, 0, 1], amd=[-1, 0, 1])
    for column, values in num.items():
        filled = L[column].notna()
        add(f'valor_invalido_{column}', filled & ~values.isin(domains[column]))
    if 'dr_grade' in num and 'rdr' in num:
        both = num['dr_grade'].isin([0, 1, 2, 3, 4]) & num['rdr'].isin([0, 1])
        add('rdr_contradiz_dr_grade', both & (num['rdr'] != (num['dr_grade'] >= 2).astype(float)))
    if 'gradable' in num:
        any_label = pd.Series(False, index=L.index)
        for column in ('dr_grade', 'rdr', 'dme', 'glaucoma', 'amd'):
            if column in num:
                any_label |= num[column].notna()
        add('nao_graduavel_com_rotulo', (num['gradable'] == 0) & any_label)
    if 'patient_id' in L and 'orig_split' in L:
        known = L[L.patient_id.notna() & L.orig_split.notna()]
        parts = known.groupby('patient_id').orig_split.nunique()
        add('paciente_em_mais_de_uma_particao', examples=[str(p) for p in parts[parts > 1].index])
    return pd.DataFrame(out)


def label_counts(labels, base):
    L = labels
    split = L.orig_split.astype(object).where(L.orig_split.notna(), '-') if 'orig_split' in L else '-'
    rows = []
    for task in ('dr_grade', 'rdr', 'dme', 'glaucoma', 'amd'):
        if task not in L or L[task].isna().all():
            continue
        value = L[task].astype(object).where(L[task].notna(), 'vazio')
        for (part, v), n in pd.DataFrame(dict(p=split, v=value.astype(str))).groupby(['p', 'v']).size().items():
            rows.append(dict(base=base, tarefa=task, particao=part, valor=v, n=int(n)))
    return pd.DataFrame(rows, columns=['base', 'tarefa', 'particao', 'valor', 'n'])


# ---------- suspeitas de qualidade ----------

def worst(frame, n=24, severe_p50=30):
    """Piores n por base e motivo, ordenadas pelo percentil dentro de cada base e resolucao."""
    ok = frame[frame.nitidez.notna()].copy()
    ok['resolucao'] = ok.largura.astype(int).astype(str) + 'x' + ok.altura.astype(int).astype(str)
    rows = []

    def add(part, reason, column):
        rows.extend(dict(base=r.base, image_id=r.image_id, motivo=reason, valor=float(getattr(r, column)),
                         resolucao=r.resolucao) for r in part.itertuples(index=False))

    for reason, (column, low_is_bad) in MOTIVOS.items():
        group = ok.groupby(['base', 'resolucao'])[column]
        pct = (group.rank(ascending=low_is_bad) - .5) / group.transform('size')
        ranked = ok.assign(_pct=pct, _v=ok[column] if low_is_bad else -ok[column])
        if reason == 'reflexo':
            ranked = ranked[ranked[column] > 0]
        add(ranked.sort_values(['base', '_pct', '_v', 'image_id']).groupby('base').head(n), reason, column)
    add(ok[ok.campo_confiavel.astype(str) == 'False'], 'campo_incerto', 'p50')
    add(ok[ok.p50 < severe_p50], 'muito_escura', 'p50')
    return pd.DataFrame(rows, columns=['base', 'image_id', 'motivo', 'valor', 'resolucao'])


def by_label(frame, suspects):
    """Medianas e fracao de imagens suspeitas por classe do rotulo da base."""
    f = frame[frame.nitidez.notna()].copy()
    flagged = set(zip(suspects.base, suspects.image_id))
    f['suspeita'] = [(b, i) in flagged for b, i in zip(f.base, f.image_id)]
    f['rotulo'] = f.rotulo.astype(object).where(f.rotulo.notna(), 'vazio').astype(str)
    rows = []
    for (base, label), g in f.groupby(['base', 'rotulo']):
        rows.append(dict(base=base, rotulo=label, n=len(g), fracao_suspeita=float(g.suspeita.mean()),
                         **{f'mediana_{m}': float(g[m].median()) for m in METRICAS}))
    return pd.DataFrame(rows)


def auc_lower(degraded, original):
    """Probabilidade de a degradada ter valor menor que a original (empate vale 0,5)."""
    a, b = np.asarray(degraded, float), np.asarray(original, float)
    return float(((a[:, None] < b[None, :]) + .5 * (a[:, None] == b[None, :])).mean())


def sensitivity(samples, cfg, seed=42):
    """`samples`: {base: [caminhos]}. A metrica separa a imagem original da degradada?"""
    rows = []
    for base, paths in samples.items():
        prepared = [prepare(read_rgb(p), cfg)[:2] for p in paths]
        original = [metrics_of(im, m, cfg) for im, m in prepared]
        for kind, column in DEFEITOS.items():
            for level in (1, 2, 3):
                bad = [metrics_of(degrade(im, m, kind, level, seed), m, cfg) for im, m in prepared]
                rows.append(dict(base=base, defeito=kind, nivel=level, metrica=column, n=len(paths),
                                 auc=auc_lower([q[column] for q in bad], [q[column] for q in original])))
    return pd.DataFrame(rows)


# ---------- duplicatas ----------

def duplicates(frame, max_p=2, max_d=4):
    """Copias exatas (SHA-256) e quase identicas (pHash e dHash), dentro e entre as bases."""
    columns = ['grupo', 'base_a', 'image_id_a', 'base_b', 'image_id_b', 'exata', 'p_distance', 'd_distance',
               'split_a', 'split_b', 'rotulo_a', 'rotulo_b', 'rotulos_opostos', 'particoes_diferentes']
    f = frame[frame.phash.notna()].reset_index(drop=True)
    p = np.array([int(v, 16) for v in f.phash], np.uint64)
    d = np.array([int(v, 16) for v in f.dhash], np.uint64)
    sha = f.sha256.to_numpy(str)
    rows = []
    for i in range(len(f) - 1):
        hp = np.bitwise_count(p[i + 1:] ^ p[i])
        hd = np.bitwise_count(d[i + 1:] ^ d[i])
        exact = sha[i + 1:] == sha[i]
        for k in np.flatnonzero(exact | ((hp <= max_p) & (hd <= max_d))):
            a, b = f.iloc[i], f.iloc[i + 1 + k]
            labels = (a.rotulo, b.rotulo)
            opposite = a.tarefa == b.tarefa and all(v in (0, 1) for v in labels) and labels[0] != labels[1]
            rows.append(dict(base_a=a.base, image_id_a=a.image_id, base_b=b.base, image_id_b=b.image_id,
                             exata=bool(exact[k]), p_distance=int(hp[k]), d_distance=int(hd[k]),
                             split_a=a.particao, split_b=b.particao, rotulo_a=a.rotulo, rotulo_b=b.rotulo,
                             rotulos_opostos=bool(opposite),
                             particoes_diferentes=bool(a.base == b.base and a.particao != b.particao)))
    out = pd.DataFrame(rows, columns=columns[1:])
    keys = pd.DataFrame(dict(image_id_a=out.base_a + '|' + out.image_id_a,
                             image_id_b=out.base_b + '|' + out.image_id_b))
    group = clusters(keys) if len(out) else {}
    out.insert(0, 'grupo', keys.image_id_a.map(group) if len(out) else [])
    return out[columns]


# ---------- folhas de revisao (contem retinografias: so em data/processed) ----------

def _tile(path, caption, size=320):
    tile = np.zeros((size + 24, size, 3), np.uint8)
    try:
        image = read_rgb(path)
        s = size / max(image.shape[:2])
        image = cv2.resize(image, (max(1, round(image.shape[1] * s)), max(1, round(image.shape[0] * s))),
                           interpolation=cv2.INTER_AREA)
        y, x = (size - image.shape[0]) // 2, (size - image.shape[1]) // 2
        tile[y:y + image.shape[0], x:x + image.shape[1]] = image
    except (OSError, ValueError):
        cv2.putText(tile, 'ILEGIVEL', (size // 4, size // 2), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
    cv2.putText(tile, caption, (4, size + 16), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1, cv2.LINE_AA)
    return tile


def sheet(items, path, columns=4):
    """`items`: [(caminho, legenda)]. A legenda nunca traz o rotulo."""
    if not items:
        return False
    with ThreadPoolExecutor(6) as ex:
        tiles = list(ex.map(lambda it: _tile(*it), items))
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % columns)
    grid = np.vstack([np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(grid).save(path, quality=90)
    return True


def write_sheets(images, suspects, pairs, private, n=24, cut=30, max_pairs=12):
    """Uma folha por base e motivo e uma por base com os pares de rotulos opostos."""
    folder = Path(private) / 'folhas'
    path_of = {(r.base, r.image_id): r.caminho for r in images.itertuples(index=False)}
    made = []
    for (base, reason), g in suspects.groupby(['base', 'motivo']):
        items = [(path_of[(base, r.image_id)], f'{r.image_id}  {r.valor:.4g}') for r in g.head(n).itertuples()]
        if sheet(items, folder / f'{base}_{reason}.jpg'):
            made.append(f'{base}_{reason}.jpg')
    opposite = pairs[(pairs.inliers >= cut) & pairs.rotulo_a.isin([0, 1]) & pairs.rotulo_b.isin([0, 1])
                     & (pairs.rotulo_a != pairs.rotulo_b)]
    for base, g in opposite.groupby('base'):
        items = []
        for r in g.sort_values('inliers', ascending=False).head(max_pairs).itertuples():
            for image_id in (r.image_id_a, r.image_id_b):
                if (base, image_id) in path_of:
                    items.append((path_of[(base, image_id)], f'{image_id}  pontos={r.inliers}'))
        if sheet(items, folder / f'{base}_pares_opostos.jpg'):
            made.append(f'{base}_pares_opostos.jpg')
    return made


def write_review(suspects, private):
    """Grava revisao.csv. Se ja houver veredito preenchido, nao sobrescreve e devolve False."""
    path = Path(private) / 'revisao.csv'
    if path.is_file():
        old = pd.read_csv(path, dtype=str, keep_default_na=False)
        if (old.veredito.str.strip() != '').any():
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    review = suspects[['base', 'image_id', 'motivo', 'valor']].assign(veredito='', observacao='')
    review.to_csv(path, index=False)
    return True


# ---------- execucao ----------

def measure_base(data_root, base, cfg_quality, private, limit=0, seed=42):
    """Mede uma base e grava o cache; se o cache existir, so o reutiliza (permite retomar)."""
    name, folder = base['nome'], Path(data_root) / base['pasta']
    cache = Path(private) / 'cache' / f'{name}.csv'
    if cache.is_file():
        return pd.read_csv(cache, dtype={'image_id': str, 'particao': str, 'phash': str, 'dhash': str,
                                         'sha256': str, 'erro': str}, low_memory=False)
    L = pd.read_csv(folder / 'labels.csv', low_memory=False)
    if limit and len(L) > limit:
        L = L.sample(limit, random_state=seed).sort_index().reset_index(drop=True)
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda f: measure(folder / str(f), cfg_quality), L.file))
    frame = pd.DataFrame(rows)
    for column in ('nitidez', 'campo_confiavel', 'phash', 'dhash', *METRICAS):
        if column not in frame:
            frame[column] = np.nan
    head = dict(base=name, image_id=L.image_id.astype(str), arquivo=L.file.astype(str),
                particao=L.orig_split.astype(object).where(L.orig_split.notna(), '').astype(str),
                tarefa=base['rotulo'], rotulo=pd.to_numeric(L[base['rotulo']], errors='coerce'))
    frame = pd.concat([pd.DataFrame(head), frame], axis=1)
    cache.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(cache, index=False)
    return frame


def complete(out):
    path = Path(out) / 'resumo.json'
    return path.is_file() and bool(json.loads(path.read_text(encoding='utf-8')).get('finished_ok'))


def run_survey(data_root, cfg, cfg_quality, out, private, pairs, limit=0):
    """Levantamento completo. `pairs`: pares_mesmo_olho da auditoria, para as folhas."""
    out, private = Path(out), Path(private)
    if complete(out):
        raise FileExistsError(f'{out} ja tem um levantamento completo. Use outra pasta (_vN).')
    seed = cfg['seed']
    with TrainingEnvironmentLog(out, label='levantamento_bases'):
        images, checks, counts, samples = [], [], [], {}
        for base in cfg['bases']:
            name, folder = base['nome'], Path(data_root) / base['pasta']
            labels = pd.read_csv(folder / 'labels.csv', low_memory=False)
            checks.append(coherence(labels, folder, name))
            counts.append(label_counts(labels, name))
            frame = measure_base(data_root, base, cfg_quality, private, limit, seed)
            frame['caminho'] = [str(folder / f) for f in frame.arquivo]
            images.append(frame)
            good = frame[frame.nitidez.notna()]
            take = min(cfg['amostra_sensibilidade'], len(good))
            samples[name] = list(good.sample(take, random_state=seed).caminho)
            print(f'{name}: {len(frame)} linhas, {int((~frame.legivel.astype(bool)).sum())} com problema de leitura',
                  flush=True)
        images = pd.concat(images, ignore_index=True)
        checks = pd.concat(checks, ignore_index=True)
        counts = pd.concat(counts, ignore_index=True)
        suspects = worst(images, cfg['piores_n'], cfg['limite_grave_p50'])
        print('duplicatas...', flush=True)
        dups = duplicates(images, cfg['hash_p'], cfg['hash_d'])
        print('sensibilidade das metricas...', flush=True)
        sens = sensitivity(samples, cfg_quality, seed)
        summary = []
        for name, g in images.groupby('base', sort=False):
            d = dups[(dups.base_a == name) | (dups.base_b == name)]
            summary.append(dict(
                base=name, linhas=len(g), ausentes=int((~g.existe.astype(bool)).sum()),
                ilegiveis=int((g.existe.astype(bool) & ~g.legivel.astype(bool)).sum()),
                extensao_errada=int(g.extensao_errada.astype(bool).sum()),
                campo_incerto=int((g.campo_confiavel.astype(str) == 'False').sum()),
                muito_escuras=int((g.p50 < cfg['limite_grave_p50']).sum()),
                pares_duplicados=len(d), duplicados_rotulo_oposto=int(d.rotulos_opostos.astype(bool).sum()),
                contradicoes_csv=int(checks[(checks.base == name) & (checks.verificacao != 'linha_sem_arquivo')].n.sum())))
        summary = pd.DataFrame(summary)
        out.mkdir(parents=True, exist_ok=True)
        images.drop(columns=['caminho', 'arquivo']).to_csv(out / 'imagens.csv', index=False)
        for name, table in (('coerencia', checks), ('contagens', counts), ('piores', suspects),
                            ('duplicatas', dups), ('sensibilidade_metricas', sens),
                            ('qualidade_por_rotulo', by_label(images, suspects)), ('resumo_bases', summary)):
            table.to_csv(out / f'{name}.csv', index=False)
        print('folhas de revisao...', flush=True)
        sheets = write_sheets(images, suspects, pairs, private, cfg['piores_n'], cfg['corte_veredito'])
        kept = not write_review(suspects, private)
        weak = sens[(sens.nivel == 3) & (sens.auc < .8)]
        report = dict(finished_ok=True, limite=limit, imagens=len(images), folhas=len(sheets),
                      revisao_preservada=kept,
                      avisos=[f'{r.base}: a metrica {r.metrica} separa mal o defeito {r.defeito} (AUC {r.auc:.2f})'
                              for r in weak.itertuples()],
                      bases=summary.to_dict('records'))
        (out / 'resumo.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    return report
