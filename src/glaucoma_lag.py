"""Estudo P05: glaucoma com a base LAG. Mais doentes no treino ajudam? O recorte do disco se confirma numa
base nunca usada? Foto inteira e recorte se completam?

Cada base e o teste uma vez. O LAG so e testado com modelos treinados sem ele; nas outras tres bases ha
treino com e sem o LAG. As fotos do LAG ja vem recortadas, entao o disco aparece maior: um unico
`fov_degrees`, tirado de discos marcados a mao, corrige a escala do detector. Limiar e melhor braco saem SO
da validacao. Nenhuma funcao de vista, de marca ou de descarte recebe o rotulo.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from . import disco_teto as dt
from . import efficientnet as ef
from . import glaucoma_generalizacao as gg
from .auditoria_rotulos import base_audit, read_base
from .disc_policies import load_disc_config
from .glaucoma_binary import auc, choose_threshold_for_sensitivity
from .levantamento_bases import duplicates, measure_base
from .multibase import read_bases
from .optic_disc import disc_crop, expected_disc_diameter, locate_disc
from .quality import fov_mask, resize_long
from .retinopatia_aptos import validation_by_base

TAREFA = 'glaucoma'
# leitura, braco A, braco B; diferenca = A - B
LEITURAS = [('G1', 'DISCO25_COM_LAG', 'DISCO25'), ('G1_apoio', 'INTEIRA_COM_LAG', 'INTEIRA'),
            ('G2', 'DISCO25', 'INTEIRA'), ('G3', 'DUAS', 'DISCO25')]
ACOES = {'G1': ('faltavam doentes: usar o LAG e buscar o AIROGS', 'o limite nao e so quantidade; ver Q12 do plano'),
         'G2': ('propor o recorte de 2,5 DD como base do glaucoma (revisar D12)',
                'manter a HYBRID sem recorte (D12)'),
         'G3': ('propor duas passagens e medir no Pi', 'ficar com uma passagem'),
         'G4': ('tratar do limiar (Q10 do plano)', 'ainda falta separar melhor doentes e saudaveis')}
CRITERIO = """Efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. No LAG exige-se tambem IC95% que nao inclua o zero.
Diferenca = braco_a - braco_b.

| Leitura | A favor se | Entao | Senao |
|---|---|---|---|
| G1. DISCO25 com x sem LAG no treino | efeito em >= 2 das 3 bases antigas | faltavam doentes: usar o LAG e buscar o AIROGS | o limite nao e so quantidade |
| G2. DISCO25 x INTEIRA, no LAG | efeito | propor o recorte de 2,5 DD como base do glaucoma (revisar D12) | manter a HYBRID sem recorte (D12) |
| G3. DUAS x DISCO25, no LAG | efeito | propor duas passagens e medir no Pi | ficar com uma passagem |
| G4. especificidade com 95% de sensibilidade (ROC do teste, so descritiva), no melhor braco pela validacao | >= 0,50 em >= 3 das 4 bases | tratar do limiar | ainda falta separar melhor doentes e saudaveis |

