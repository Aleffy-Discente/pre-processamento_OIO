import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from src.auditoria_rotulos import agreement, run, same_eye_pairs, verdict


def textured(seed, size=512):
    rng = np.random.default_rng(seed)
    image = np.full((size, size, 3), 90, np.uint8)
    for _ in range(350):
        a, b = rng.integers(20, size - 20, 2), rng.integers(20, size - 20, 2)
        cv2.line(image, tuple(map(int, a)), tuple(map(int, a + (b - a) // 8)),
                 (40, int(rng.integers(30, 230)), 90), int(rng.integers(1, 5)))
    return image


def rotated(image, degrees=5):
    m = cv2.getRotationMatrix2D((256, 256), degrees, 1.0)
    return cv2.warpAffine(image, m, image.shape[1::-1], borderMode=cv2.BORDER_REFLECT)


class AuditoriaRotulos(unittest.TestCase):
    def test_pares_do_mesmo_olho(self):
        with tempfile.TemporaryDirectory() as tmp:
            images = [textured(1), rotated(textured(1)), textured(2)]
            paths = [Path(tmp) / f'{i}.png' for i in range(3)]
            for p, im in zip(paths, images):
                cv2.imwrite(str(p), im)
            pairs = same_eye_pairs(paths)
        self.assertEqual([(0, 1)], list(zip(pairs.i, pairs.j)))

    def test_concordancia(self):
        pairs = pd.DataFrame(dict(i=[0, 0, 2], j=[1, 2, 3], inliers=[50, 25, 35]))
        t = agreement(pairs, [1, 0, 1, np.nan], cuts=(20, 40)).set_index('corte')
        self.assertEqual((2, 1), (t.n_pares[20], t.discordantes[20]))  # o par com rotulo vazio fica fora
        self.assertEqual((1, 1), (t.n_pares[40], t.discordantes[40]))
        self.assertAlmostEqual(2 * (2 / 3) * (1 / 3), t.acaso[20])

    def test_vereditos(self):
        self.assertEqual('sem pares suficientes', verdict(2, 4, .4))
        self.assertEqual('ROTULO NAO CORRESPONDE', verdict(22, 67, .41))
        self.assertEqual('sem indicio de troca', verdict(0, 100, .4))
        self.assertEqual('inconclusivo', verdict(6, 33, .39))

    def test_run_grava_saidas_e_separa_particao(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            folder = tmp / 'dados' / 'B'
            (folder / 'images').mkdir(parents=True)
            rows = []
            for i, split in enumerate(['train', 'train', 'val', 'val']):
                (folder / 'images' / f'{i}.png').write_bytes(b'x')
                rows.append(dict(image_id=f'i{i}', file=f'images/{i}.png', orig_split=split,
                                 patient_id='', glaucoma=i % 2))
            pd.DataFrame(rows).to_csv(folder / 'labels.csv', index=False)
            finder = lambda paths: pd.DataFrame(dict(i=[0, 2], j=[1, 3], inliers=[60, 60]))
            base = dict(nome='B', pasta='B', rotulo='glaucoma', particao_separada='val')
            pairs, summary = run(tmp / 'dados', [base], tmp / 'saida', finder=finder)
            self.assertTrue((tmp / 'saida' / 'RELATORIO.md').is_file())
            self.assertEqual({'B', 'B (val)'}, set(summary.base))
            self.assertEqual(1, summary[(summary.base == 'B') & (summary.corte == 30)].n_pares.item())
            self.assertEqual(['train', 'val'], list(pairs.split_a))
            with self.assertRaises(FileExistsError):
                run(tmp / 'dados', [base], tmp / 'saida', finder=finder)


if __name__ == '__main__':
    unittest.main()
