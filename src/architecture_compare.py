"""Ablacao pareada: mesma etapa comum para HIBRIDO e TRES_PERFIS.

Nao existe escolha clinica automatica por SSIM/PSNR. Este modulo mede apenas
robustez fotografica, cobertura, frequencia de acionamento e custo computacional.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import random
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

from .adaptive import common, specific, status
from .data import PROFILES, load_config, load_row, load_samples, split_samples
from .quality import fov_mask, letterbox
from .preprocessing import normalize
from .paired_experiment import canonical_projection, measures, masked_mae, stable_seed, cpu_telemetry
from .benchmark import RSSMonitor, environment

POLICY_NAMES = {
    'GEOMETRY': 'Campo retiniano e tamanho, sem correcao fotometrica',
    'COMMON': 'Etapa comum adaptativa uma vez, sem perfis',
    'HYBRID': 'Etapa comum adaptativa e perfis ativados por indicadores',
    'ALWAYS3': 'A mesma etapa comum e tres perfis especificos fixos',
    'ALWAYS3_REDUNDANT': 'Tres execucoes independentes da mesma etapa comum + perfis fixos',
    'LEGACY_FIXED': 'E03 anterior: etapa comum fixa e tres perfis fixos'
}


def load_arch_config(root: Path):
    root = Path(root)
    cfg = load_config(root)
    path = root / 'config/architecture_comparison.json'
    arch = json.loads(path.read_text(encoding='utf8'))
    if set(arch['policies']) - POLICY_NAMES.keys():
        raise ValueError('Politica nao conhecida na configuracao de comparacao.')
    if set(arch['profiles']) != set(PROFILES):
        raise ValueError('Os perfis devem cobrir dr, glaucoma e amd.')
    cfg['arch_comp'] = arch
    return cfg


def _profile_result(state, cfg, profile, use_specific, adaptive):
    if not use_specific:
        return state.image, []
    return specific(state, cfg, profile, adaptive=adaptive)


def evaluate_policy(rgb, cfg, policy):
    """Retorna (estado_base, saidas), sem receber rotulos de doenca.

    As saidas sao criadas uma a uma; a interface nao precisa manter tres tensores
    de inferencia simultaneamente. A politica redundante recomputa a etapa comum.
    """
    if policy not in POLICY_NAMES:
        raise ValueError(policy)
    mode = 'E01' if policy == 'GEOMETRY' else 'E03' if policy == 'LEGACY_FIXED' else 'E05'
    start = perf_counter()
    original = common(rgb, cfg, mode)
    outputs = []
    total_common_ms = original.common_ms
    for index, profile in enumerate(PROFILES):
        state = original
        if policy == 'ALWAYS3_REDUNDANT' and index:
            state = common(rgb, cfg, 'E05')
            total_common_ms += state.common_ms
        t = perf_counter()
        if policy in ('HYBRID',):
            image, actions = _profile_result(state, cfg, profile, True, True)
        elif policy in ('ALWAYS3', 'ALWAYS3_REDUNDANT', 'LEGACY_FIXED'):
            image, actions = _profile_result(state, cfg, profile, True, False)
        else:
            image, actions = _profile_result(state, cfg, profile, False, False)
        branch_ms = (perf_counter() - t) * 1000
        outputs.append(dict(profile=profile, image=image, specific_actions=tuple(actions),
                            branch_ms=branch_ms, common_actions=tuple(state.actions)))
    return original, outputs, total_common_ms, (perf_counter()-start)*1000


def _select_rows(root, cfg, subset, max_images):
    samples = split_samples(load_samples(root, cfg), cfg['seed'])
    chosen = samples[samples['subset'] == subset].copy()
    if chosen.empty:
        raise ValueError('Sem amostras no subconjunto '+subset)
    if max_images is not None and max_images > 0:
        groups = chosen.groupby('class', sort=True, group_keys=False)
        each = max(1, int(math.ceil(max_images / len(groups))))
        chosen = groups.head(each).head(max_images)
    return chosen


def _fixed_seed(image_id, kind, level, seed):
    return stable_seed(image_id, kind, level, seed)


def _variants(original, original_mask, cfg, image_id):
    from .quality import degrade
    yield 'original', 0, original
    for kind in cfg['arch_comp']['degradations']:
        for level in cfg['arch_comp']['levels']:
            yield kind, level, degrade(original, original_mask, kind, level,
                                      _fixed_seed(image_id, kind, level, cfg['seed']))


def _project(state, image, size):
    return canonical_projection(image, state.mask, state.info, size)


def _reference(original, state, cfg):
    return _project(state, state.base, cfg['work_size'])


def analyze_images(root, cfg, subset, max_images=None):
    """Compara mesmas entradas e mesma referencia ANTES da degradacao.

    Variacoes da mesma retinografia nao sao consideradas observacoes independentes.
    """
    methods = cfg['arch_comp']['policies']
    images = _select_rows(root, cfg, subset, max_images)
    records = []
    decision_rows = []
    for rec in images.to_dict('records'):
        original = load_row(root, rec)
        mask, _, _, _ = fov_mask(original, cfg)
        if mask.shape != original.shape[:2]:
            mask = cv2.resize(mask, (original.shape[1], original.shape[0]), interpolation=cv2.INTER_NEAREST)
        orig_on_grid, original_mask = letterbox(original, mask, cfg['work_size'])
        # Saida sobre captura intacta: referencia de ESTABILIDADE de cada politica.
        original_outputs = {}
        for policy in methods:
            base_state, clean_outputs, _, _ = evaluate_policy(original, cfg, policy)
            original_outputs[policy] = {
                r['profile']: _project(base_state, r['image'], cfg['work_size'])
                for r in clean_outputs
            }
        for kind, level, modified in _variants(original, mask, cfg, rec['image_id']):
            degraded_grid, _ = letterbox(modified, mask, cfg['work_size'])
            for policy in methods:
                state, outputs, common_ms, _ = evaluate_policy(modified, cfg, policy)
                st, reasons = status(state)
                decision_rows.append(dict(image_id=rec['image_id'], source_class=rec['class'],
                    degradation=kind, level=level, policy=policy, review=st,
                    review_reasons=reasons, **{f'quality_{k}': int(v) for k, v in state.initial_flags.items()},
                    **{f'qc_{k}': float(state.before[k]) for k in
                       ('laplacian', 'p50', 'contrast', 'shade', 'white_fraction', 'rgb_deviation')}))
                for out in outputs:
                    profile = out['profile']
                    projected, processed_mask = _project(state, out['image'], cfg['work_size'])
                    clean_image, clean_mask = original_outputs[policy][profile]
                    valid = (original_mask > 0) & (clean_mask > 0) & (processed_mask > 0)
                    coverage = float(valid.sum() / max(1, (original_mask > 0).sum()))
                    aligned = coverage >= float(cfg['arch_comp']['min_coverage'])
                    if aligned:
                        stats = measures(clean_image, projected, valid.astype(np.uint8),
                                         int(cfg['arch_comp']['ssim_size']))
                        input_mae = masked_mae(orig_on_grid, degraded_grid, valid)
                        out_mae = masked_mae(orig_on_grid, projected, valid)
                        gain = input_mae - out_mae
                        # Mede alteracao fotometrica no MESMO enquadramento e na mesma grade.
                        # O efeito geometrico e registrado separadamente em coverage.
                        geom_base, _ = _project(state, state.base, cfg['work_size'])
                        original_change = masked_mae(geom_base, projected, valid) if kind == 'original' else float('nan')
                    else:
                        stats = {k: float('nan') for k in ('ssim', 'psnr', 'mae', 'mse')}
                        input_mae = out_mae = gain = original_change = float('nan')
                    records.append(dict(image_id=rec['image_id'], source_class=rec['class'],
                        subset=subset, policy=policy, profile=profile, degradation=kind, level=level,
                        coverage=coverage, aligned=aligned, input_mae=input_mae,
                        restoration_mae=out_mae, restoration_gain=gain,
                        original_change_mae=original_change,
                        stability_ssim=stats['ssim'], stability_mae=stats['mae'],
                        common_actions=';'.join(out['common_actions']),
                        specific_actions=';'.join(out['specific_actions']),
                        specific_applied=int(bool(out['specific_actions'])),
                        common_ms=common_ms, branch_ms=out['branch_ms'],
                        fov_reliable=int(state.info['fov_reliable']),
                        review=st))
    return pd.DataFrame(records), pd.DataFrame(decision_rows)


def summary_by_scenario(raw):
    """Agrega por fonte e tipo, nao soma niveis como pacientes independentes."""
    group = ['policy','profile','degradation','level']
    return raw.groupby(group).agg(
        n_images=('image_id','nunique'),
        alignment_fraction=('aligned','mean'),
        median_coverage=('coverage','median'),
        median_restoration_gain=('restoration_gain','median'),
        mean_restoration_gain=('restoration_gain','mean'),
        median_stability_ssim=('stability_ssim','median'),
        median_original_change_mae=('original_change_mae','median'),
        fraction_specific_applied=('specific_applied','mean')
    ).reset_index()


def _bootstrap_means(values, reps, rng):
    clean = np.asarray(values, dtype=float)
    clean = clean[np.isfinite(clean)]
    if len(clean) < 2:
        return (float('nan'), float('nan'))
    indices = rng.integers(0, len(clean), size=(reps, len(clean)))
    bs = clean[indices].mean(axis=1)
    return tuple(float(x) for x in np.quantile(bs, [.025, .975]))


def compare_paired(raw, cfg):
    """Bootstrap agrupado por imagem de origem; diferencas positivas favorecem A.

    Sinteticos nao sao evidencias clinicas. Nao gera ranking unico.
    """
    df = raw[raw.degradation != 'original'].copy()
    # primeiro resume cada origem. A unidade do bootstrap e a imagem, nao cada nivel.
    grouped = df.groupby(['image_id','policy','profile','degradation']).agg(
        mean_gain=('restoration_gain', 'mean'),
        mean_ssim=('stability_ssim','mean'),
        mean_coverage=('coverage','mean'),
        mean_applied=('specific_applied','mean')).reset_index()
    choices = [('HYBRID','ALWAYS3'),('HYBRID','COMMON'),('ALWAYS3','COMMON'),
               ('HYBRID','GEOMETRY'),('ALWAYS3','ALWAYS3_REDUNDANT')]
    rng = np.random.default_rng(int(cfg['arch_comp']['bootstrap_seed']))
    out = []
    for a,b in choices:
        left = grouped[grouped.policy == a]
        right = grouped[grouped.policy == b]
        compare = left.merge(right, on=['image_id','profile','degradation'],
                             suffixes=('_a','_b'), validate='one_to_one')
        for (profile, degradation), g in compare.groupby(['profile','degradation']):
            for key in ('mean_gain','mean_ssim','mean_coverage','mean_applied'):
                difference = (g[f'{key}_a']-g[f'{key}_b']).to_numpy(float)
                finite = difference[np.isfinite(difference)]
                lo, hi = _bootstrap_means(finite, int(cfg['arch_comp']['bootstrap_repeats']), rng)
                out.append(dict(policy_a=a, policy_b=b, profile=profile,
                    degradation=degradation, indicator=key, n_images=len(finite),
                    mean_delta=float(np.mean(finite)) if len(finite) else float('nan'),
                    ci95_low=lo, ci95_high=hi))
    return pd.DataFrame(out)


def _run_one_benchmark(rgb, cfg, policy):
    t0 = perf_counter()
    state, outputs, common_time, _ = evaluate_policy(rgb, cfg, policy)
    specific_count = 0
    for out in outputs:
        if out['specific_actions']:
            specific_count += 1
        # Normalizacao padronizada, nao substitui a normalizacao especifica do modelo.
        tensor = normalize(out['image'])
        del tensor
    return dict(total_ms=(perf_counter()-t0)*1000,
                common_ms=common_time, specific_profiles=specific_count)


def benchmark_policies(root, cfg, subset='exploration', max_images=None):
    limit = int(cfg['arch_comp']['benchmark_images']) if max_images is None else max_images
    chosen = _select_rows(root, cfg, subset, limit)
    methods = cfg['arch_comp']['policies']
    rng = random.Random(cfg['seed'])
    rows = []
    for rec in chosen.to_dict('records'):
        rgb = load_row(root, rec)
        for _ in range(int(cfg['arch_comp']['benchmark_warmup'])):
            for policy in methods:
                _run_one_benchmark(rgb, cfg, policy)
        for rep in range(int(cfg['arch_comp']['benchmark_repeats'])):
            order = methods.copy()
            rng.shuffle(order)
            for policy in order:
                with RSSMonitor(cfg['benchmark']['rss_interval_ms']) as mem:
                    result = _run_one_benchmark(rgb, cfg, policy)
                telemetry = cpu_telemetry()
                rows.append(dict(image_id=rec['image_id'], repetition=rep,
                                 policy=policy, **result,
                                 rss_peak_mib=mem.peak_mib, rss_delta_mib=mem.delta_mib,
                                 **telemetry))
    return pd.DataFrame(rows)


def summarize_benchmark(df):
    if df.empty:
        return pd.DataFrame()
    return df.groupby('policy').agg(
        n_images=('image_id','nunique'), n_runs=('total_ms','count'),
        p50_ms=('total_ms','median'),
        p95_ms=('total_ms',lambda x:float(np.percentile(x,95))),
        peak_rss_mib=('rss_peak_mib','max'),
        peak_rss_delta_mib=('rss_delta_mib','max'),
        mean_specific_profiles=('specific_profiles','mean'),
        median_temp_c=('cpu_temp_c','median')
    ).reset_index()


def diagnostic_template(raw):
    # Nunca deduzir negativo de uma pasta com outra doenca.
    unique = raw[['image_id', 'source_class','subset']].drop_duplicates().sort_values('image_id')
    unique = unique.rename(columns={'source_class':'source_folder'})
    for p in PROFILES:
        unique['confirmed_'+p] = ''
    unique['patient_id'] = ''
    unique['annotation_source'] = ''
    return unique


def _configuration_fingerprints(root):
    paths=['config/experiment.json','config/architecture_comparison.json']
    config=json.loads((Path(root)/'config/experiment.json').read_text(encoding='utf8'))
    paths.append(config['dataset']['samples'])
    return {p: hashlib.sha256((Path(root)/p).read_bytes()).hexdigest() for p in paths}


def freeze_configuration(root,cfg):
    """Congela as configuracoes APOS exploracao completa e ANTES do check."""
    root=Path(root)
    path=root/'results'/cfg['dataset']['name']/'architectures'/'exploration'
    metadata=path/'metadata.json'
    if not metadata.exists():
        raise RuntimeError('Primeiro execute a exploracao completa com --max-images 0.')
    snap=json.loads(metadata.read_text(encoding='utf8'))
    expected=len(_select_rows(root,cfg,'exploration',0))
    if int(snap.get('n_original',0)) != expected:
        raise RuntimeError('Exploracao foi reduzida; execute --max-images 0 antes de congelar.')
    saved=snap.get('config_fingerprints',{})
    if saved != _configuration_fingerprints(root):
        raise RuntimeError('Parametros mudaram apos exploracao. Reexecute o conjunto completo.')
    marker=path/'LOCKED_CONFIG.json'
    marker.write_text(json.dumps(dict(config_fingerprints=saved,
        n_images=expected, meaning='Congelado antes da verificacao'),indent=2),encoding='utf8')
    return marker


def _require_frozen(root,cfg):
    marker=Path(root)/'results'/cfg['dataset']['name']/'architectures'/'exploration'/'LOCKED_CONFIG.json'
    if not marker.exists():
        raise RuntimeError('Verificacao bloqueada: execute exploracao completa e congele as configuracoes.')
    lock=json.loads(marker.read_text(encoding='utf8'))
    if lock['config_fingerprints'] != _configuration_fingerprints(root):
        raise RuntimeError('Configuracoes alteradas apos congelamento. Nao avaliar check assim.')


def export(root, cfg, subset='exploration', max_images=None, benchmark=True):
    root = Path(root)
    if subset not in ('exploration','check'):
        raise ValueError('subset invalido')
    if subset=='check':
        _require_frozen(root,cfg)
    out = root/'results'/cfg['dataset']['name']/'architectures'/subset
    out.mkdir(parents=True, exist_ok=True)
    raw, decisions = analyze_images(root, cfg, subset, max_images)
    per = summary_by_scenario(raw)
    ci = compare_paired(raw, cfg)
    raw.to_csv(out/'image_metrics.csv',index=False)
    decisions.to_csv(out/'quality_decisions.csv',index=False)
    per.to_csv(out/'by_degradation.csv',index=False)
    ci.to_csv(out/'paired_comparisons_ci.csv',index=False)
    diagnostic_template(raw).to_csv(out/'labels_template.csv',index=False)
    b = pd.DataFrame()
    if benchmark:
        b = benchmark_policies(root,cfg,subset)
        b.to_csv(out/'benchmark_raw.csv',index=False)
        summarize_benchmark(b).to_csv(out/'benchmark_summary.csv',index=False)
    else:
        for filename in ('benchmark_raw.csv','benchmark_summary.csv'):
            (out/filename).unlink(missing_ok=True)
    snapshot = dict(dataset=cfg['dataset'], subset=subset,
                    target=cfg['arch_comp']['target_hardware'], config=cfg,
                    environment=environment(), n_original=int(raw.image_id.nunique()),
                    config_fingerprints=_configuration_fingerprints(root),
                    note='Resultados sintéticos e custo nao estabelecem qualidade diagnostica.')
    (out/'metadata.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2,default=str),encoding='utf8')
    _report(out,raw,per,ci,summarize_benchmark(b))
    return out


def _report(folder,raw,scenarios,comparisons,bench):
    count = raw.image_id.nunique()
    lines = ['# Comparacao de arquiteturas OIO+', '',
      f'Originais independentes por arquivo: {count}. Variantes sinteticas NAO sao amostras independentes.',
      '', '## O que as arquiteturas comparam', '',
      '| Codigo | Fluxo |', '| --- | --- |']
    lines += [f'| {k} | {v} |' for k,v in POLICY_NAMES.items()]
    lines += ['', 'HYBRID, ALWAYS3 e COMMON usam a MESMA etapa comum E05.',
      'ALWAYS3 aplica cada perfil quando o FOV e confiavel; se nao for, o codigo sinaliza a impossibilidade.',
      'ALWAYS3_REDUNDANT gera as mesmas saidas de ALWAYS3, repetindo a etapa comum tres vezes.',
      'LEGACY_FIXED reproduz E03 e nao isola o custo especifico.',
      '', '## Metricas e limites', '',
      'A medida primaria aqui e o comportamento por degradacao. Nao existe vencedor clinico por SSIM.',
      'Ganho de recuperacao positivo significa reducao do erro RGB; nao implica preservacao de lesoes.',
      'SSIM mede estabilidade relativa a saida limpa da MESMA politica.',
      'Intervalos de confianca reamostram imagens de origem, e nao niveis sinteticos.',
      'PSNR, SSIM e MAE nao justificam descartar tratamentos especificos de modo definitivo.',
      '', '## Resumo por tipo de degradacao', '',
      scenarios.to_string(index=False,float_format=lambda v:f'{v:.4f}'),
      '', '## Diferencas pareadas e intervalos de confianca', '',
      comparisons.to_string(index=False,float_format=lambda v:f'{v:.4f}'),
      '', '## Custo computacional', '',
      bench.to_string(index=False,float_format=lambda v:f'{v:.3f}') if len(bench) else 'Benchmark omitido.',
      '', '## Decisao pendente', '',
      '**Nenhuma arquitetura foi declarada superior clinicamente.**',
      'Para decidir: forneca rotulos por doenca comprovados, modele as politicas com treinamento comparavel,',
      'avalie em validacao e teste externos, e meca a inferencia TFLite no Raspberry Pi 4.',
      'Utilize scripts/avaliar_predicoes.py ao receber predicoes de modelos treinados.',
      'Nao interprete a classe de pasta Gondar como rotulos binarios das tres doencas.',
      '']
    (folder/'RELATORIO.md').write_text('\n'.join(lines),encoding='utf8')
