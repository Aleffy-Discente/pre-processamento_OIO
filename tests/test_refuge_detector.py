"""Leitura do REFUGE e avaliacao do detector de disco."""
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from src.architecture_compare import load_arch_config
from tests.test_optic_disc import synthetic_retina

ROOT = Path(__file__).resolve().parents[1]


def mask_for(shape, center, r_disc, r_cup):
    m = np.full(shape, 255, np.uint8)
    cv2.circle(m, center, r_disc, 128, -1)
    cv2.circle(m, center, r_cup, 0, -1)
    return m


class RefugeTests(unittest.TestCase):
    def test_disc_from_mask(self):
        from src.disc_detector_eval import disc_from_mask
        cx, cy, dd = disc_from_mask(mask_for((300, 400), (200, 150), 50, 20))
        self.assertAlmostEqual(cx, 200, delta=1)
        self.assertAlmostEqual(cy, 150, delta=1)
        self.assertAlmostEqual(dd, 101, delta=2)

    def _tree(self, tmp):
        root = Path(tmp)
        rows = []
        for split, sub, name, ext, g in (('train', 'train', 'g0001', 'bmp', 1), ('val', 'val', 'V0001', 'png', 0)):
            (root / f'images/{sub}/images').mkdir(parents=True)
            (root / f'images/{sub}/mask').mkdir(parents=True)
            cv2.imwrite(str(root / f'images/{sub}/images/{name}.jpg'),
                        cv2.cvtColor(synthetic_retina(), cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(root / f'images/{sub}/mask/{name}.{ext}'), mask_for((600, 600), (420, 300), 40, 15))
            rows.append(dict(image_id=f'REFUGE_{name}', file=f'images/{name}.jpg', orig_split=split,
                             orig_name=f'{name}.jpg', camera='x', glaucoma=g))
        pd.DataFrame(rows).to_csv(root / 'labels.csv', index=False)
        return root

    def test_read_refuge_paths(self):
        from src.refuge import read_refuge
        with tempfile.TemporaryDirectory() as tmp:
            frame = read_refuge(self._tree(tmp))
            self.assertEqual(list(frame.split), ['train', 'validation'])
            self.assertTrue(all(Path(p).is_file() for p in frame.path))
            self.assertTrue(all(Path(p).is_file() for p in frame.mask_path))
            self.assertEqual(list(frame.glaucoma), [1, 0])

    def test_evaluate_detector_synthetic(self):
        from src.refuge import read_refuge
        from src.disc_detector_eval import evaluate_detector, summarize
        with tempfile.TemporaryDirectory() as tmp:
            result = evaluate_detector(read_refuge(self._tree(tmp)), load_arch_config(ROOT))
            self.assertTrue(result.hit.all())
            self.assertIn('hit_rate', summarize(result).columns)

    def test_confidence_thresholds_ignore_test(self):
        from src.disc_detector_eval import confidence_thresholds
        r = pd.DataFrame(dict(split=['train', 'validation', 'test'], hit=[True, False, False],
                              confidence=[5.0, 3.0, 1.0]))
        t = confidence_thresholds(r, thresholds=(3.5,)).iloc[0]
        self.assertEqual(t.n, 2)
        self.assertEqual(t.misses, 1)
        self.assertEqual(t.misses_blocked, 1)
        self.assertAlmostEqual(t.blocked_rate, 0.5)


if __name__ == '__main__':
    unittest.main()
