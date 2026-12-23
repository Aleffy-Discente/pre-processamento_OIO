"""Estudo P03: quanto o glaucoma melhora se o disco optico for localizado sem erro.

Compara o recorte na posicao do detector atual (AUTO_*) com o recorte na posicao marcada por uma pessoa
(MARCADO_*). MARCADO_* e um teto: precisa de marca humana e nunca e candidato a politica.
No ORIGA e no PAPILA o disco vem das marcas do CSV; no REFUGE, das mascaras dos especialistas.
Descarte, divisao, aumento e treino sao os do P01 (glaucoma_generalizacao). Fotos em que nao da para
localizar o disco saem DEPOIS da divisao e de todos os bracos. Nenhuma vista ou marca recebe o rotulo.
"""
from __future__ import annotations

import hashlib
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import glaucoma_generalizacao as gg
from .disc_policies import load_disc_config, module_fingerprint
from .glaucoma_binary import choose_threshold_for_sensitivity
from .optic_disc import Disc, disc_crop, locate_disc

COLUNAS = ['image_id', 'base', 'cx', 'cy', 'raio', 'situacao', 'origem']
SITUACOES, ORIGENS = ('marcado', 'sem_disco', 'excluida'), ('aceito', 'corrigido')
BASE_MASCARA = 'REFUGE'                                     # disco correto vem das mascaras
FATOR_DD = {'MARCADO_25': 2.5, 'MARCADO_40': 4.0}
# leitura, braco A, braco B; diferenca = A - B, na base externa
COMPARACOES = [('T1', 'MARCADO_25', 'AUTO_25'),
               ('T1_apoio', 'MARCADO_40', 'AUTO_40'),
               ('T2', 'MARCADO_25', 'MARCADO_40'),
               ('T3', 'MARCADO_25', 'HYBRID')]
CRITERIO = """Regra de efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o
mesmo sinal nas tres sementes. Senao, e empate. Tudo na base externa. Diferenca = braco_a - braco_b.

| Leitura | Se... | Entao... |
|---|---|---|
| T1. MARCADO_25 x AUTO_25 | efeito a favor em >= 2 das 3 bases | o detector e gargalo: planejar um detector novo |
| | efeito a favor em 1 base | indicio: confirmar em base nova antes de construir |
| | sem efeito a favor, com o limite de cima do IC95% < +0,05 em >= 2 bases | nao construir detector novo: o ganho possivel e pequeno |
| | outro caso | inconclusivo: faltam doentes; nao construir ainda |
| T2. MARCADO_25 x MARCADO_40 | efeito em >= 2 bases | adotar essa largura nos proximos estudos de recorte |
| T3. MARCADO_25 x HYBRID | efeito a favor em >= 2 bases | o recorte vale a pena se o disco for bem localizado: propor revisao de D12 e D14 |
| | senao | manter a HYBRID sem recorte, mesmo que o detector melhore |
| T4. Meta, por base | sensibilidade >= 0,95 e especificidade >= 0,50, com o limiar da validacao | meta atingida nessa base (exploratorio) |
| | nao atingiu, mas espec_roc95 >= 0,50 | a rede separa bem e o limiar nao se transfere: estudar calibracao local |
| | espec_roc95 < 0,50 tambem no MARCADO_25 | nem com o disco perfeito a rede separa bem: trazer mais dados, nao mais filtros |
| T5. Detector em todas as fotos | erro > 10% numa base | confirma C9 com a base inteira |"""


# ---------- marcas ----------
def read_marks(path) -> pd.DataFrame:
    """Marcas feitas a mao, conferidas. Arquivo ausente = nenhuma marca."""
    if not Path(path).is_file():
        return pd.DataFrame(columns=COLUNAS)
    m = pd.read_csv(path, dtype={'image_id': str, 'base': str, 'situacao': str, 'origem': str})
    if m.columns.tolist() != COLUNAS:
        raise ValueError(f'{path}: esperava as colunas {", ".join(COLUNAS)}')
    ok = m[m.situacao == 'marcado']
    if m.image_id.duplicated().any() or not m.situacao.isin(SITUACOES).all() or not ok.origem.isin(ORIGENS).all() \
            or not np.isfinite(ok[['cx', 'cy', 'raio']].to_numpy(float)).all() or not (ok.raio > 0).all():
        raise ValueError(f'{path}: marca repetida ou com valor invalido')
    return m


