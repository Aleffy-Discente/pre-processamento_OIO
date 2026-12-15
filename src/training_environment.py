"""Registro do ambiente de treinamento (Prioridade A2 do plano de melhoria).

Grava GPU, versoes de PyTorch/CUDA, duracao e pico de VRAM em
``<resultados>/ambiente_treino_<label>_<data>.json``. Isso melhora a
rastreabilidade; nao altera o treinamento nem a qualidade diagnostica.

Fica fora de ``gondar_multiclass_train.py`` de proposito: aquele arquivo entra na
impressao digital do pre-processamento, e altera-lo invalidaria a reutilizacao da
semente 42 ao treinar 43 e 44.
"""
from __future__ import annotations

import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter


def collect_environment():
    info = dict(python=platform.python_version(), platform=platform.platform(),
                machine=platform.machine(), logical_cpus=os.cpu_count())
    try:
        import psutil
        info['ram_mib'] = round(psutil.virtual_memory().total / 2**20)
    except ImportError:
        pass
    try:
        import torch
        info['torch'] = torch.__version__
        info['cuda_available'] = bool(torch.cuda.is_available())
        info['torch_cuda_build'] = torch.version.cuda
        info['cudnn'] = torch.backends.cudnn.version() if torch.backends.cudnn.is_available() else None
        if torch.cuda.is_available():
            idx = torch.cuda.current_device()
            props = torch.cuda.get_device_properties(idx)
            info['gpu_name'] = props.name
            info['gpu_total_vram_mib'] = round(props.total_memory / 2**20)
        try:
            import torchvision
            info['torchvision'] = torchvision.__version__
        except ImportError:
            info['torchvision'] = None
    except ImportError:
        info['torch'] = None
        info['cuda_available'] = False
    if not info.get('cuda_available'):
        info['gpu_warning'] = ('CUDA nao detectado: o treino vai rodar na CPU. Se a maquina tem GPU NVIDIA, '
                               'instale o PyTorch com CUDA conforme pytorch.org/get-started/locally/.')
    return info


class TrainingEnvironmentLog:
    """Context manager que grava o ambiente antes e a duracao/VRAM depois."""

    def __init__(self, output: Path, label: str, **extra):
        self.output = Path(output)
        self.label = label
        self.extra = extra
        self.info = collect_environment()

    def __enter__(self):
        self.started = datetime.now(timezone.utc)
        self.t0 = perf_counter()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.reset_peak_memory_stats()
        except ImportError:
            pass
        if self.info.get('gpu_warning'):
            print('AVISO:', self.info['gpu_warning'], flush=True)
        else:
            print(f"GPU: {self.info.get('gpu_name')} | torch {self.info.get('torch')} | CUDA {self.info.get('torch_cuda_build')}",
                  flush=True)
        return self

    def __exit__(self, exc_type, exc, tb):
        record = dict(self.info, **{k: list(v) if isinstance(v, (list, tuple)) else v for k, v in self.extra.items()})
        record['started_utc'] = self.started.isoformat(timespec='seconds')
        record['duration_s'] = round(perf_counter() - self.t0, 1)
        record['finished_ok'] = exc_type is None
        if exc is not None:
            record['error'] = f'{exc_type.__name__}: {exc}'
        try:
            import torch
            if torch.cuda.is_available():
                record['peak_vram_allocated_mib'] = round(torch.cuda.max_memory_allocated() / 2**20)
                record['peak_vram_reserved_mib'] = round(torch.cuda.max_memory_reserved() / 2**20)
        except ImportError:
            pass
        self.output.mkdir(parents=True, exist_ok=True)
        stamp = self.started.strftime('%Y%m%dT%H%M%SZ')
        (self.output / f'ambiente_treino_{self.label}_{stamp}.json').write_text(
            json.dumps(record, indent=2, ensure_ascii=False), encoding='utf8')
        return False