G2 e G3 sao a confirmacao: o LAG e olhado uma vez. G1 e exploratoria: as tres bases antigas ja foram usadas.
`G1_apoio` repete G1 com a foto inteira e nao entra na leitura."""


# ---------- auditoria do LAG ----------
def color_and_field(rgb, arch) -> dict:
    """Cor media dentro do campo e fracao da foto que o campo ocupa. Nao recebe rotulo."""
    small = resize_long(rgb, arch['work_size'])
    mask, _, _, fraction = fov_mask(small, arch)
    red, green, blue = small[mask > 0].astype(float).mean(axis=0)
    total = max(red + green + blue, 1.0)
    return dict(cor_vermelho=red, cor_verde=green, cor_azul=blue, cor_fracao_vermelho=red / total,
                cor_fracao_verde=green / total, cor_fracao_azul=blue / total, area_campo=fraction)


def shortcut_table(images) -> pd.DataFrame:
    """AUC de cada medida sozinha contra o rotulo, sem direcao (0,5 = nao separa). O criterio de parada usa
    so cor e area do campo; as medidas de qualidade sao descritivas."""
    names = [c for c in images if c.startswith('cor_')] + ['area_campo']
    rows = []
    for column in names + ['p50', 'contrast', 'nitidez', 'bytes']:
        ok = images[images[column].notna()]
        value = auc(ok.rotulo, ok[column])
        rows.append(dict(medida=column, criterio='sim' if column in names else '', auc=max(value, 1 - value),
                         doentes_tem_valor='maior' if value >= .5 else 'menor'))
    return pd.DataFrame(rows).sort_values(['criterio', 'auc'], ascending=False).reset_index(drop=True)


def run_audit(root, data_root, cfg, out=None) -> dict:
    """Fotos escuras, copias, pares do mesmo olho e atalhos de cor e campo. Grava CSVs e RELATORIO.md."""
    from .data import load_config, read_rgb
    from .training_environment import TrainingEnvironmentLog
    root, out = Path(root), gg._path(root, out or cfg['auditoria_root'])
    if (out / 'RELATORIO.md').is_file():
        raise FileExistsError(f'{out} ja tem uma auditoria completa. Use outra pasta (_vN).')
    a, base, arch = cfg['auditoria'], cfg['lag'], load_config(root)
    with TrainingEnvironmentLog(out, label='auditoria_lag'):
        images = measure_base(data_root, base, arch, gg._path(root, cfg['cache_novas']))
        folder = Path(data_root) / base['pasta']
        with ThreadPoolExecutor(6) as ex:
            extra = pd.DataFrame(ex.map(lambda f: color_and_field(read_rgb(folder / f), arch), images.arquivo))
        images = pd.concat([images, extra], axis=1)
        print(f'LAG medido: {len(images)} fotos', flush=True)
        old = pd.read_csv(gg._path(root, cfg['imagens']), low_memory=False,
                          dtype={'image_id': str, 'phash': str, 'dhash': str, 'sha256': str})
        dups = duplicates(pd.concat([images, old], ignore_index=True), a['hash_p'], a['hash_d'])
        dups = dups[(dups.base_a == base['nome']) | (dups.base_b == base['nome'])]
        print('pares do mesmo olho...', flush=True)
        pairs, summary = base_audit(read_base(data_root, base), base, a['cortes'], a['corte_veredito'],
                                    a['min_pares'])
        shortcuts = shortcut_table(images)
        out.mkdir(parents=True, exist_ok=True)
        for name, t in dict(imagens=images.drop(columns=['arquivo']), duplicatas=dups, pares_mesmo_olho=pairs,
                            concordancia=summary, atalhos=shortcuts).items():
            t.to_csv(out / f'{name}.csv', index=False)
        dark = images[images.p50 < float(cfg['descarte']['limite_p50'])]
        inner, cross = dups[dups.base_a == dups.base_b], dups[dups.base_a != dups.base_b]
        exact = lambda t: int(t.exata.astype(bool).sum())
        verdict = summary[summary.corte == a['corte_veredito']].veredito.iloc[0]
        worst = float(shortcuts[shortcuts.criterio == 'sim'].auc.max())
        stop = verdict == 'ROTULO NAO CORRESPONDE' or worst > float(a['auc_atalho'])
        fmt = lambda t: '```\n' + t.to_string(index=False, float_format=lambda v: f'{v:.3f}') + '\n```'
        lines = ['# Auditoria do LAG (P05)', '', 'Gerado por `src/glaucoma_lag.py`.', '',
                 f'**{"PARAR E PERGUNTAR AO HUMANO" if stop else "Nenhum criterio de parada atingido"}** (rotulo que '
                 f'nao corresponde, ou AUC de cor ou area do campo acima de {a["auc_atalho"]}).', '',
                 f'- Fotos: {len(images)}, {int(images.rotulo.sum())} com glaucoma; com problema de leitura: '
                 f'{int((~images.legivel.astype(bool)).sum())}.',
                 f'- Muito escuras (p50 < {cfg["descarte"]["limite_p50"]}): {len(dark)}, '
                 f'{int(dark.rotulo.sum())} com glaucoma.',
                 f'- Dentro do LAG: {exact(inner)} copias exatas e {len(inner) - exact(inner)} pares quase identicos '
                 f'(hash visual), {int(inner.rotulos_opostos.astype(bool).sum())} com rotulos opostos.',
                 f'- Contra {", ".join(old.base.unique())}: {exact(cross)} copias exatas e {len(cross) - exact(cross)} '
                 'pares quase identicos.', '',
                 'O hash visual nao reconhece a mesma foto com outro recorte; as fotos do LAG ja vem recortadas.', '',
                 '## Pares do mesmo olho com rotulos opostos', '', fmt(summary), '',
                 f'Veredito no corte de {a["corte_veredito"]} pontos. Nao achar contradicao NAO prova que o rotulo '
                 'esta certo.', '',
                 '## Medidas simples contra o rotulo', '', fmt(shortcuts), '',
                 'AUC de cada medida sozinha, sem direcao. So as marcadas em `criterio` valem para a parada.']
        (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')
    return dict(parar=stop, veredito=verdict, maior_auc=worst, relatorio=out / 'RELATORIO.md')


# ---------- dados e divisao ----------
def read_lag(root, data_root, cfg) -> dict:
    """LAG sem as fotos muito escuras, com `group` por copias e pares do mesmo olho. Precisa da auditoria."""
    base, audit = cfg['lag'], gg._path(root, cfg['auditoria_root'])
    if not (audit / 'RELATORIO.md').is_file():
        raise FileNotFoundError(f'Auditoria do LAG nao encontrada em {audit}. Rode com --auditar.')
    folder = Path(data_root) / base['pasta']
    frame, used = read_bases(folder.parent, TAREFA, [folder.name])
    if not len(frame):
        raise FileNotFoundError(f'LAG sem imagens em {folder}')
    frame['base'] = used['base'] = base['nome']
    text = dict(image_id_a=str, image_id_b=str)
    dups = pd.read_csv(audit / 'duplicatas.csv', dtype=text, low_memory=False)
    pairs = pd.read_csv(audit / 'pares_mesmo_olho.csv', dtype=text)
    d = cfg['descarte']
    dark = gg.descartadas(audit / 'imagens.csv', gg._path(root, d['revisao']), [base['nome']], float(d['limite_p50']))
    frame, gone = gg.split_discard(frame, dark)
    columns = ['image_id_a', 'image_id_b']
    links = pd.concat([dups[dups.base_a == dups.base_b][columns], pairs[columns]])
    cross = dups[dups.base_a != dups.base_b][['base_a', 'image_id_a', 'base_b', 'image_id_b']]
    return dict(frame=gg.add_groups(frame, links, {}), usadas=used, descartadas=gone,
                cruzadas=cross.reset_index(drop=True))


def prepare(root, data_root, cfg) -> dict:
    """REFUGE, ORIGA e PAPILA exatamente como no P04, mais o LAG. Nao grava nada."""
    old = ef.prepare(root, data_root, dict(cfg, doencas={TAREFA: cfg['bases_antigas']}))
    lag = read_lag(root, data_root, cfg)
    frame = pd.concat([old['frames'][TAREFA], lag['frame']], ignore_index=True)
    if frame.image_id.duplicated().any():
        raise ValueError('image_id repetido entre bases')
    gone = pd.concat([old['descartadas'], lag['descartadas'].assign(tarefa=TAREFA)], ignore_index=True)
    return dict(frame=frame, cruzadas=lag['cruzadas'],
                usadas=pd.concat([old['usadas'], lag['usadas'].assign(tarefa=TAREFA)], ignore_index=True),
                descartadas=gone.sort_values(['base', 'image_id']).reset_index(drop=True))


def split_for(data, fold, cfg, with_lag) -> pd.DataFrame:
    """`fold` inteira no teste; as outras 80/20 por grupo. Copia entre bases que caia em partes diferentes
    sai do treino ou da validacao (a do LAG, quando nenhuma das duas esta no teste)."""
    frame, name = data['frame'], cfg['lag']['nome']
    if not with_lag and fold != name:
        frame = frame[frame.base != name]
    split = ef.split_fold(frame.reset_index(drop=True), fold, cfg)
    part, drop = split.set_index('image_id').split, set()
    for r in data['cruzadas'].itertuples(index=False):
        a, b = part.get(r.image_id_a), part.get(r.image_id_b)
        if a is None or b is None or a == b:
            continue
        if 'test' in (a, b):
            drop.add(r.image_id_b if a == 'test' else r.image_id_a)
        else:
            drop.add(r.image_id_a if r.base_a == name else r.image_id_b)
    return split[~split.image_id.isin(drop)].reset_index(drop=True)


# ---------- escala do disco no LAG ----------
def scale_items(root, data_root, cfg) -> pd.DataFrame:
    """image_id, base, path e parte (ajuste ou conferencia) das fotos sorteadas para marcar. Sem rotulo."""
    f = read_lag(root, data_root, cfg)['frame'][['image_id', 'base', 'path']]
    order = dt._ordem(f.image_id, int(cfg['split_seed'])).sort_values().index
    f = f.loc[order].head(int(cfg['escala']['fotos'])).reset_index(drop=True)
    return f.assign(parte=np.where(f.index < int(cfg['escala']['ajuste']), 'ajuste', 'conferencia'))


def field_diameter(rgb, arch, work) -> float:
    """Diametro do campo em pixels da foto original, medido como em `locate_disc`."""
    h, w = rgb.shape[:2]
    s = work / max(h, w)
    small = cv2.resize(rgb, (max(1, round(w * s)), max(1, round(h * s))),
                       interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    return 7 * expected_disc_diameter(fov_mask(small, dict(arch, work_size=work))[0]) / s


def fov_from_marks(diameters, fields) -> float:
    """`fov_degrees` em que o diametro esperado (1/7 do campo a 45 graus) e a mediana dos marcados."""
    ratio = float(np.median(np.asarray(diameters, float) / np.asarray(fields, float)))
    return round(45 / (7 * ratio), 1)


def _locate(rgb, arch, fov):
    d = load_disc_config()
    return locate_disc(rgb, arch, int(d['work']), float(fov), float(d['min_confidence']))


def check_scale(root, items, marks, cfg) -> dict:
    """`fov_degrees` pelas fotos de ajuste e erro do detector, com ele, nas de conferencia."""
    from .data import load_config, read_rgb
    e, arch, work = cfg['escala'], load_config(root), int(load_disc_config()['work'])
    m = items.merge(marks.drop(columns='base'), on='image_id', how='left')
    complete, ok = bool(m.situacao.notna().all()), m[m.situacao == 'marcado'].reset_index(drop=True)
    out = dict(completo=complete, marcadas=int(m.situacao.notna().sum()), fotos=len(m),
               sem_disco=int(m.situacao.isin(['sem_disco', 'excluida']).sum()),
               aceitas_sem_corrigir=int((ok.origem == 'aceito').sum()), fov_degrees=None, erro_diametro=None,
               centro_errado=None, conferidas=0, aprovado=False, por_foto=ok)
    if not complete or ok.parte.nunique() < 2:
        return out
    photos = dt._parallel(read_rgb, ok.path)
    ok['campo'] = dt._parallel(lambda rgb: field_diameter(rgb, arch, work), photos)
    fit = ok[ok.parte == 'ajuste']
    fov = fov_from_marks(2 * fit.raio, fit.campo)
    found = dt._parallel(lambda rgb: _locate(rgb, arch, fov), photos)
    ok['diametro_marcado'], ok['diametro_detector'] = 2 * ok.raio, [d.dd for d in found]
    ok['erro_diametro'] = ok.diametro_detector / ok.diametro_marcado - 1
    ok['dist_dd'] = np.hypot(ok.cx - [d.cx for d in found], ok.cy - [d.cy for d in found]) / ok.diametro_marcado
    check = ok[ok.parte == 'conferencia']
    error = float(check.erro_diametro.abs().median())
    wrong = float((check.dist_dd > float(e['distancia_dd'])).mean())
    approved = error <= float(e['erro_diametro']) and wrong <= float(e['centro_errado'])
    out.update(fov_degrees=fov, erro_diametro=error, centro_errado=wrong, conferidas=len(check),
               aprovado=bool(approved), por_foto=ok.drop(columns='path'))
    return out


def scale_text(s, cfg) -> str:
    """Resumo da conferencia, para a tela e o relatorio."""
    e, current = cfg['escala'], cfg['lag'].get('fov_degrees')
    lines = [f'Marcadas: {s["marcadas"]} de {s["fotos"]}; sem disco visivel: {s["sem_disco"]}; '
             f'aceitas sem corrigir o circulo: {s["aceitas_sem_corrigir"]}.']
    if s['fov_degrees'] is None:
        return lines[0] + '\nFaltam marcas para calcular a escala. Rode --marcar.'
    lines += [f'fov_degrees das fotos de ajuste: {s["fov_degrees"]} (no config: {current}).',
              f'Conferencia em {s["conferidas"]} fotos: erro absoluto mediano do diametro {s["erro_diametro"]:.1%} '
              f'(limite {e["erro_diametro"]:.0%}); centro a mais de {e["distancia_dd"]} diametro em '
              f'{s["centro_errado"]:.1%} (limite {e["centro_errado"]:.0%}).',
              'Aprovada.' if s['aprovado'] else 'REPROVADA: parar e voltar ao humano.']
    return '\n'.join(lines)


def require_scale(s, cfg):
    """Recusa treinar com o LAG sem a escala conferida."""
    if not s['aprovado'] or cfg['lag'].get('fov_degrees') != s['fov_degrees']:
        raise RuntimeError('Escala do disco no LAG nao conferida ou diferente do config.\n' + scale_text(s, cfg))


# ---------- vistas ----------
def load_views(root, frame, vista, cfg) -> dict:
    """image_id -> vista RGB. So o recorte do LAG e proprio deste estudo, por causa da escala do disco."""
    from .data import load_config, read_rgb
    size, base = int(cfg['tamanho']), cfg['lag']
    own = (frame.base == base['nome']) & (vista == 'DISCO_25')
    views = ef.load_views(root, frame[~own], vista, size, TAREFA, cfg) if (~own).any() else {}
    if not own.any():
        return views
    fov = base.get('fov_degrees')
    if fov is None:
        raise RuntimeError('Falta `fov_degrees` do LAG no config. Rode --marcar e --escala.')
    arch, clip = load_config(root), float(load_disc_config()['clahe_clip'])
    cache = gg._path(root, cfg['cache_novas']) / f'DISCO_25_LAG_fov{fov}' / str(size)

    def one(item):
        f = cache / f'{item[0]}.png'
        if not f.is_file():
            rgb = read_rgb(item[1])
            gg.write_rgb(f, disc_crop(rgb, _locate(rgb, arch, fov), 2.5, size, clip))
        return item[0], read_rgb(f)

    with ThreadPoolExecutor(6) as ex:
        views.update(ex.map(one, zip(frame.image_id[own], frame.path[own])))
    return views


# ---------- tabelas ----------
def mean_in_logit(a, b, eps=1e-6) -> np.ndarray:
    """Media de duas notas em logito, devolvida como probabilidade."""
    logit = lambda p: np.log(p / (1 - p))
    a, b = (logit(np.clip(np.asarray(x, float), eps, 1 - eps)) for x in (a, b))
    return 1 / (1 + np.exp(-(a + b) / 2))


def add_combined(preds, cfg) -> pd.DataFrame:
    """Acrescenta os bracos DUAS*: mesma semente, mesmas fotos, sem treino novo."""
    keys, parts = ['fold', 'seed', 'split', 'image_id'], [preds]
    for name, (a, b) in cfg['combinados'].items():
        pa, pb = preds[preds.braco == a], preds[preds.braco == b][keys + ['score']]
        both = pa.merge(pb, on=keys, suffixes=('', '_b'), validate='one_to_one')
        both['score'] = mean_in_logit(both.score, both.score_b)
        parts.append(both.assign(braco=name).drop(columns='score_b'))
    return pd.concat([p for p in parts if len(p)], ignore_index=True)


def per_seed(preds, target) -> pd.DataFrame:
    """Uma linha por base de teste, braco e semente. `espec_roc` usa a ROC do proprio teste: so descritiva."""
    extra = []
    for (fold, arm, seed), g in preds.groupby(['fold', 'braco', 'seed']):
        val, test = g[g.split == 'validation'], g[g.split == 'test']
        extra.append(dict(base=fold, braco=arm, seed=int(seed),
                          limiar_sens=choose_threshold_for_sensitivity(val.truth, val.score, target)['threshold'],
                          espec_roc=dt.roc_specificity(test.truth, test.score, target)))
    return ef.per_seed(preds, target).merge(pd.DataFrame(extra), on=['base', 'braco', 'seed'])


def goal_table(preds, seeds_table, cfg) -> pd.DataFrame:
    """G4 por base e braco. O melhor braco e o de maior AUC de validacao nas fotos das bases antigas, que sao
    as mesmas com e sem o LAG no treino; a validacao do LAG nao entra porque nem todo braco a tem. No empate,
    vale o primeiro do config (uma passagem antes de duas)."""
    val = preds[(preds.split == 'validation') & preds.base.isin(cfg['bases_antigas'])]
    rows = [dict(base=f, braco=a, auc_val_comum=auc(g.truth, g.score))
            for (f, a, _), g in val.groupby(['fold', 'braco', 'seed'])]
    common = pd.DataFrame(rows).groupby(['base', 'braco']).auc_val_comum.mean()
    t = (seeds_table.groupby(['base', 'braco'])
         .agg(espec_roc=('espec_roc', 'mean'), especificidade=('especificidade', 'mean'),
              sensibilidade=('sensibilidade', 'mean'), fn=('fn', 'mean'), f1=('f1', 'mean'),
              n_pos=('n_pos', 'first'), sementes=('seed', 'nunique')).join(common).reset_index())
    cost = {a: k for k, a in enumerate([b['nome'] for b in cfg['bracos']] + list(cfg['combinados']))}
    order = t.assign(custo=t.braco.map(cost)).sort_values(['auc_val_comum', 'custo'], ascending=[False, True])
    t['melhor_na_validacao'] = np.where(t.index.isin(order.drop_duplicates('base').index), 'sim', '')
    t['atingiu'] = np.where(t.espec_roc >= float(cfg['meta_especificidade']) - 1e-9, 'sim', 'nao')
    return t


def compare_arms(seeds_table, preds, groups, cfg) -> pd.DataFrame:
    """G1 a G3 em cada base, em AUC e F1, com IC95% por reamostragem de grupos sobre a nota media das sementes."""
    test = preds[preds.split == 'test']
    scores = {k: g.pivot(index='image_id', columns='seed', values='score')
              for k, g in test.groupby(['fold', 'braco'])}
    truth = test.drop_duplicates('image_id').set_index('image_id').truth
    limits = seeds_table.set_index(['base', 'braco', 'seed']).limiar_f1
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
            y = truth.loc[sa.index].to_numpy(int)

            def stats_of(arm, s):
                mean = s[seeds].mean(axis=1).to_numpy()
                pred = [s[k].to_numpy() >= limits[(base, arm, k)] for k in seeds]
                return dict(auc=lambda i: auc(y[i], mean[i]),
                            f1=lambda i: np.mean([ef.f1_of(y[i], p[i]) for p in pred]))

            fa, fb = stats_of(a, sa), stats_of(b, sb)
            for metric in ('auc', 'f1'):
                v = t[t.braco.isin([a, b])].pivot(index='seed', columns='braco', values=metric).loc[seeds]
                low, high = gg.group_bootstrap(groups.loc[sa.index], y, lambda i: fa[metric](i) - fb[metric](i),
                                               int(cfg['bootstrap_repeats']), int(cfg['bootstrap_seed']))
                rows.append(dict(leitura=name, metrica=metric, base=base, braco_a=a, braco_b=b,
                                 **gg.effect(v[a], v[b]), ic95_baixo=low, ic95_alto=high, sementes=len(seeds)))
    return pd.DataFrame(rows, columns=['leitura', 'metrica', 'base', 'braco_a', 'braco_b', 'media_a', 'media_b',
                                       'diferenca', 'maior_desvio', 'mesmo_sinal', 'veredito', 'ic95_baixo',
                                       'ic95_alto', 'sementes'])


def read_criteria(comparisons, goal, cfg) -> pd.DataFrame:
    """Resposta de G1 a G4. G1 a G3 so pela AUC."""
    name, old = cfg['lag']['nome'], cfg['bases_antigas']
    needed, rows = dict(G1=old, G2=[name], G3=[name]), []

    def add(key, arms, bases, favor, complete, yes):
        answer = 'incompleto' if not complete else 'a favor' if yes else 'nao'
        rows.append(dict(leitura=key, bracos=arms, bases=' '.join(bases), bases_a_favor=' '.join(sorted(favor)),
                         resposta=answer, acao='' if not complete else ACOES[key][0 if yes else 1]))

    for key, a, b in LEITURAS:
        if key not in needed:
            continue
        c = comparisons[(comparisons.leitura == key) & (comparisons.metrica == 'auc')
                        & comparisons.base.isin(needed[key])]
        good = (c.veredito == 'efeito') & (c.diferenca > 0)
        if key != 'G1':
            good &= c.ic95_baixo > 0
        favor = set(c.base[good])
        complete = len(c) == len(needed[key]) and not (c.veredito == 'sementes insuficientes').any()
        add(key, f'{a} x {b}', needed[key], favor, complete, len(favor) >= (2 if key == 'G1' else 1))
    best = goal[goal.melhor_na_validacao == 'sim']
    every = [*old, name]
    favor = set(best.base[best.atingiu == 'sim'])
    add('G4', '; '.join(f'{r.base}: {r.braco}' for r in best.itertuples()), every, favor,
        set(best.base) == set(every) and bool((goal.sementes >= 3).all()), len(favor) >= 3)
    return pd.DataFrame(rows)


def check_p04(results, reference, cfg) -> pd.DataFrame:
    """AUC dos bracos sem o LAG contra os mesmos bracos do P04."""
    rows = []
    for arm, old_arm in cfg['bracos_p04'].items():
        old = reference[(reference.tarefa == TAREFA) & (reference.braco == old_arm)].set_index('base').auc
        new = results[results.braco == arm].set_index('base').auc
        rows += [dict(base=b, braco=arm, braco_p04=old_arm, auc_p04=old[b], auc=new.get(b, np.nan))
                 for b in cfg['bases_antigas']]
    t = pd.DataFrame(rows)
    t['diferenca'] = t.auc - t.auc_p04
    t['confere'] = np.where(t.diferenca.abs() <= float(cfg['tolerancia_p04']), 'sim', 'nao')
    return t


def write_tables(out, cfg, data, scale=None) -> dict:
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
    preds = add_combined(preds, cfg)
    seeds_table = per_seed(preds, float(cfg['primary_target']))
    comparisons = compare_arms(seeds_table, preds, data['frame'].set_index('image_id').group, cfg)
    goal = goal_table(preds, seeds_table, cfg)
    tables = dict(all_predictions=preds, epocas=pd.DataFrame(epochs), por_semente=seeds_table,
                  resultado=ef.results_table(seeds_table), comparacoes=comparisons, meta=goal,
                  leitura=read_criteria(comparisons, goal, cfg), validacao_por_base=validation_by_base(preds))
    if scale is not None:
        tables['escala_disco'] = scale['por_foto']
    for name, t in tables.items():
        t.to_csv(out / f'{name}.csv', index=False)
    _write_report(out, cfg, data, tables, scale)
    return tables


def _write_report(out, cfg, data, t, scale):
    fmt = lambda df: '```\n' + (df.to_string(index=False, float_format=lambda v: f'{v:.3f}') if len(df)
                                else '(sem dados)') + '\n```'
    late, gone = int((t['epocas'].aviso != '').sum()), data['descartadas']
    lines = ['# Glaucoma com o LAG, recorte do disco e duas entradas (P05)', '',
             'Cada base e o teste uma vez. O LAG so e testado com modelos treinados sem ele. Limiar e melhor braco',
             'saem SO da validacao. `_COM_LAG` = o LAG tambem estava no treino e na validacao. `DUAS` = media, em',
             'logito, das notas de `INTEIRA` e `DISCO25` da mesma semente.', '',
             '## Criterio de leitura', '', CRITERIO, '', '## Leitura (AUC)', '', fmt(t['leitura']), '',
             '## Resultado no teste (media das sementes)', '', fmt(t['resultado']), '',
             '`f1` usa o limiar de maior F1 na validacao; `sensibilidade`, `especificidade` e `fn`, o limiar da',
             f'validacao para sensibilidade {cfg["primary_target"]}.', '',
             '## Comparacoes em AUC e F1', '', fmt(t['comparacoes']), '',
             'A leitura usa G1 nas bases antigas e G2 e G3 no LAG; as outras linhas sao so contexto.', '',
             '## Meta de especificidade (G4)', '', fmt(t['meta']), '',
             f'`espec_roc` = especificidade com sensibilidade {cfg["primary_target"]} na ROC do proprio teste: so',
             'descritiva. `auc_val_comum` = AUC de validacao nas fotos das bases antigas, iguais em todos os bracos;',
             'ela escolhe o melhor braco de cada base de teste.', '',
             '## AUC de validacao por base', '', fmt(t['validacao_por_base']), '',
             'Com o LAG no treino, ele responde pela maior parte da validacao e do limiar.', '',
             '## Escala do disco no LAG', '', scale_text(scale, cfg) if scale else 'Nao usada: sem o LAG.', '',
             '## Bases e descarte', '', fmt(data['usadas']), '',
             fmt(gone.groupby(['base', 'motivo']).size().reset_index(name='fotos')), '',
             '## Limitacoes', '',
             '- O LAG nao informa paciente nem olho: os dois olhos podem cair em partes diferentes.',
             '- A foto inteira do LAG mostra menos retina que a das outras bases, o que pode favorecer o recorte em G2.',
             '- O rotulo do LAG usa pressao do olho e campo visual, que a foto nao mostra.', '', '## Epocas', '',
             f'{late} de {len(t["epocas"])} treinos tiveram a melhor epoca nas 2 ultimas permitidas '
             f'({cfg["epochs"]}).' + (' AVISO: o limite de epocas pode ter cortado o treino.' if late else '')]
    (out / 'RELATORIO.md').write_text('\n'.join(lines) + '\n', encoding='utf8')


# ---------- estudo ----------
def jobs_for(cfg, arms=None, folds=None) -> list:
    """(braco, base de teste), uma vista por vez. O LAG nunca e testado com o LAG no treino."""
    known, name = {b['nome']: b for b in cfg['bracos']}, cfg['lag']['nome']
    every = [name, *cfg['bases_antigas']]
    for given, options, what in ((arms, known, 'Braco'), (folds, every, 'Base')):
        unknown = [x for x in given or [] if x not in options]
        if unknown:
            raise ValueError(f'{what} desconhecido(a): {", ".join(unknown)}. Opcoes: {", ".join(options)}')
    chosen = sorted((known[a] for a in arms or known), key=lambda b: b['vista'], reverse=True)
    return [(arm, fold) for arm in chosen for fold in folds or every if not (arm['com_lag'] and fold == name)]


def run_study(root, data_root, cfg, arms=None, seeds=None, folds=None, out=None) -> Path:
    """Treina braco x base de teste x semente, reaproveitando o que ja existe, e escreve as tabelas."""
    from .training_environment import TrainingEnvironmentLog
    root, out, name = Path(root), gg._path(root, out or cfg['output_root']), cfg['lag']['nome']
    seeds, jobs = [int(s) for s in (seeds or cfg['seeds'])], jobs_for(cfg, arms, folds)
    data, scale = prepare(root, data_root, cfg), None
    uses_lag = any(arm['com_lag'] or fold == name for arm, fold in jobs)
    if uses_lag:
        scale = check_scale(root, scale_items(root, data_root, cfg),
                            dt.read_marks(gg._path(root, cfg['discos_marcados'])), cfg)
        require_scale(scale, cfg)
    gg.check_resume(out, data, cfg)
    out.mkdir(parents=True, exist_ok=True)
    trained = list(dict.fromkeys(arm['nome'] for arm, _ in jobs))
    with TrainingEnvironmentLog(out, label='glaucoma_lag', seeds=seeds, bracos=trained):
        data['descartadas'].to_csv(out / 'descartadas.csv', index=False)
        data['usadas'].to_csv(out / 'bases_usadas.csv', index=False)
        (out / 'config_usada.json').write_text(json.dumps(gg._resumable_config(cfg), indent=2, ensure_ascii=False),
                                               encoding='utf8')
        splits, counts = {}, []
        for with_lag, fold in [(False, name)] + [(w, b) for b in cfg['bases_antigas'] for w in (False, True)]:
            split = splits[(fold, with_lag)] = split_for(data, fold, cfg, with_lag)
            split[['image_id', 'base', 'group', 'label', 'split']].to_csv(
                out / f'divisao_{fold}{"_COM_LAG" if with_lag else ""}.csv', index=False)
            counts.append(gg.split_counts(split).assign(teste=fold, lag_no_treino='sim' if with_lag else 'nao'))
        pd.concat(counts, ignore_index=True).to_csv(out / 'contagens.csv', index=False)
        frame = data['frame'] if uses_lag else data['frame'][data['frame'].base != name]
        opened, views = None, None
        for arm, fold in jobs:
            for seed in seeds:
                f = out / f'teste_{fold}' / f'seed_{seed}' / arm['nome'] / 'predictions.csv'
                if f.is_file():
                    continue
                if opened != arm['vista']:
                    opened, views = arm['vista'], None           # uma vista por vez na memoria
                    print(f'Vistas {opened} {cfg["tamanho"]} px', flush=True)
                    views = load_views(root, frame, opened, cfg)
                print(f'teste={fold} {arm["nome"]} seed={seed}', flush=True)
                p, info = ef.train_model(cfg, arm, views, splits[(fold, arm['com_lag'])], seed, TAREFA)
                f.parent.mkdir(parents=True, exist_ok=True)
                (f.parent / 'epocas.json').write_text(json.dumps(info), encoding='utf8')
                tmp = f.with_suffix('.tmp')                      # so vira predictions.csv se terminou de gravar
                p.assign(tarefa=TAREFA, fold=fold, braco=arm['nome']).to_csv(tmp, index=False)
                tmp.replace(f)
        write_tables(out, cfg, data, scale)
    return out
