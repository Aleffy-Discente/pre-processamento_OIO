"""Benchmark do fluxo completo no equipamento alvo (Prioridade E do plano de melhoria).

Mede, por captura: leitura do arquivo, pre-processamento da politica, preparo dos
tensores, inferencia (3 modelos por perfil OU 1 modelo de tres vistas) e
pos-processamento, alem de memoria do processo (RSS de pico), memoria livre do
sistema, temperatura da CPU e estrangulamento termico do Raspberry Pi.

Pensado para o Raspberry Pi 4 Model B de 2 GB, mas roda em qualquer PC (os campos
especificos do Pi ficam vazios). Sem modelo, mede somente o pre-processamento e
marca ``inference=False``: isso NAO responde a viabilidade embarcada.

Formatos de registro aceitos (JSON):
- ``{"format": "per_profile", "input_range": "zero_one", "models": {"COMMON": {"dr": "a.tflite", ...}}}``
  (mesmo formato de config/model_registry_example.json);
- ``{"format": "multiview", "models": {"COMMON": "common.onnx"}}``: um modelo que recebe
  ``[1,3,3,H,W]`` normalizado como no treino (ImageNet), por exemplo o exportado por
  ``scripts/exportar_modelo_onnx.py``.
"""
from __future__ import annotations

import gc
import json
import os
import subprocess
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

from .benchmark import RSSMonitor, environment
from .data import PROFILES, read_rgb

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], np.float32)


def pi_status():
    """Temperatura e flags de estrangulamento; vazio fora do Raspberry Pi."""
    info = {}
    temp = Path('/sys/class/thermal/thermal_zone0/temp')
    if temp.is_file():
        try:
            info['cpu_temp_c'] = int(temp.read_text().strip()) / 1000
        except (ValueError, OSError):
            pass
    try:
        out = subprocess.run(['vcgencmd', 'get_throttled'], capture_output=True, text=True, timeout=2)
        if out.returncode == 0 and '=' in out.stdout:
            info['throttled_hex'] = out.stdout.strip().split('=')[1]
    except (OSError, subprocess.SubprocessError):
        pass
    model = Path('/proc/device-tree/model')
    if model.is_file():
        info['board'] = model.read_text(errors='ignore').strip('\x00').strip()
    return info


def system_available_mib():
    import psutil
    return psutil.virtual_memory().available / 2**20


class _Runner:
    """Envolve TFLite ou ONNX Runtime com a mesma interface minima."""

    def __init__(self, path: Path, threads: int):
        self.path = Path(path)
        if self.path.suffix == '.onnx':
            try:
                import onnxruntime as ort
            except ImportError as exc:
                raise RuntimeError('Instale onnxruntime para modelos .onnx.') from exc
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = int(threads)
            self.session = ort.InferenceSession(str(self.path), opts, providers=['CPUExecutionProvider'])
            self.input = self.session.get_inputs()[0]
            self.kind = 'onnx'
            self.shape = list(self.input.shape)
        else:
            from .tflite_predictions import _interpreter
            self.model = _interpreter(self.path, threads)
            self.detail = self.model.get_input_details()[0]
            self.kind = 'tflite'
            self.shape = list(self.detail['shape'])

    def run(self, tensor):
        if self.kind == 'onnx':
            return self.session.run(None, {self.input.name: tensor})[0]
        self.model.set_tensor(self.detail['index'], tensor)
        self.model.invoke()
        out = self.model.get_output_details()[0]
        return self.model.get_tensor(out['index'])


def _hw_from_shape(shape, default=224):
    dims = [d for d in shape[-3:] if isinstance(d, (int, np.integer)) and d > 3]
    return int(dims[-1]) if dims else default


def _single_tensor(image, runner, input_range):
    if runner.kind == 'tflite':
        from .tflite_predictions import _input_tensor
        return _input_tensor(image, runner.detail, input_range)
    size = _hw_from_shape(runner.shape)
    x = cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    x = (x - IMAGENET_MEAN) / IMAGENET_STD
    return x.transpose(2, 0, 1)[None].astype(np.float32)


def _multiview_tensor(images, size):
    views = []
    for img in images:
        x = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        views.append(((x - IMAGENET_MEAN) / IMAGENET_STD).transpose(2, 0, 1))
    return np.stack(views)[None].astype(np.float32)


def _softmax(v):
    v = np.asarray(v, np.float64).reshape(-1)
    e = np.exp(v - v.max())
    return e / e.sum()


