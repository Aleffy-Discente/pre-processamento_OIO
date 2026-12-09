"""Experimento pareado: perturbações controladas e políticas comparadas na mesma entrada.

Não mede diagnóstico nem aceita artificialmente a imagem original como verdade clínica.
"""
import hashlib
import json
import math
from pathlib import Path

import cv2
import psutil
import numpy as np
import pandas as pd
from skimage.metrics import structural_similarity

from .adaptive import pipeline, status
from .benchmark import RSSMonitor, environment, run_case
from .data import load_config, load_row, load_samples, split_samples
from .quality import degrade, fov_mask, interior, letterbox




def load_paired_config(root):
    cfg = load_config(root)
    cfg['synthetic'] = json.loads((Path(root)/'config/paired_experiment.json').read_text(encoding='utf-8'))
    return cfg

def stable_seed(image_id, kind, level, seed):
    data = f'{image_id}:{kind}:{level}:{seed}'.encode('utf-8')
    return int.from_bytes(hashlib.sha256(data).digest()[:4], 'big')


def variants(rgb, ref_mask, cfg, image_id):
    yield 'original', 0, rgb
    exp = cfg['synthetic']
    for kind in exp['kinds']:
        for level in exp['levels']:
            yield kind, level, degrade(rgb, ref_mask, kind, level,
                                      stable_seed(image_id, kind, level, cfg['seed']))


def measures(reference, output, mask, ssim_size=192):
    m = interior(mask)
    if not np.any(m):
        return dict(ssim=float('nan'), psnr=float('nan'), mae=float('nan'), mse=float('nan'), valid_pixels=0)
    a, b = reference.astype(np.float32), output.astype(np.float32)
    delta = (a-b)[m]
    mse = float(np.mean(delta**2))
    mae = float(np.mean(np.abs(delta)))
    psnr = float(10*np.log10(255**2/mse)) if mse > 0 else float('inf')
    if max(reference.shape[:2]) > ssim_size:
        target = (ssim_size, ssim_size)
        ref_small = cv2.resize(reference, target, interpolation=cv2.INTER_AREA)
        out_small = cv2.resize(output, target, interpolation=cv2.INTER_AREA)
        m_small = cv2.resize(m.astype(np.uint8), target, interpolation=cv2.INTER_NEAREST) > 0
    else:
        ref_small, out_small, m_small = reference, output, m
    ssim_map = structural_similarity(ref_small, out_small, channel_axis=2, data_range=255, full=True)[1]
    return dict(ssim=float(ssim_map[m_small].mean()), psnr=psnr, mae=mae,
                mse=mse, valid_pixels=int(m.sum()))




def masked_mae(reference, output, mask):
    m = mask > 0
    if not m.any():
        return float('nan')
    diff = reference[m].astype(np.float32)-output[m].astype(np.float32)
    return float(np.abs(diff).mean())


