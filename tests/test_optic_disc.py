"""Localizador e recorte do disco optico (reimplementacao do notebook da dupla)."""
import unittest
from pathlib import Path

import cv2
import numpy as np

from src.architecture_compare import load_arch_config

ROOT = Path(__file__).resolve().parents[1]


def synthetic_retina(size=600, disc=(420, 300), radius=40, glare=(150, 150)):
    img = np.zeros((size, size, 3), np.uint8)
    c = size // 2
    cv2.circle(img, (c, c), int(size * 0.46), (150, 70, 35), -1)
    rng = np.random.default_rng(0)
    for k in range(14):
        ang = 2 * np.pi * k / 14
        end = (int(disc[0] + np.cos(ang) * size * 0.4), int(disc[1] + np.sin(ang) * size * 0.4))
        cv2.line(img, disc, end, (90, 30, 20), 3)
    cv2.circle(img, disc, radius, (235, 190, 120), -1)
    if glare is not None:
        cv2.circle(img, glare, 6, (255, 255, 255), -1)
    noise = rng.integers(-6, 6, img.shape)
    mask = img.max(axis=2) > 0
    img[mask] = np.clip(img[mask].astype(int) + noise[mask], 0, 255).astype(np.uint8)
    return img


class OpticDiscTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_arch_config(ROOT)

    def test_finds_synthetic_disc(self):
        from src.optic_disc import locate_disc
        d = locate_disc(synthetic_retina(), self.cfg)
        self.assertLess(np.hypot(d.cx - 420, d.cy - 300), 0.5 * 80)
        self.assertTrue(d.reliable)

    def test_coordinates_in_original_scale(self):
        from src.optic_disc import locate_disc
        big = cv2.resize(synthetic_retina(), (2400, 2400), interpolation=cv2.INTER_LINEAR)
        d = locate_disc(big, self.cfg)
        self.assertLess(np.hypot(d.cx - 1680, d.cy - 1200), 0.5 * 320)
        self.assertGreater(d.dd, 150)

    def test_crop_at_border_shape(self):
        from src.optic_disc import Disc, disc_crop, square_crop
        img = synthetic_retina()
        out = disc_crop(img, Disc(5.0, 300.0, 40.0, 5.0, True))
        self.assertEqual(out.shape, (224, 224, 3))
        self.assertEqual(out.dtype, np.uint8)
        self.assertEqual(square_crop(img, 590, 590, 400, 128).shape, (128, 128, 3))

    def test_blank_image_low_confidence(self):
        from src.optic_disc import locate_disc
        d = locate_disc(np.zeros((300, 300, 3), np.uint8), self.cfg)
        self.assertFalse(d.reliable)
        d = locate_disc(np.full((300, 300, 3), 200, np.uint8), self.cfg)
        self.assertFalse(d.reliable)


if __name__ == '__main__':
    unittest.main()
