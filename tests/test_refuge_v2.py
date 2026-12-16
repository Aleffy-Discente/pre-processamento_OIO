"""REFUGE v2: divisao misturando cameras, razao escavacao/disco e recorte pela mascara."""
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from tests.test_optic_disc import synthetic_retina


def fake_frame(n_per=(30, 30), pos_per=(5, 5)):
    rows = []
    for cam, n, p in zip(('Zeiss', 'Canon'), n_per, pos_per):
        for i in range(n):
            rows.append(dict(image_id=f'{cam}{i}', path='', mask_path='', split='x', glaucoma=int(i < p), camera=cam))
    return pd.DataFrame(rows)


class ResplitTests(unittest.TestCase):
    def test_every_split_has_both_cameras_and_positives(self):
        from src.refuge import resplit
        f = resplit(fake_frame(), seed=1)
        self.assertEqual(set(f.split), {'train', 'validation', 'test'})
        for _, g in f.groupby('split'):
            self.assertEqual(set(g.camera), {'Zeiss', 'Canon'})
            self.assertGreater(g.glaucoma.sum(), 0)
        self.assertEqual(len(f), 60)

    def test_deterministic_and_proportional(self):
        from src.refuge import resplit
        a, b = resplit(fake_frame(), seed=7), resplit(fake_frame(), seed=7)
        pd.testing.assert_frame_equal(a, b)
        self.assertEqual((a.split == 'train').sum(), 36)


class DropValidationTest(unittest.TestCase):
    def test_official_validation_is_dropped(self):
        from src.refuge import resplit
        f = fake_frame()
        f.loc[f.camera == 'Canon', 'split'] = 'validation'
        f.loc[f.index[:3], 'split'] = 'validation'
        out = resplit(f, seed=1)
        self.assertEqual(len(out), 27)
        self.assertNotIn('validation', set(out.split_original))


class FlatLayoutTests(unittest.TestCase):
    def test_flat_folder_without_masks(self):
        from src.refuge import read_refuge
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'images').mkdir()
            rows = []
            for name, split, g in [('g0001.jpg', 'train', 1), ('V0001.jpg', 'val', 0), ('T0001.jpg', 'test', 0)]:
                cv2.imwrite(str(root / 'images' / name), np.zeros((8, 8, 3), np.uint8))
                rows.append(dict(image_id='REFUGE_' + name[:-4], file='images/' + name, orig_split=split,
                                 orig_name=name, camera='c', glaucoma=g))
            pd.DataFrame(rows).to_csv(root / 'labels.csv', index=False)
            f = read_refuge(root)
        self.assertEqual(list(f.split), ['train', 'validation', 'test'])
        self.assertTrue((f.mask_path == '').all())
        self.assertTrue(f.path.str.endswith('.jpg').all())

    def test_mask_policies_skipped_without_masks(self):
        from src.glaucoma_binary import usable_policies
        f = pd.DataFrame(dict(mask_path=['', '']))
        self.assertEqual(usable_policies(['VCDR_MASCARA', 'COMMON', 'DISCO_MASCARA'], f), ['COMMON'])
        f = pd.DataFrame(dict(mask_path=['a.png', 'b.png']))
        self.assertEqual(usable_policies(['VCDR_MASCARA', 'COMMON'], f), ['VCDR_MASCARA', 'COMMON'])


class CdrTests(unittest.TestCase):
    def test_vertical_cdr(self):
        from src.refuge import vertical_cdr
        m = np.full((100, 100), 255, np.uint8)
        cv2.circle(m, (50, 50), 20, 128, -1)   # disco: 41 px de altura
        cv2.circle(m, (50, 50), 10, 0, -1)     # escavacao: 21 px
        self.assertAlmostEqual(vertical_cdr(m), 21 / 41, places=3)

    def test_vertical_cdr_no_cup(self):
        from src.refuge import vertical_cdr
        m = np.full((50, 50), 255, np.uint8)
        cv2.circle(m, (25, 25), 10, 128, -1)
        self.assertEqual(vertical_cdr(m), 0.0)


class MaskCropTests(unittest.TestCase):
    def test_render_view_with_given_disc(self):
        from src.architecture_compare import load_arch_config
        from src.glaucoma_binary import render_view
        from src.optic_disc import Disc
        rgb = synthetic_retina()
        v = render_view(rgb, load_arch_config(Path(__file__).resolve().parents[1]), 'DISCO_MASCARA', 64,
                        disc=Disc(420, 300, 40, 9.9, True))
        self.assertEqual(v.shape, (64, 64, 3))
        self.assertEqual(v.dtype, np.uint8)

    def test_mask_policy_requires_disc(self):
        from src.architecture_compare import load_arch_config
        from src.glaucoma_binary import render_view
        with self.assertRaises(ValueError):
            render_view(synthetic_retina(), load_arch_config(Path(__file__).resolve().parents[1]), 'DISCO_MASCARA', 64)

    def test_cdr_predictions(self):
        from src.glaucoma_binary import cdr_predictions
        with tempfile.TemporaryDirectory() as d:
            rows = []
            for i, (split, g, r_cup) in enumerate([('validation', 1, 15), ('validation', 0, 5), ('test', 1, 14), ('test', 0, 6), ('train', 0, 5)]):
                m = np.full((80, 80), 255, np.uint8)
                cv2.circle(m, (40, 40), 20, 128, -1)
                cv2.circle(m, (40, 40), r_cup, 0, -1)
                p = Path(d) / f'{i}.png'
                cv2.imwrite(str(p), m)
                rows.append(dict(image_id=str(i), path='', mask_path=str(p), split=split, glaucoma=g, camera='c'))
            out = cdr_predictions(pd.DataFrame(rows), seed=42)
        self.assertEqual(sorted(out.split.unique()), ['test', 'validation'])
        self.assertEqual(len(out), 4)
        self.assertGreater(out[out.truth == 1].score.min(), out[out.truth == 0].score.max())
        self.assertEqual(set(out.policy), {'VCDR_MASCARA'})


if __name__ == '__main__':
    unittest.main()
