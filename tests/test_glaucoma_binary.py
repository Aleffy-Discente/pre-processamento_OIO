"""Etapa B: limiar por sensibilidade e pontos de operacao."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import pandas as pd

from src.architecture_compare import load_arch_config
from tests.test_optic_disc import synthetic_retina

ROOT = Path(__file__).resolve().parents[1]


class ThresholdTests(unittest.TestCase):
    def test_threshold_reaches_target(self):
        from src.glaucoma_binary import choose_threshold_for_sensitivity
        y = np.array([1, 1, 1, 1, 0, 0, 0, 0])
        s = np.array([.9, .8, .6, .3, .7, .2, .1, .05])
        r = choose_threshold_for_sensitivity(y, s, 0.75)
        self.assertAlmostEqual(r['threshold'], .6)
        self.assertAlmostEqual(r['val_sensitivity'], .75)
        self.assertAlmostEqual(r['val_specificity'], .75)
        self.assertTrue(r['target_reached'])

    def test_threshold_target_one(self):
        from src.glaucoma_binary import choose_threshold_for_sensitivity
        r = choose_threshold_for_sensitivity(np.array([1, 1, 0]), np.array([.9, .3, .5]), 1.0)
        self.assertAlmostEqual(r['threshold'], .3)
        self.assertAlmostEqual(r['val_sensitivity'], 1.0)

    def test_threshold_no_positive(self):
        from src.glaucoma_binary import choose_threshold_for_sensitivity
        r = choose_threshold_for_sensitivity(np.array([0, 0]), np.array([.2, .4]), 0.95)
        self.assertFalse(r['target_reached'])

    def test_operating_points_columns(self):
        from src.glaucoma_binary import operating_points
        rng = np.random.default_rng(1)
        def part(n):
            y = np.r_[np.ones(n // 4), np.zeros(n - n // 4)].astype(int)
            return pd.DataFrame(dict(truth=y, score=np.clip(y * .4 + rng.random(n) * .6, 0, 1)))
        t = operating_points(part(80), part(80), [0.9, 0.95, 1.0], repeats=50, seed=3)
        self.assertEqual(list(t.target), [0.9, 0.95, 1.0])
        for c in ('threshold', 'val_sens', 'test_sens', 'test_spec', 'fn', 'fp', 'n_pos', 'n_neg',
                  'test_sens_ci_low', 'test_sens_ci_high', 'test_spec_ci_low', 'test_spec_ci_high'):
            self.assertIn(c, t.columns)
        self.assertTrue(((t.n_pos - t.fn) >= 0).all())
        self.assertTrue((t.fn.diff().dropna() <= 0).all())  # alvo maior, menos falsos negativos


class RenderAndTrainTests(unittest.TestCase):
    def test_render_view_shapes(self):
        from src.glaucoma_binary import render_view
        cfg = load_arch_config(ROOT)
        cfg['work_size'] = 256
        for policy in ('COMMON', 'COMMON_DISCO', 'ALWAYS3_DISCO'):
            v = render_view(synthetic_retina(), cfg, policy, 224)
            self.assertEqual(v.shape, (224, 224, 3))
            self.assertEqual(v.dtype, np.uint8)

    def test_train_binary_smoke(self):
        import torch
        from src import glaucoma_binary as gb
        class Tiny(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.f = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 1))
            def forward(self, x):
                return self.f(x)
        with tempfile.TemporaryDirectory() as tmp:
            rows = []
            for i in range(12):
                p = Path(tmp) / f'{i}.png'
                cv2.imwrite(str(p), synthetic_retina(200))
                rows.append(dict(image_id=f'i{i}', path=str(p), split=['train', 'validation', 'test'][i % 3],
                                 glaucoma=int(i % 2)))
            cfg_bin = json.loads((ROOT / 'config/glaucoma_binary.json').read_text())
            cfg_bin.update(epochs=1, batch_size=4, input_size=64, output_root=str(Path(tmp) / 'out'),
                           cache_dir=str(Path(tmp) / 'cache'))
            with patch.object(gb, 'create_model', return_value=Tiny()), \
                 patch.object(gb, 'render_view', side_effect=lambda rgb, cfg, policy, size: cv2.resize(rgb, (size, size))):
                pred = gb.train_binary(ROOT, cfg_bin, 'COMMON', 42, pd.DataFrame(rows))
            self.assertEqual(set(pred.split), {'validation', 'test'})
            self.assertEqual(len(pred), 8)
            self.assertTrue(pred.score.between(0, 1).all())


if __name__ == '__main__':
    unittest.main()
