"""Estudo multibase: leitura das bases harmonizadas, divisao com base de teste externa e custo."""
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def make_base(root: Path, name: str, labels, task='glaucoma', missing=0):
    (root / name / 'images').mkdir(parents=True)
    rows = []
    for i, y in enumerate(labels):
        f = f'{name.lower()}_{i:03d}.jpg'
        if i >= missing:
            cv2.imwrite(str(root / name / 'images' / f), np.full((16, 16, 3), 40, np.uint8))
        row = dict(image_id=f'{name}_{i}', file=f'images/{f}', dataset=name, orig_split='', orig_name=f,
                   camera='', glaucoma='', rdr='', amd='')
        row[task] = y
        rows.append(row)
    pd.DataFrame(rows).to_csv(root / name / 'labels.csv', index=False)


class ReadTests(unittest.TestCase):
    def test_reads_task_drops_missing_and_uncertain(self):
        from src.multibase import read_bases
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            make_base(root, 'ORIGA', [1, 0, 0, -1, 1], missing=1)
            make_base(root, 'ADAM', [1, 0], task='amd')
            f, report = read_bases(root, 'glaucoma', ['ORIGA', 'ADAM', 'NAO_EXISTE'])
        self.assertEqual(list(f.base.unique()), ['ORIGA'])
        self.assertEqual(len(f), 3)                       # 5 - 1 faltando - 1 suspeito
        self.assertEqual(set(f.label), {0, 1})
        r = report.set_index('base')
        self.assertEqual(int(r.loc['ORIGA', 'faltando']), 1)
        self.assertEqual(int(r.loc['ORIGA', 'incertos']), 1)
        self.assertEqual(int(r.loc['NAO_EXISTE', 'usadas']), 0)


class ExcludeTest(unittest.TestCase):
    def test_exclude_split(self):
        from src.multibase import read_bases
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            make_base(root, 'REFUGE', [1, 0, 1, 0])
            L = pd.read_csv(root / 'REFUGE' / 'labels.csv'); L['orig_split'] = ['train', 'val', 'val', 'test']
            L.to_csv(root / 'REFUGE' / 'labels.csv', index=False)
            f, _ = read_bases(root, 'glaucoma', ['REFUGE'], {'REFUGE': ['val']})
        self.assertEqual(len(f), 2)


class StudySmokeTest(unittest.TestCase):
    def test_run_study_two_bases(self):
        import json
        from unittest.mock import patch
        import torch
        from src import glaucoma_binary as gb
        from src import multibase as mb
        class Tiny(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.f = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 1))
            def forward(self, x):
                return self.f(x)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            make_base(root, 'ORIGA', [1, 0] * 6)
            make_base(root, 'PAPILA', [1, 0] * 6)
            cfg = json.loads((ROOT / 'config/multibase.json').read_text(encoding='utf8'))
            cfg.update(tasks=['glaucoma'], seeds=[42], epochs=1, batch_size=4, input_size=32, bootstrap_repeats=5,
                       output_root=str(root / 'out'), cache_dir=str(root / 'cache'),
                       bases={'glaucoma': ['ORIGA', 'PAPILA']}, policies={'glaucoma': ['COMMON', 'HYBRID']})
            with patch.object(gb, 'create_model', side_effect=lambda *a, **k: Tiny()), \
                 patch.object(gb, 'render_view', side_effect=lambda rgb, cfg, policy, size, **k: cv2.resize(rgb, (size, size))), \
                 patch.object(mb, 'measure_cost', return_value=pd.DataFrame(dict(policy=['COMMON', 'HYBRID'], ms_median=[1., 2.], ms_vs_common=[1., 2.]))):
                out = mb.run_study(ROOT, root, cfg)
            pts = pd.read_csv(out / 'pontos_de_operacao.csv')
            self.assertEqual(set(pts.fold), {'ORIGA', 'PAPILA'})
            self.assertEqual(set(pts.policy), {'COMMON', 'HYBRID'})
            self.assertIn('ms_vs_common', (out / 'RELATORIO.md').read_text(encoding='utf8'))


class SplitTests(unittest.TestCase):
    def frame(self):
        rows = []
        for base in ('A', 'B', 'C'):
            for i in range(40):
                rows.append(dict(image_id=f'{base}{i}', base=base, label=int(i < 10)))
        return pd.DataFrame(rows)

    def test_external_fold(self):
        from src.multibase import external_split
        f = external_split(self.frame(), 'B', seed=1)
        self.assertTrue((f[f.base == 'B'].split == 'test').all())
        rest = f[f.base != 'B']
        self.assertEqual(set(rest.split), {'train', 'validation'})
        for _, g in rest[rest.split == 'validation'].groupby('base'):
            self.assertGreater(g.label.sum(), 0)

    def test_single_base_uses_internal_split(self):
        from src.multibase import external_split
        f = external_split(self.frame()[lambda x: x.base == 'A'], None, seed=1)
        self.assertEqual(set(f.split), {'train', 'validation', 'test'})
        self.assertGreater(f[f.split == 'test'].label.sum(), 0)

    def test_folds(self):
        from src.multibase import folds
        self.assertEqual(folds(['A', 'B', 'C']), ['A', 'B', 'C'])
        self.assertEqual(folds(['A']), [None])


class ProfileViewTest(unittest.TestCase):
    def test_render_view_profile(self):
        from src.architecture_compare import load_arch_config
        from src.glaucoma_binary import render_view
        from tests.test_optic_disc import synthetic_retina
        cfg = load_arch_config(ROOT)
        for prof in ('dr', 'amd', 'glaucoma'):
            v = render_view(synthetic_retina(), cfg, 'HYBRID', 48, profile=prof)
            self.assertEqual(v.shape, (48, 48, 3))


class CostTest(unittest.TestCase):
    def test_cost_table(self):
        from src.architecture_compare import load_arch_config
        from src.multibase import measure_cost
        from tests.test_optic_disc import synthetic_retina
        imgs = [synthetic_retina(), synthetic_retina()]
        t = measure_cost(imgs, load_arch_config(ROOT), ['COMMON', 'ALWAYS3_DISCO'], repeats=1)
        self.assertEqual(list(t.policy), ['COMMON', 'ALWAYS3_DISCO'])
        self.assertTrue((t.ms_median > 0).all())
        self.assertIn('ms_vs_common', t.columns)


class SummaryTest(unittest.TestCase):
    def test_summarize(self):
        from src.multibase import summarize
        rng = np.random.default_rng(0)
        rows = []
        for fold in ('A', 'B'):
            for pol in ('COMMON', 'HYBRID'):
                for split in ('validation', 'test'):
                    y = np.r_[np.ones(10), np.zeros(30)]
                    s = y * 0.5 + rng.random(40) * 0.6
                    rows.append(pd.DataFrame(dict(image_id=range(40), split=split, truth=y.astype(int), score=s,
                                                  seed=42, policy=pol, fold=fold, task='glaucoma')))
        table, mean = summarize(pd.concat(rows), targets=[0.95], repeats=10, seed=0)
        self.assertEqual(len(table), 4)
        self.assertEqual(set(mean.policy), {'COMMON', 'HYBRID'})
        for c in ('test_auc', 'fn', 'fp', 'test_sens', 'test_spec', 'n_folds'):
            self.assertIn(c, mean.columns)


if __name__ == '__main__':
    unittest.main()