def canonical_projection(image, mask, info, size):
    """Reprojeta uma saída para a mesma grade do enquadramento de entrada.

    Preserva coordenadas da captura original, mesmo que o recorte FOV mude
    após a degradação. Não realiza registro clínico nem recupera detalhes.
    """
    iw, ih = info['input_width'], info['input_height']
    rw, rh = info['roi_width'], info['roi_height']
    left, top = info['roi_left'], info['roi_top']
    rs = size/max(rw, rh)
    nw, nh = max(1, round(rw*rs)), max(1, round(rh*rs))
    px, py = (size-nw)//2, (size-nh)//2
    cs = size/max(iw, ih)
    cw, ch = max(1, round(iw*cs)), max(1, round(ih*cs))
    cx, cy = (size-cw)//2, (size-ch)//2
    ax = (iw/cw)*(nw/rw)
    ay = (ih/ch)*(nh/rh)
    transform = np.array([[ax, 0, px-left*(nw/rw)-ax*cx],
                          [0, ay, py-top*(nh/rh)-ay*cy]], np.float32)
    transformed = cv2.warpAffine(image, transform, (size,size),
                                  flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    transformed_mask = cv2.warpAffine(mask, transform, (size,size),
                                      flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    return transformed, transformed_mask


def _clean_outputs(rgb, cfg, method):
    state, outputs = pipeline(rgb, cfg, method)
    return state, {p: canonical_projection(img, state.mask, state.info, cfg['work_size'])[0]
                   for p, img, _, _ in outputs}


def run_experiment(root, cfg, subset='check', max_images=None):
    """Retorna tabelas não agregadas; o mesmo paciente deve ficar no mesmo conjunto.

    Em datasets sem identificador, a divisão por arquivo não evita variantes de captura
    entre conjuntos. Não usar como evidência de generalização clínica.
    """
    samples = split_samples(load_samples(root, cfg), cfg['seed'])
    if subset not in ('exploration', 'check'):
        raise ValueError('subset deve ser exploration ou check')
    chosen = samples[samples.subset == subset].copy()
    limit = cfg['synthetic']['max_images'] if max_images is None else max_images
    if limit and limit > 0:
        chosen = chosen.groupby('class', group_keys=False).head(max(1, int(math.ceil(limit/chosen['class'].nunique())))).head(limit)
    if chosen.empty:
        raise ValueError('Nenhuma imagem no conjunto selecionado.')
    methods = cfg['synthetic']['methods']
    profiles = cfg['synthetic']['profiles']
    rows, flags_rows = [], []
    for rec in chosen.to_dict('records'):
        original = load_row(root, rec)
        source_mask, _, _, _ = fov_mask(original, cfg)
        if source_mask.shape != original.shape[:2]:
            source_mask = cv2.resize(source_mask, (original.shape[1], original.shape[0]), interpolation=cv2.INTER_NEAREST)
        masks = {method: _clean_outputs(original, cfg, method) for method in methods}
        canonical_original, canonical_source_mask = letterbox(original, source_mask, cfg['work_size'])
        for kind, level, input_rgb in variants(original, source_mask, cfg, rec['image_id']):
            canonical_input, _ = letterbox(input_rgb, source_mask, cfg['work_size'])
            q_state, _ = pipeline(input_rgb, cfg, 'E05')
            flagrow = dict(image_id=rec['image_id'], source_class=rec['class'], subset=subset,
                           degradation=kind, level=level, **{f'flag_{k}': int(v) for k,v in q_state.initial_flags.items()})
            flagrow.update({f'metric_{k}': float(q_state.before[k])
                            for k in ('laplacian','p50','contrast','shade','white_fraction',
                                      'clipped_fraction','rgb_deviation')})
            flags_rows.append(flagrow)
            for method in methods:
                clean_state, clean_refs = masks[method]
                state, outputs = pipeline(input_rgb, cfg, method)
                label, reasons = status(state)
                geometry_changed = (state.info['crop_applied'] != clean_state.info['crop_applied']
                                    or state.info['roi_left'] != clean_state.info['roi_left']
                                    or state.info['roi_top'] != clean_state.info['roi_top']
                                    or state.info['roi_width'] != clean_state.info['roi_width']
                                    or state.info['roi_height'] != clean_state.info['roi_height'])
                _, clean_valid = canonical_projection(clean_state.base, clean_state.mask,
                                                      clean_state.info, cfg['work_size'])
                for profile, out, actions, branch_ms in outputs:
                    if profile not in profiles:
                        continue
                    projected, current_valid = canonical_projection(out, state.mask,
                                                                     state.info, cfg['work_size'])
                    mask = ((canonical_source_mask > 0) & (clean_valid > 0) & (current_valid > 0))
                    original_pixels = int((canonical_source_mask > 0).sum())
                    coverage = float(mask.sum()/max(1, original_pixels))
                    aligned = coverage >= 0.8
                    input_mae = masked_mae(canonical_original, canonical_input, mask) if aligned else float('nan')
                    if aligned:
                        metrics = measures(clean_refs[profile], projected, mask.astype(np.uint8),
                                           cfg['synthetic'].get('ssim_size', 192))
                        restoration_mae = masked_mae(canonical_original, projected, mask)
                        restoration_gain = input_mae-restoration_mae
                    else:
                        metrics = dict(ssim=float('nan'), psnr=float('nan'), mae=float('nan'),
                                       mse=float('nan'), valid_pixels=0)
                        restoration_mae = restoration_gain = float('nan')
                    rows.append(dict(image_id=rec['image_id'], source_class=rec['class'], subset=subset,
                                     degradation=kind, level=level, method=method, profile=profile,
                                     aligned=aligned, coverage=coverage,
                                     input_mae=input_mae, restoration_mae=restoration_mae,
                                     restoration_gain=restoration_gain,
                                     geometry_changed=geometry_changed,
                                     status=label, review_reasons=reasons,
                                     common_actions=';'.join(state.actions), specific_actions=';'.join(actions),
                                     common_ms=state.common_ms, branch_ms=branch_ms, **metrics))
    return pd.DataFrame(rows), pd.DataFrame(flags_rows)


def summarise(metrics, flags_table):
    numeric = (metrics.groupby(['method', 'profile', 'degradation', 'level'], dropna=False)
               .agg(n=('image_id', 'nunique'), aligned_fraction=('aligned', 'mean'),
                    median_ssim=('ssim', 'median'), median_mae=('mae', 'median'),
                    median_psnr=('psnr', 'median'),
                    median_restoration_gain=('restoration_gain', 'median'),
                    median_input_mae=('input_mae', 'median'),
                    median_restoration_mae=('restoration_mae', 'median'),
                    median_coverage=('coverage', 'median'),
                    geometry_changed_fraction=('geometry_changed', 'mean'),
                    median_common_ms=('common_ms', 'median'))
               .reset_index())
    # Em dados sintéticos a condição de entrada é conhecida. Só há rótulos de perturbação.
    checks=[]
    expected = {'blur': 'blur', 'dark': 'dark', 'contrast': 'low_contrast',
                'shade': 'uneven', 'glare': 'glare_candidate'}
    for kind, flag in expected.items():
        temp = flags_table[flags_table.degradation == kind]
        if len(temp):
            checks.append(dict(degradation=kind, flag=flag, detection_rate=float(temp['flag_'+flag].mean()),
                               n=len(temp)))
    for flag in ('blur', 'dark', 'low_contrast', 'uneven', 'glare_candidate', 'color_candidate'):
        temp = flags_table[flags_table.degradation == 'original']
        if len(temp):
            checks.append(dict(degradation='original', flag=flag, detection_rate=float(temp['flag_'+flag].mean()),
                               n=len(temp)))
    return numeric, pd.DataFrame(checks)


def propose_quality_thresholds(flags_table, cfg):
    """Busca apenas limiares experimentais com degradação sintética conhecida.

    Imagens originais NÃO são controles anotados de qualidade clínica. Os
    limiares propostos não devem ser aplicados automaticamente.
    """
    definitions = [
        ('blur','laplacian','low','blur_min'),
        ('dark','p50','low','dark_p50'),
        ('contrast','contrast','low','contrast_min'),
        ('shade','shade','high','shade_min'),
        ('glare','white_fraction','high','glare_fraction'),
    ]
    candidates = []
    for degradation, key, direction, config_key in definitions:
        positive = flags_table.loc[flags_table.degradation == degradation, 'metric_'+key].dropna().to_numpy()
        negative = flags_table.loc[flags_table.degradation == 'original', 'metric_'+key].dropna().to_numpy()
        if len(positive) == 0 or len(negative) == 0:
            continue
        values = np.concatenate([positive,negative])
        distinct = np.unique(np.quantile(values, np.linspace(0,1,min(101,len(values)+1))))
        # Incluir alternativas acima/abaixo dos extremos sem alegar generalização.
        epsilon = max(1e-8, float(np.ptp(values))*1e-4)
        options = np.unique(np.concatenate(([distinct[0]-epsilon],distinct,[distinct[-1]+epsilon])))
        best = None
        for threshold in options:
            if direction == 'low':
                sensitivity = float((positive < threshold).mean())
                specificity = float((negative >= threshold).mean())
            else:
                sensitivity = float((positive > threshold).mean())
                specificity = float((negative <= threshold).mean())
            score = .5*(sensitivity+specificity)
            # Critério secundário: preservar especificidade em caso de empate.
            if best is None or (score,specificity) > (best[0],best[2]):
                best = (score,sensitivity,specificity,float(threshold))
        candidates.append(dict(degradation=degradation,metric=key,direction=direction,
              config_key=config_key,current_value=cfg['quality'][config_key],
              suggested_value=best[3],synthetic_sensitivity=best[1],
              original_specificity_proxy=best[2],balanced_accuracy_proxy=best[0],
              n_degraded=len(positive),n_original=len(negative),
              warning='Não aplicar sem revisão; controles originais sem avaliação clínica.'))
    return pd.DataFrame(candidates)


def cpu_telemetry():
    """Leituras disponíveis no sistema, sem depender de sensor específico."""
    frequency = temperature = float('nan')
    try:
        current = psutil.cpu_freq()
        if current is not None:
            frequency = float(current.current)
    except (OSError, AttributeError, RuntimeError):
        pass
    try:
        sensors = psutil.sensors_temperatures()
        for key, entries in sensors.items():
            if any(word in key.lower() for word in ('cpu', 'thermal', 'soc', 'core')) and entries:
                temperature = float(entries[0].current)
                break
    except (OSError, AttributeError, RuntimeError):
        pass
    return dict(cpu_freq_mhz=frequency, cpu_temp_c=temperature)


def benchmark_subset(root, cfg, subset='check'):
    samples = split_samples(load_samples(root, cfg), cfg['seed'])
    samples = samples[samples.subset == subset].head(cfg['synthetic']['benchmark_images'])
    rows = []
    methods = ['B00_minimal', 'E00', 'E01', 'E02', 'E03', 'E04', 'E05', 'E04_redundant']
    for rec in samples.to_dict('records'):
        rgb = load_row(root, rec)
        for method in methods:
            for _ in range(cfg['benchmark']['warmup']):
                run_case(rgb, cfg, method)
        for repetition in range(cfg['synthetic']['benchmark_repeats']):
            # Ordem alternada e determinística para reduzir viés de aquecimento.
            order = methods.copy()
            np.random.default_rng(stable_seed(rec['image_id'], 'benchmark', repetition, cfg['seed'])).shuffle(order)
            for method in order:
                with RSSMonitor(cfg['benchmark']['rss_interval_ms']) as mem:
                    result = run_case(rgb, cfg, method)
                telemetry = cpu_telemetry()
                rows.append(dict(image_id=rec['image_id'], method=method, repetition=repetition,
                                 **result, **telemetry, peak_rss_mib=mem.peak_mib,
                                 delta_rss_mib=mem.delta_mib))
    return pd.DataFrame(rows)


def benchmark_summary(rows):
    if rows.empty:
        return pd.DataFrame()
    return (rows.groupby('method').agg(n=('total_ms', 'count'),
               p50_ms=('total_ms', 'median'), p95_ms=('total_ms', lambda x: float(np.percentile(x, 95))),
               peak_rss_mib=('peak_rss_mib', 'max'), max_delta_rss_mib=('delta_rss_mib', 'max'),
               median_cpu_temp_c=('cpu_temp_c','median'),
               median_cpu_freq_mhz=('cpu_freq_mhz','median'))
            .reset_index().sort_values('p50_ms'))


def technical_shortlist(rows, benchmark_table):
    """Frente de Pareto somente para métricas técnicas, nunca clínicas.

    Busca não dominados por recuperação da imagem original, latência e cobertura.
    Métodos com cobertura insuficiente são sinalizados, mas não descartados
    da avaliação posterior de lesões ou dos modelos de IA.
    """
    subset = rows[rows.degradation != 'original']
    if subset.empty:
        return pd.DataFrame()
    summary = (subset.groupby(['method','profile'])
               .agg(n=('image_id','count'), valid_fraction=('aligned','mean'),
                    median_mae=('mae','median'), median_ssim=('ssim','median'),
                    median_restoration_gain=('restoration_gain','median'),
                    median_coverage=('coverage','median'),
                    geometry_changed_fraction=('geometry_changed','mean')).reset_index())
    summary['status'] = 'benchmark_pendente'
    if benchmark_table.empty:
        return summary
    summary = summary.merge(benchmark_table[['method','p50_ms']], on='method', how='left')
    # Restrições técnicas mínimas explícitas; não são limites clínicos.
    summary['status'] = 'cobertura_insuficiente'
    acceptable = (summary.valid_fraction >= .8) & (summary.median_coverage >= .8) & summary.p50_ms.notna()
    for profile in summary.profile.unique():
        indices = summary.index[(summary.profile == profile) & acceptable]
        for index in indices:
            current = summary.loc[index]
            others = summary.loc[indices]
            dominates = ((others.median_restoration_gain >= current.median_restoration_gain) &
                         (others.p50_ms <= current.p50_ms) &
                         (others.median_coverage >= current.median_coverage) &
                         ((others.median_restoration_gain > current.median_restoration_gain) |
                          (others.p50_ms < current.p50_ms) |
                          (others.median_coverage > current.median_coverage)))
            summary.loc[index,'status'] = ('prioridade_tecnica_pareto' if not dominates.any()
                                           else 'dominado_nas_metricas_tecnicas')
    return summary


def export(root, cfg, subset='check', max_images=None, do_benchmark=True):
    root = Path(root)
    folder = root/'results'/cfg['dataset']['name']/'paired'/subset
    folder.mkdir(parents=True, exist_ok=True)
    metrics, flags_data = run_experiment(root, cfg, subset, max_images)
    aggregate, detection = summarise(metrics, flags_data)
    metrics.to_csv(folder/'image_metrics.csv', index=False)
    flags_data.to_csv(folder/'quality_flags.csv', index=False)
    aggregate.to_csv(folder/'comparison.csv', index=False)
    detection.to_csv(folder/'quality_checks.csv', index=False)
    thresholds = (propose_quality_thresholds(flags_data, cfg) if subset == 'exploration'
                  else pd.DataFrame())
    if subset == 'exploration':
        thresholds.to_csv(folder/'thresholds_for_review.csv', index=False)
    bench = pd.DataFrame()
    if do_benchmark:
        bench = benchmark_subset(root, cfg, subset)
        bench.to_csv(folder/'benchmark_raw.csv', index=False)
        benchmark_summary(bench).to_csv(folder/'benchmark_summary.csv', index=False)
    else:
        for name in ('benchmark_raw.csv','benchmark_summary.csv'):
            (folder/name).unlink(missing_ok=True)
    shortlist = technical_shortlist(metrics, benchmark_summary(bench))
    shortlist.to_csv(folder/'triagem_tecnica.csv', index=False)
    metadata = dict(dataset=cfg['dataset']['name'], subset=subset, seed=cfg['seed'],
                    input_images=int(metrics.image_id.nunique()), synthetic_levels=cfg['synthetic']['levels'],
                    synthetic_kinds=cfg['synthetic']['kinds'], methods=cfg['synthetic']['methods'],
                    caveat='Sem classificação, sem validação clínica, nem análise de pacientes independentes.',
                    source='Código local extraído do repositório, experimento sintético pareado.',
                    environment=environment(), config=cfg)
    (folder/'metadata.json').write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')
    _make_report(folder, aggregate, detection, benchmark_summary(bench), metrics, shortlist, thresholds)
    return folder


def _make_report(folder, comparison, detection, bench, raw, shortlist, thresholds):
    # Não escolher vencedor por SSIM. A pontuação sintética mede robustez de imagem, não patologia.
    lines = ['# Relatório automático de avaliação preliminar', '',
             'Este relatório não identifica um método clinicamente superior.',
             'Há duas métricas distintas: estabilidade frente à saída limpa da mesma política,',
             'e recuperação em relação à retinografia original antes da degradação sintética.',
             'As duas versões são reprojetadas para as coordenadas da captura original.',
             'Isso mede estabilidade frente às degradações, não fidelidade ao original bruto.',
             'Cobertura abaixo de 80% descarta a comparação de recuperação; avalie também',
             '`geometry_changed_fraction` e `median_coverage` em comparison.csv.',
             '', '## Resumo por método e perfil', '']
    sub = comparison[(comparison.degradation != 'original') & (comparison.aligned_fraction >= 0.8)]
    if len(sub):
        avg = (sub.groupby(['method', 'profile'])
               .agg(median_of_mae=('median_mae', 'median'), median_of_ssim=('median_ssim', 'median'),
                    combinations=('degradation', 'count')).reset_index())
        lines.append(avg.to_string(index=False, float_format=lambda v: f'{v:.4f}'))
    else:
        lines.append('Não há comparações alinhadas suficientes.')
    lines.extend(['', '## Triagem técnica preliminar', '',
                  'Frente de Pareto com maior ganho de recuperação, menor p50 e maior cobertura. Não é validação clínica.',
                  'Ganho positivo significa MAE menor em relação à captura sintética degradada.',
                  'Métodos dominados devem permanecer no CSV para análise posterior.',
                  '', shortlist.to_string(index=False, float_format=lambda v: f'{v:.4f}')
                  if len(shortlist) else 'Não há métricas para triagem.',
                  '', '## Indicadores de qualidade', '', detection.to_string(index=False),
                  '', '## Custo computacional', ''])
    lines.append(bench.to_string(index=False) if len(bench) else 'Benchmark não executado.')
    misalign = raw[~raw.aligned]
    lines.extend(['', f'Linhas com cobertura insuficiente: {len(misalign)} de {len(raw)}.', '',
                  '## Como filtrar candidatos', '',
                  '1. Elimine falhas geométricas, inconsistências e correções que amplificam artefatos.',
                  '2. Priorize E05 e E04; mantenha E00 como referência mínima e E03 como controle fixo.',
                  '3. Compare p50, p95 e RSS no Raspberry Pi 4 de 2 GB.',
                  '4. Não descarte E04 pelo SSIM. Faça comparação diagnóstica com modelos treinados',
                  '   sob protocolos equivalentes, em conjunto externo independente.',
                  '5. A ausência de IDs de paciente no Gondar impede atestar independência clínica.', ''])
    (folder/'RELATORIO.md').write_text('\n'.join(lines), encoding='utf-8')