def save_marks(path, marks: pd.DataFrame):
    """Grava num temporario e troca, para uma queda no meio nao perder o que ja foi marcado."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    marks[COLUNAS].to_csv(tmp, index=False, lineterminator='\n')
    tmp.replace(path)


def _ordem(ids, seed):
    """Ordem sorteada que nao muda quando fotos entram ou saem da lista."""
    return pd.Series([hashlib.sha256(f'{seed}:{i}'.encode()).hexdigest() for i in ids], index=ids.index)


def items_to_mark(frame, cfg) -> pd.DataFrame:
    """image_id, base e path das fotos a marcar: tudo menos o REFUGE, e dele so o controle. Sem rotulo."""
    f = frame[['image_id', 'base', 'path']].copy()
    f['ordem'] = _ordem(f.image_id, int(cfg['split_seed']))
    f = f.sort_values('ordem')
    control = f[f.base == BASE_MASCARA].head(int(cfg['controle_refuge']))
    f = pd.concat([f[f.base != BASE_MASCARA], control])
    return f.sort_values('ordem').drop(columns='ordem').reset_index(drop=True)


def read_mask_centers(path) -> pd.DataFrame:
    """image_id -> cx, cy, raio das mascaras dos especialistas (REFUGE)."""
    c = pd.read_csv(path, usecols=['image_id', 'true_cx', 'true_cy', 'true_dd'], dtype={'image_id': str})
    return pd.DataFrame(dict(cx=c.true_cx.values, cy=c.true_cy.values, raio=c.true_dd.values / 2), index=c.image_id)


def excluded_ids(marks) -> set:
    """Fotos ruins que a pessoa tirou do estudo na janela de marcacao. O arquivo da base nao e apagado."""
    return set(marks.image_id[marks.situacao == 'excluida'])


def correct_discs(frame, marks, centers, detections=None) -> dict:
    """image_id -> Disc correto, ou None quando nao da para localizar ou a foto foi excluida.
    Foto sem marca e erro, salvo se `detections` for dado (piloto: usa a sugestao do detector)."""
    marked, out, missing = marks.set_index('image_id'), {}, []
    gone = excluded_ids(marks)
    for image_id, base in zip(frame.image_id, frame.base):
        if image_id in gone:                                 # vale tambem para o REFUGE
            out[image_id] = None
            continue
        if base == BASE_MASCARA:
            r = centers.loc[image_id] if image_id in centers.index else None
        elif image_id in marked.index:
            r = marked.loc[image_id]
            if r.situacao == 'sem_disco':
                out[image_id] = None
                continue
        else:
            r = detections.loc[image_id] if detections is not None else None
        if r is None or not np.isfinite([r.cx, r.cy, r.raio]).all():
            missing.append(base)
            continue
        out[image_id] = Disc(float(r.cx), float(r.cy), float(r.raio), float('inf'), True)
    if missing:
        n = pd.Series(missing).value_counts()
        raise RuntimeError('Faltam marcas do disco: ' + ', '.join(f'{b} {k}' for b, k in n.items())
                           + '. Rode --marcar e confira com --conferir.')
    return out


def check_marks(items, marks, centers, cfg) -> dict:
    """Progresso por base e controle do REFUGE: marca humana x mascara do especialista."""
    c = cfg['conferencia']
    m = items[['image_id', 'base']].merge(marks.drop(columns='base'), on='image_id', how='left')
    progress = pd.DataFrame([dict(base=b, fotos=len(g), marcadas=int(g.situacao.notna().sum()),
                                  sem_disco=int((g.situacao == 'sem_disco').sum()),
                                  excluidas=int((g.situacao == 'excluida').sum()),
                                  aceitas=int((g.origem == 'aceito').sum()),
                                  corrigidas=int((g.origem == 'corrigido').sum())) for b, g in m.groupby('base')])
    k = m[(m.base == BASE_MASCARA) & m.situacao.notna() & (m.situacao != 'excluida')].join(centers.add_suffix('_certo'), on='image_id')
    k['dist_dd'] = np.hypot(k.cx - k.cx_certo, k.cy - k.cy_certo) / (2 * k.raio_certo)
    k['erro_raio'] = k.raio / k.raio_certo - 1
    k['ok'] = (k.situacao == 'marcado') & (k.dist_dd <= float(c['distancia_dd']))    # sem_disco conta como errada
    n = int(((m.base == BASE_MASCARA) & (m.situacao != 'excluida')).sum())       # excluida sai do controle
    error = float(k.erro_raio.abs().median()) if len(k) else float('nan')
    approved = len(k) == n and int(k.ok.sum()) >= math.ceil(float(c['minimo_certas']) * n - 1e-9) \
        and error <= float(c['erro_raio'])
    return dict(progresso=progress, completo=bool(m.situacao.notna().all()), aprovado=bool(approved),
                controle=k[['image_id', 'situacao', 'origem', 'dist_dd', 'erro_raio', 'ok']].reset_index(drop=True),
                resumo=f'controle {BASE_MASCARA}: {len(k)} de {n} marcadas'
                       + (f', {int(k.ok.sum())} a ate {c["distancia_dd"]} DD do centro, erro mediano do raio {error:.1%}'
                          if len(k) else '')
                       + (': aprovado' if approved else ': reprovado' if len(k) == n else ': incompleto'))


# ---------- detector ----------
def _arch(root):
    from .data import load_config
    return load_config(root)


def _detect(rgb, arch, d) -> dict:
    """Detector atual sem trava: `campo_ok` e a outra condicao que o `reliable` exige alem da confianca."""
    x = locate_disc(rgb, arch, int(d['work']), float(d['fov_degrees']), float('-inf'))
    return dict(cx=x.cx, cy=x.cy, raio=x.radius, confianca=x.confidence, campo_ok=x.reliable)


def _detect_file(args):
    from .data import read_rgb
    root, image_id, path = args
    return dict(image_id=image_id, **_detect(read_rgb(path), _arch(root), load_disc_config()))


def _covered_file(args):
    from .data import read_rgb
    root, image_id, path, disc, radius_dd = args
    r = _detect(cover_disc(read_rgb(path), disc, radius_dd), _arch(root), load_disc_config())
    return dict(image_id=image_id, confianca=r['confianca'], campo_ok=r['campo_ok'])


def _parallel(f, jobs, workers=10):
    """Threads: o OpenCV solta o Python, e assim foi mais rapido que processos (medido em 120 fotos)."""
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(f, jobs))


def detections(root, frame, cfg) -> pd.DataFrame:
    """image_id -> disco do detector atual, com cache. O nome do cache muda se o detector mudar."""
    f = gg._path(root, cfg['cache_novas']) / f'deteccoes_{module_fingerprint(root)}.csv'
    old = pd.read_csv(f, dtype={'image_id': str}) if f.is_file() else None
    new = frame if old is None else frame[~frame.image_id.isin(old.image_id)]
    if len(new):
        print(f'Detector do disco em {len(new)} fotos', flush=True)
        t = pd.DataFrame(_parallel(_detect_file, [(str(root), i, p) for i, p in zip(new.image_id, new.path)]))
        old = t if old is None else pd.concat([old, t], ignore_index=True)
        f.parent.mkdir(parents=True, exist_ok=True)
        old.to_csv(f, index=False)
    return old.set_index('image_id').loc[frame.image_id]


def cover_disc(rgb, disc, radius_dd=1.25):
    """Cobre o disco dado com a cor mediana ao redor (como gg.fill_disc, mas na posicao correta)."""
    h, w = rgb.shape[:2]
    r = radius_dd * disc.dd
    yy, xx = np.ogrid[:h, :w]
    r2 = (xx - disc.cx) ** 2 + (yy - disc.cy) ** 2
    ring = (r2 > r * r) & (r2 <= (1.5 * r) ** 2) & (rgb.max(2) > 15)
    out = rgb.copy()
    out[r2 <= r * r] = np.median(rgb[ring], axis=0).astype(np.uint8) if ring.any() else 0
    return out


def detector_table(frame, discs, found, cfg):
    """Erro do detector por base e rotulo. O rotulo so separa as linhas da tabela.
    Devolve (tabela, erro por imagem)."""
    t = frame[['image_id', 'base', 'label']].join(found, on='image_id')
    d = [discs[i] for i in t.image_id]
    get = lambda name: np.array([np.nan if x is None else getattr(x, name) for x in d], float)
    t['tem_disco'] = [x is not None for x in d]
    t['dist_dd'] = np.hypot(t.cx - get('cx'), t.cy - get('cy')) / get('dd')
    t['erro_raio'] = t.raio / get('radius') - 1
    t['errou'] = t.dist_dd > float(cfg['erro_disco_dd'])
    rows = []
    for base, g in t.groupby('base'):
        for name, p in [('todas', g)] + [('glaucoma' if y else 'nao_glaucoma', q) for y, q in g.groupby('label')]:
            q = p[p.tem_disco]
            rows.append(dict(base=base, classe=name, fotos=len(q), sem_disco=len(p) - len(q), erros=int(q.errou.sum()),
                             taxa_erro=q.errou.mean(), dist_dd_mediana=q.dist_dd.median(),
                             erro_raio_mediano=q.erro_raio.median(), erro_raio_abs_mediano=q.erro_raio.abs().median()))
    return pd.DataFrame(rows), t


def lock_table(per_image, covered, cuts) -> pd.DataFrame:
    """Trava por confianca: o que cada corte barra e o que ainda deixa passar. Nao escolhe corte."""
    rows = []
    for base, g in per_image.groupby('base'):
        c = covered.loc[g.image_id[g.tem_disco]]
        for cut in cuts:
            passes = lambda x: x.campo_ok.astype(bool) & (x.confianca >= cut)
            ok = passes(g)
            wrong, right, none = g.tem_disco & g.errou, g.tem_disco & ~g.errou, ~g.tem_disco
            n = lambda mask: int(mask.sum())
            share = lambda a, b: a / b if b else float('nan')
            rows.append(dict(base=base, corte=float(cut), erros=n(wrong), erros_barrados=n(wrong & ~ok),
                             acertos=n(right), acertos_barrados=n(right & ~ok),
                             taxa_acertos_barrados=share(n(right & ~ok), n(right)),
                             cobertas=len(c), cobertas_aceitas=n(passes(c)),
                             taxa_cobertas_aceitas=share(n(passes(c)), len(c)),
                             sem_disco=n(none), sem_disco_aceitas=n(none & ok)))
    return pd.DataFrame(rows)


def evaluate_detector(root, data_root, cfg, out=None):
    """Detector atual em todas as fotos, sem treino: detector_por_base.csv e trava.csv."""
    frame = gg.prepare(root, data_root, cfg)['frame']
    marks = read_marks(gg._path(root, cfg['discos_marcados']))
    frame = frame[~frame.image_id.isin(excluded_ids(marks))].reset_index(drop=True)
    discs = correct_discs(frame, marks,
                          read_mask_centers(gg._path(root, cfg['centros_refuge'])))
    table, per_image = detector_table(frame, discs, detections(root, frame, cfg), cfg)
    jobs = [(str(root), i, p, discs[i], float(cfg['cobertura_dd']))
            for i, p in zip(frame.image_id, frame.path) if discs[i] is not None]
    print(f'Detector com o disco coberto em {len(jobs)} fotos', flush=True)
    covered = pd.DataFrame(_parallel(_covered_file, jobs)).set_index('image_id')
    lock = lock_table(per_image, covered, cfg['cortes_trava'])
    out = gg._path(root, out or cfg['output_root'])
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / 'detector_por_base.csv', index=False)
    lock.to_csv(out / 'trava.csv', index=False)
    return table, lock


# ---------- vistas ----------
def marked_view(rgb, disc, vista, size=224):
    """Mesmo recorte de AUTO_25 (DISCO_25) e AUTO_40 (ALWAYS3_DISCO); so o disco e outro."""
    return disc_crop(rgb, disc, FATOR_DD[vista], size, float(load_disc_config()['clahe_clip']))


def load_views(root, frame, vista, cfg, discs):
    """image_id -> vista RGB uint8. O cache das MARCADO_* leva o disco no nome: marca nova, arquivo novo."""
    from .data import read_rgb
    if vista not in FATOR_DD:
        return gg.load_views(root, frame, vista, cfg)
    size = int(cfg['input_size'])
    cache = gg._path(root, cfg['cache_novas']) / vista / str(size)

    def one(item):
        image_id, path = item
        d = discs[image_id]
        f = cache / f'{image_id}_{d.cx:.2f}_{d.cy:.2f}_{d.radius:.2f}.png'
        if not f.is_file():
            gg.write_rgb(f, marked_view(read_rgb(path), d, vista, size))
        return image_id, read_rgb(f)

    return dict(_parallel(one, list(zip(frame.image_id, frame.path))))


# ---------- tabelas ----------
def without_disc_by_class(frame, discs, excluded=()) -> pd.DataFrame:
    """Fotos retiradas: excluidas pela pessoa ou sem disco localizavel. So para relatar."""
    gone = frame.image_id.map(lambda i: discs[i] is None)
    out = frame.image_id.isin(set(excluded))
    return pd.DataFrame([dict(base=b, rotulo=int(y), fotos=len(g), excluidas=int(out[g.index].sum()),
                              sem_disco=int((gone & ~out)[g.index].sum()), avaliadas=int((~gone)[g.index].sum()))
                         for (b, y), g in frame.groupby(['base', 'label'])])


def compare_arms(table, preds, groups, repeats, seed) -> pd.DataFrame:
    """T1 a T3 por base externa, com a regra de efeito e o IC95% por grupos do P01."""
    scores, rows = gg._Scores(preds), []
    for name, a, b in COMPARACOES:
        for base in sorted(table.base.unique()):
            sa, sb = scores.metric(base, a, 'auc_fora'), scores.metric(base, b, 'auc_fora')
            if sa is None or sb is None:
                continue
            t = table[table.base == base].pivot(index='seed', columns='braco', values='auc_fora')[[a, b]].dropna()
            if not len(t):
                continue
            low, high = gg.group_bootstrap(groups.loc[sa[0]], scores.truth.loc[sa[0]].to_numpy(),
                                           lambda i: sa[1](i) - sb[1](i), repeats, seed)
            rows.append(dict(comparacao=name, base=base, braco_a=a, braco_b=b, **gg.effect(t[a], t[b]),
                             ic95_baixo=low, ic95_alto=high, sementes=len(t)))
    return pd.DataFrame(rows, columns=['comparacao', 'base', 'braco_a', 'braco_b', 'media_a', 'media_b', 'diferenca',
                                       'maior_desvio', 'mesmo_sinal', 'veredito', 'ic95_baixo', 'ic95_alto',
                                       'sementes'])


def roc_specificity(truth, score, target) -> float:
    """Especificidade no ponto da ROC do proprio teste com a sensibilidade alvo. So descritiva."""
    return choose_threshold_for_sensitivity(truth, score, target)['val_specificity']


def goal_table(points, preds, without, cfg) -> pd.DataFrame:
    """Meta por base externa e braco, na media das sementes, com o limiar da validacao."""
    target, goal = float(cfg['primary_target']), float(cfg['meta_especificidade'])
    test = preds[(preds.split == 'test') & (preds.base == preds.fold)]
    roc = {k: roc_specificity(g.truth, g.score, target) for k, g in test.groupby(['base', 'braco', 'seed'])}
    sick = without[without.rotulo == 1].set_index('base')
    lost, cut = sick.sem_disco.to_dict(), sick.get('excluidas', sick.sem_disco * 0).to_dict()
    hit = lambda sens, spec: (sens >= target - 1e-9) & (spec >= goal - 1e-9)
    rows = []
    for (base, arm), g in points[points.target == target].groupby(['base', 'braco']):
        sens, spec = g.test_sens.mean(), g.test_spec.mean()
        curve = float(np.mean([roc[(base, arm, s)] for s in g.seed]))
        reached = bool(hit(sens, spec))
        rows.append(dict(base=base, braco=arm, papel='teto' if arm in FATOR_DD else 'politica', auc=g.test_auc.mean(),
                         fn=g.fn.mean(), n_pos=int(g.n_pos.iloc[0]), doentes_sem_disco=int(lost.get(base, 0)),
                         doentes_excluidos=int(cut.get(base, 0)),
                         sensibilidade=sens, especificidade=spec, espec_roc95=curve,
                         atingiu_meta='sim' if reached else 'nao', sementes_na_meta=int(hit(g.test_sens, g.test_spec).sum()),
                         sementes=g.seed.nunique(),
                         leitura='meta atingida' if reached else 'limiar nao se transfere' if curve >= goal - 1e-9
                         else 'nao separa bem'))
    return pd.DataFrame(rows)


def read_comparisons(comparisons, cfg) -> dict:
    """T1 a T3 pelo criterio do plano. Sem as 3 bases e as 3 sementes, 'incompleto'."""
    def part(name):
        p = comparisons[comparisons.comparacao == name]
        full = p.base.nunique() == len(cfg['bases']) and not (p.veredito == 'sementes insuficientes').any()
        effect = p.veredito == 'efeito'
        return p, full, int((effect & (p.diferenca > 0)).sum()), int((effect & (p.diferenca < 0)).sum())
    out = {}
    p, full, better, _ = part('T1')
    small = int((p.ic95_alto < float(cfg['ganho_pequeno_auc'])).sum())
    out['T1'] = ('incompleto' if not full else
                 'o detector e gargalo: planejar um detector novo' if better >= 2 else
                 'indicio em 1 base: confirmar em base nova antes de construir' if better == 1 else
                 'nao construir detector novo: o ganho possivel e pequeno' if small >= 2 else
                 'inconclusivo: faltam doentes; nao construir ainda')
    p, full, better, worse = part('T2')
    out['T2'] = ('incompleto' if not full else 'adotar 2,5 DD nos proximos estudos de recorte' if better >= 2 else
                 'adotar 4 DD nos proximos estudos de recorte' if worse >= 2 else 'sem largura melhor')
    p, full, better, _ = part('T3')
    out['T3'] = ('incompleto' if not full else
                 'o recorte vale a pena se o disco for bem localizado: propor revisao de D12 e D14' if better >= 2 else
                 'manter a HYBRID sem recorte, mesmo que o detector melhore')
    return out


def read_goal(goal) -> dict:
    """T4 por base: a melhor situacao entre os bracos, e quais bracos chegaram nela."""
    text = {'meta atingida': 'meta atingida (exploratorio)',
            'limiar nao se transfere': 'a rede separa bem e o limiar nao se transfere: estudar calibracao local',
            'nao separa bem': 'nem com o disco perfeito a rede separa bem: trazer mais dados, nao mais filtros'}
    out = {}
    for base, g in goal.groupby('base'):
        for key, sentence in text.items():
            arms = g[g.leitura == key].braco.tolist()
            if arms:
                break
        if key == 'nao separa bem':
            out[base] = sentence if 'MARCADO_25' in arms else 'incompleto: falta o MARCADO_25'
        else:
            out[base] = f'{sentence}. Bracos: {", ".join(arms)}'
    return out


# ---------- estudo ----------
def _sha256(path) -> str:
    """Do conteudo, sem depender do fim de linha que o Git usa em cada maquina."""
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest() if Path(path).is_file() else ''


def check_marks_unchanged(out, sources):
    """Recusa misturar treinos feitos com marcas diferentes."""
    f = Path(out) / 'marcas_usadas.json'
    if any(Path(out).glob('teste_*/seed_*/*/predictions.csv')) and (
            not f.is_file() or json.loads(f.read_text(encoding='utf8')) != sources):
        raise RuntimeError(f'As marcas do disco mudaram desde o inicio do estudo (ver {f}). Restaure as marcas '
                           'daquele momento ou use uma pasta de saida nova.')


def run_study(root, data_root, cfg, arms=None, seeds=None, folds=None, out=None, fallback=False) -> Path:
    """Treina base externa x braco x semente, reaproveitando o que ja existe, e escreve as tabelas.
    `fallback` (so no piloto) usa a sugestao do detector onde faltar marca."""
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), gg._path(root, out or cfg['output_root'])
    known = {b['nome']: b for b in cfg['bracos']}
    arms = list(arms or known)
    unknown = [a for a in arms if a not in known]
    if unknown:
        raise ValueError(f'Braco desconhecido: {", ".join(unknown)}. Opcoes: {", ".join(known)}')
    seeds, folds = [int(s) for s in (seeds or cfg['seeds'])], list(folds or cfg['bases'])
    data = gg.prepare(root, data_root, cfg)
    frame = data['frame']
    marks_path, centers_path = gg._path(root, cfg['discos_marcados']), gg._path(root, cfg['centros_refuge'])
    marks, centers = read_marks(marks_path), read_mask_centers(centers_path)
    discs = correct_discs(frame, marks, centers, detections(root, frame, cfg) if fallback else None)
    gg.check_resume(out, data, cfg)
    sources = dict(discos_marcados=_sha256(marks_path), centros_refuge=_sha256(centers_path))
    check_marks_unchanged(out, sources)
    check = check_marks(items_to_mark(frame, cfg), marks, centers, cfg)
    print(check['resumo'], flush=True)
    out.mkdir(parents=True, exist_ok=True)
    with TrainingEnvironmentLog(out, label='disco_teto', seeds=seeds, bracos=arms, folds=folds):
        data['descartadas'].to_csv(out / 'descartadas.csv', index=False)
        data['por_classe'].to_csv(out / 'descarte_por_classe.csv', index=False)
        data['usadas'].to_csv(out / 'bases_usadas.csv', index=False)
        without = without_disc_by_class(frame, discs, excluded_ids(marks))
        without.to_csv(out / 'sem_disco_por_classe.csv', index=False)
        for name, content in (('config_usada', gg._resumable_config(cfg)), ('marcas_usadas', sources)):
            (out / f'{name}.json').write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding='utf8')
        kept, splits = frame[frame.image_id.map(lambda i: discs[i] is not None)], {}
        for fold in folds:
            s = gg.grouped_split(frame, fold, int(cfg['split_seed']))
            s[['image_id', 'base', 'group', 'label', 'split']].to_csv(out / f'divisao_{fold}.csv', index=False)
            splits[fold] = s[s.image_id.isin(kept.image_id)].reset_index(drop=True)    # so depois da divisao
        for arm in arms:
            views = None
            for fold in folds:
                for seed in seeds:
                    f = out / f'teste_{fold}' / f'seed_{seed}' / arm / 'predictions.csv'
                    if f.is_file():
                        continue
                    if views is None:
                        print(f'Vistas de {arm} ({known[arm]["vista"]})', flush=True)
                        views = load_views(root, kept, known[arm]['vista'], cfg, discs)
                    print(f'teste={fold} {arm} seed={seed}', flush=True)
                    p, info = gg.train_views(root, cfg, views, splits[fold], seed, bool(known[arm]['aumento']))
                    f.parent.mkdir(parents=True, exist_ok=True)
                    (f.parent / 'epocas.json').write_text(json.dumps(info), encoding='utf8')
                    tmp = f.with_suffix('.tmp')                 # so vira predictions.csv se terminou de gravar
                    p.assign(fold=fold, braco=arm).to_csv(tmp, index=False)
                    tmp.replace(f)
        write_tables(out, cfg, data, without, check['resumo'], fallback)
    return out


def write_tables(out, cfg, data, without, control, fallback=False):
    """Todas as tabelas, a partir de todas as previsoes ja gravadas em `out`."""
    files = sorted(Path(out).glob('teste_*/seed_*/*/predictions.csv'))
    preds = pd.concat([pd.read_csv(f, dtype={'image_id': str}) for f in files], ignore_index=True)
    epochs = []
    for f in files:
        info = json.loads((f.parent / 'epocas.json').read_text(encoding='utf8'))
        epochs.append(dict(fold=f.parents[2].name.removeprefix('teste_'), braco=f.parent.name,
                           seed=int(f.parents[1].name.removeprefix('seed_')), **info,
                           aviso='perto do limite' if info['melhor_epoca'] >= int(cfg['epochs']) - 1 else ''))
    epochs = pd.DataFrame(epochs)
    groups = data['frame'].set_index('image_id').group
    repeats, seed = int(cfg['bootstrap_repeats']), int(cfg['bootstrap_seed'])
    table = gg.inside_outside(preds)
    summary = gg.summary_inside_outside(table, preds, groups, repeats, seed)
    points = gg.operating_table(preds, data['por_classe'], cfg)
    comparisons = compare_arms(table, preds, groups, repeats, seed)
    goal = goal_table(points, preds, without, cfg)
    for name, t in dict(all_predictions=preds, epocas=epochs, auc_dentro_fora=table, resumo_dentro_fora=summary,
                        pontos_de_operacao=points, comparacoes=comparisons, meta=goal).items():
        t.to_csv(Path(out) / f'{name}.csv', index=False)
    _write_report(Path(out), cfg, data, without, control, fallback, epochs, summary, comparisons, goal)


def _write_report(out, cfg, data, without, control, fallback, epochs, summary, comparisons, goal):
    fmt = lambda df: '```\n' + (df.to_string(index=False, float_format=lambda v: f'{v:.3f}') if len(df)
                                else '(sem dados)') + '\n```'
    late = int((epochs.aviso != '').sum())
    detector, lock = out / 'detector_por_base.csv', out / 'trava.csv'
    t5 = ['Pendente: rode --detector e depois --retomar para incluir aqui.']
    if detector.is_file() and lock.is_file():
        d = pd.read_csv(detector)
        high = d[(d.classe == 'todas') & (d.taxa_erro > float(cfg['taxa_erro_detector']))].base.tolist()
        t5 = [f'- T5: erro acima de {float(cfg["taxa_erro_detector"]):.0%} em: {", ".join(high) or "nenhuma base"}', '',
              fmt(d), '', 'Trava por confianca (nenhum corte e escolhido aqui):', '', fmt(pd.read_csv(lock))]
    lines = ['# Glaucoma: teto do disco optico (P03)', '',
             'Exploratorio: as tres bases ja foram vistas no v1 e no P01. Limiar escolhido SO na validacao.', '',
             '**`MARCADO_*` e teto, nao politica implantavel:** o disco foi marcado por uma pessoa (ORIGA e PAPILA) ou',
             'veio das mascaras dos especialistas (REFUGE).', '']
    if fallback:
        lines += ['**PILOTO:** onde faltava marca, o disco `MARCADO` e a sugestao do detector. Nao interprete os numeros.', '']
    lines += ['## Criterio de leitura', '', CRITERIO, '',
              '## Leitura automatica', '',
              *[f'- {k}: {v}' for k, v in read_comparisons(comparisons, cfg).items()],
              *[f'- T4, {b}: {v}' for b, v in read_goal(goal).items()], '',
              'Rascunho a partir das tabelas; a conclusao e do relatorio numerado.', '',
              '## Comparacoes na base externa (T1 a T3)', '', fmt(comparisons), '',
              '`T1_apoio` repete T1 com 4 DD e nao entra na contagem. IC95% por reamostragem de grupos sobre a nota',
              'media das sementes.', '',
              f'## Meta: sensibilidade {cfg["primary_target"]} e especificidade {cfg["meta_especificidade"]} (T4)', '',
              fmt(goal), '',
              'Media das sementes na base externa. `fn` = glaucoma chamado de normal, entre os `n_pos` avaliados;',
              '`doentes_sem_disco` e `doentes_excluidos` sairam antes e nao entram no `fn`. `espec_roc95` = especificidade no ponto da ROC do',
              'teste com 95% de sensibilidade: so descritiva, nunca escolhe limiar nem braco.', '',
              '## Detector do disco em todas as fotos (T5)', '', *t5, '',
              '## Marcas, bases e fotos retiradas', '', control, '', fmt(data['usadas']), '', fmt(data['por_classe']), '',
              'Fotos excluidas pela pessoa ou sem disco localizavel (saem de todos os bracos, depois da divisao):', '',
              fmt(without), '',
              'Excluir foto ruim deixa o resultado mais otimista que no equipamento real, que tambem recebe fotos ruins.', '',
              '## AUC dentro e fora (media das sementes)', '', fmt(summary), '',
              '## Epocas', '',
              f'{late} de {len(epochs)} treinos tiveram a melhor epoca nas 2 ultimas permitidas ({cfg["epochs"]}).'
              + (' AVISO: o limite de epocas pode ter cortado o treino.' if late else '')]
    (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')