def measure_capture(path: Path, cfg, policy, registry, root: Path, threads=2, loading='sequential', cache=None):
    """Executa UMA captura completa e devolve os tempos (ms)."""
    from .architecture_compare import evaluate_policy
    t0 = perf_counter()
    rgb = read_rgb(path)
    read_ms = (perf_counter() - t0) * 1000
    t = perf_counter()
    _, outputs, common_ms, _ = evaluate_policy(rgb, cfg, policy)
    preprocess_ms = (perf_counter() - t) * 1000
    images = {o['profile']: o['image'] for o in outputs}
    row = dict(read_ms=read_ms, preprocess_ms=preprocess_ms, common_ms=common_ms,
               load_ms=0.0, tensor_ms=0.0, inference_ms=0.0, postprocess_ms=0.0, inference=False)
    del rgb
    if registry is not None:
        fmt = registry.get('format', 'per_profile')
        entry = registry['models'][policy]
        paths = {p: root / entry[p] for p in PROFILES} if fmt == 'per_profile' else {'multiview': root / entry}
        outputs_raw = []
        for key, model_path in paths.items():
            t = perf_counter()
            runner = cache.get(model_path) if cache is not None else None
            if runner is None:
                runner = _Runner(model_path, threads)
                if loading == 'resident' and cache is not None:
                    cache[model_path] = runner
            row['load_ms'] += (perf_counter() - t) * 1000
            t = perf_counter()
            if fmt == 'per_profile':
                tensor = _single_tensor(images[key], runner, registry.get('input_range', 'zero_one'))
            else:
                tensor = _multiview_tensor([images[p] for p in PROFILES], _hw_from_shape(runner.shape))
            row['tensor_ms'] += (perf_counter() - t) * 1000
            t = perf_counter()
            outputs_raw.append(runner.run(tensor))
            row['inference_ms'] += (perf_counter() - t) * 1000
            del tensor
            if loading == 'sequential':
                del runner
                gc.collect()
        t = perf_counter()
        row['scores'] = json.dumps([np.round(_softmax(o), 4).tolist() for o in outputs_raw])
        row['postprocess_ms'] = (perf_counter() - t) * 1000
        row['inference'] = True
    row['total_ms'] = (perf_counter() - t0) * 1000
    return row


def run_benchmark(root: Path, cfg, images, policies, registry_path=None, repeats=3, warmup=1,
                  threads=2, loading='sequential'):
    root = Path(root)
    registry = json.loads(Path(registry_path).read_text(encoding='utf8')) if registry_path else None
    if registry:
        missing = set(policies) - set(registry['models'])
        if missing:
            raise ValueError('Registro sem modelo para: ' + str(sorted(missing)))
    cv2.setNumThreads(int(threads))
    rows = []
    for policy in policies:
        cache = {}
        for _ in range(int(warmup)):
            measure_capture(images[0], cfg, policy, registry, root, threads, loading, cache)
        for rep in range(int(repeats)):
            for path in images:
                status = pi_status()
                available_before = system_available_mib()
                with RSSMonitor(5) as mem:
                    r = measure_capture(path, cfg, policy, registry, root, threads, loading, cache)
                rows.append(dict(policy=policy, image=Path(path).name, repeat=rep, loading=loading,
                                 threads=threads, **r, rss_peak_mib=mem.peak_mib, rss_delta_mib=mem.delta_mib,
                                 system_available_before_mib=available_before,
                                 system_available_after_mib=system_available_mib(), **status))
        del cache
        gc.collect()
    return pd.DataFrame(rows)


def summarize(raw: pd.DataFrame, budget_ms=None, budget_mib=None):
    cols = ['read_ms', 'preprocess_ms', 'load_ms', 'tensor_ms', 'inference_ms', 'postprocess_ms', 'total_ms']
    g = raw.groupby(['policy', 'loading'])
    summary = g[cols].median().add_suffix('_median')
    summary['total_ms_p95'] = g.total_ms.quantile(0.95)
    summary['rss_peak_mib_max'] = g.rss_peak_mib.max()
    summary['system_available_min_mib'] = g.system_available_after_mib.min()
    summary['n'] = g.size()
    summary['inference_measured'] = g.inference.all()
    if 'cpu_temp_c' in raw:
        summary['cpu_temp_max_c'] = g.cpu_temp_c.max()
    summary = summary.reset_index()
    if budget_ms:
        summary['within_time_budget'] = summary.total_ms_p95 <= float(budget_ms)
    if budget_mib:
        summary['within_memory_budget'] = summary.rss_peak_mib_max <= float(budget_mib)
    return summary


def write_report(out: Path, raw, summary, env, registry_path):
    out.mkdir(parents=True, exist_ok=True)
    raw.to_csv(out / 'fluxo_completo_bruto.csv', index=False)
    summary.to_csv(out / 'fluxo_completo_resumo.csv', index=False)
    (out / 'ambiente.json').write_text(json.dumps(env, indent=2, ensure_ascii=False), encoding='utf8')
    board = env.get('board', '')
    lines = ['# Benchmark do fluxo completo', '',
             f'Equipamento: {board or env.get("platform", "")}. RAM total: {env.get("ram_mib", 0):.0f} MiB.',
             f'Modelos: {registry_path or "NENHUM (somente pre-processamento)"}.', '']
    if not registry_path:
        lines += ['**ATENCAO:** sem inferencia. Nao conclua viabilidade no Raspberry Pi com este resultado.', '']
    if 'Raspberry Pi 4' not in board:
        lines += ['**ATENCAO:** nao foi executado em Raspberry Pi 4; tempos nao representam o equipamento alvo.', '']
    lines += ['## Resumo (mediana; p95 do total)', '',
              summary.to_string(index=False, float_format=lambda v: f'{v:.1f}'), '',
              'Se `throttled_hex` for diferente de 0x0, houve limitacao termica ou de energia durante a medicao.']
    (out / 'RELATORIO.md').write_text('\n'.join(lines), encoding='utf8')


def device_environment():
    env = environment()
    env.update(pi_status())
    env['pid'] = os.getpid()
    return env
