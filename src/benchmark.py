"""Benchmark sequencial de políticas sem inferência ou acesso ao disco durante a medição."""
from time import perf_counter
from threading import Thread, Event
import os, platform, random
import cv2
import numpy as np
import pandas as pd
import psutil
from .adaptive import pipeline, common, specific, METHODS
from .data import PROFILES, load_row
from .quality import letterbox
from .preprocessing import normalize


class RSSMonitor:
    def __init__(self, interval_ms=5):
        self.proc = psutil.Process(os.getpid())
        self.interval = interval_ms/1000
    def __enter__(self):
        self.start = self.peak = self.proc.memory_info().rss
        self.stop = Event()
        def loop():
            while not self.stop.wait(self.interval):
                self.peak = max(self.peak, self.proc.memory_info().rss)
        self.worker = Thread(target=loop, daemon=True)
        self.worker.start()
        return self
    def __exit__(self, *exc):
        self.peak = max(self.peak, self.proc.memory_info().rss)
        self.stop.set()
        self.worker.join()
    @property
    def peak_mib(self):
        return self.peak/2**20
    @property
    def delta_mib(self):
        return (self.peak-self.start)/2**20


def run_case(rgb, cfg, method):
    t = perf_counter()
    times = {}
    if method == 'B00_minimal':
        img, _ = letterbox(rgb, np.ones(rgb.shape[:2], np.uint8), cfg['work_size'])
        common_total = (perf_counter()-t)*1000
        begin = perf_counter()
        tensor = normalize(img)
        del tensor, img
        times = {p: 0.0 for p in PROFILES}
        times[PROFILES[0]] = (perf_counter()-begin)*1000
    elif method == 'E04_redundant':
        common_total = 0
        for profile in PROFILES:
            state = common(rgb, cfg, 'E04')
            common_total += state.common_ms
            begin = perf_counter()
            img, _ = specific(state, cfg, profile, adaptive=True)
            tensor = normalize(img)
            del tensor, img, state
            times[profile] = (perf_counter()-begin)*1000
    else:
        state, outputs = pipeline(rgb, cfg, method)
        common_total = state.common_ms
        for profile, img, actions, elapsed in outputs:
            begin = perf_counter()
            tensor = normalize(img)
            del tensor, img
            times[profile] = elapsed+(perf_counter()-begin)*1000
    return dict(total_ms=(perf_counter()-t)*1000, common_ms=common_total,
                **{f'{p}_ms': times[p] for p in PROFILES})


def verify_sharing(rgb, cfg):
    state, outputs = pipeline(rgb, cfg, 'E04')
    for p, img, actions, _ in outputs:
        other = common(rgb, cfg, 'E04')
        expected, acts = specific(other, cfg, p, adaptive=True)
        if not np.array_equal(img, expected) or actions != acts:
            return False
    return True


def benchmark(root, cfg, samples):
    b = cfg['benchmark']
    methods = ['B00_minimal', *METHODS, 'E04_redundant']
    rows = []
    rng = random.Random(cfg['seed'])
    first = load_row(root, samples.iloc[0])
    assert verify_sharing(first, cfg), 'Saídas compartilhadas e redundantes divergiram.'
    for _ in range(b['warmup']):
        for method in methods:
            run_case(first, cfg, method)
    for row in samples.to_dict('records'):
        rgb = load_row(root, row)
        for rep in range(b['repeats']):
            order = methods.copy()
            rng.shuffle(order)
            for method in order:
                with RSSMonitor(b['rss_interval_ms']) as mem:
                    measured = run_case(rgb, cfg, method)
                rows.append(dict(image_id=row['image_id'], source_class=row['class'], repeat=rep,
                                 method=method, **measured, rss_peak_mib=mem.peak_mib,
                                 rss_delta_mib=mem.delta_mib))
    return pd.DataFrame(rows)


def environment():
    return dict(platform=platform.platform(), machine=platform.machine(),
                processor=platform.processor(), logical_cpus=os.cpu_count(),
                opencv=cv2.__version__, opencv_threads=cv2.getNumThreads(),
                numpy=np.__version__, python=platform.python_version(),
                ram_mib=psutil.virtual_memory().total/2**20)
