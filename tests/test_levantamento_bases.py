import io
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image

from src.data import load_config
from src.levantamento_bases import (check_file, coherence, duplicates, measure, run_survey, sensitivity,
                                    worst, write_review)

ROOT = Path(__file__).resolve().parents[1]
CFG = load_config(ROOT)


def fundus(seed, size=256):
    rng = np.random.default_rng(seed)
    image = np.zeros((size, size, 3), np.uint8)
    cv2.circle(image, (size // 2, size // 2), int(size * .45), (150, 80, 40), -1)
    for _ in range(60):
        a, b = rng.integers(size // 5, 4 * size // 5, 2), rng.integers(size // 5, 4 * size // 5, 2)
        cv2.line(image, tuple(map(int, a)), tuple(map(int, b)), (90, int(rng.integers(20, 160)), 30), 2)
    return image


def smooth(seed, size=256):
    """Manchas de baixa frequencia: o pHash de uma imagem plana e instavel, ao contrario do de uma foto."""
    noise = np.random.default_rng(seed).integers(0, 256, (8, 8, 3)).astype(np.uint8)
    return cv2.resize(noise, (size, size), interpolation=cv2.INTER_CUBIC)


def save(path, rgb, **kw):
    Image.fromarray(rgb).save(path, **kw)
    return path


class Levantamento(unittest.TestCase):
    def test_integridade(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            good = save(tmp / 'ok.jpg', fundus(1))
            cut = tmp / 'cortado.jpg'
            cut.write_bytes(good.read_bytes()[:good.stat().st_size // 2])
            (tmp / 'vazio.jpg').write_bytes(b'')
            png = io.BytesIO()
            Image.fromarray(fundus(1)).save(png, 'PNG')
            (tmp / 'png.jpg').write_bytes(png.getvalue())
            self.assertTrue(check_file(good)['legivel'])
            self.assertFalse(check_file(cut)['legivel'])
            self.assertFalse(check_file(tmp / 'vazio.jpg')['legivel'])
            self.assertTrue(check_file(tmp / 'png.jpg')['extensao_errada'])
            self.assertEqual('arquivo ausente', check_file(tmp / 'nao.jpg')['erro'])

    def test_coerencia(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'images').mkdir()
            for name in ('a.png', 'b.png', 'solta.png'):
                (tmp / 'images' / name).write_bytes(b'x')
            L = pd.DataFrame(dict(image_id=['a', 'a', 'c'], file=['images/a.png', 'images/b.png', 'images/c.png'],
                                  dr_grade=[3, 0, 7], rdr=[0, 0, 1], gradable=[1, 0, 1],
                                  patient_id=['p', 'p', 'q'], orig_split=['train', 'test', 'test']))
            n = coherence(L, tmp, 'B').set_index('verificacao').n
        for check in ('linha_sem_arquivo', 'arquivo_sem_linha', 'valor_invalido_dr_grade', 'rdr_contradiz_dr_grade',
                      'nao_graduavel_com_rotulo', 'paciente_em_mais_de_uma_particao'):
            self.assertEqual(1, n[check], check)
        self.assertEqual(2, n['image_id_repetido'])

    def test_degradacao_piora_a_metrica(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [save(Path(tmp) / f'{i}.png', fundus(i)) for i in range(4)]
            t = sensitivity({'B': paths}, CFG).set_index(['defeito', 'nivel'])
        self.assertEqual(9, len(t))
        for defect in ('blur', 'dark', 'contrast'):
            self.assertGreater(t.auc[(defect, 3)], .9, defect)

    def test_duplicatas(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            a = save(tmp / 'a.png', smooth(1))
            b = tmp / 'b.png'
            b.write_bytes(a.read_bytes())
            c = save(tmp / 'c.jpg', smooth(1), quality=85)
            d = save(tmp / 'd.png', smooth(9))
            frame = pd.DataFrame([dict(measure(p, CFG), base='B', image_id=p.stem, tarefa='amd', rotulo=r,
                                       particao='train') for p, r in zip((a, b, c, d), (0, 1, 0, 0))])
            t = duplicates(frame)
        found = {frozenset((r.image_id_a, r.image_id_b)) for r in t.itertuples()}
        self.assertEqual({frozenset('ab'), frozenset('ac'), frozenset('bc')}, found)
        self.assertEqual(1, t.grupo.nunique())
        self.assertEqual(2, int(t.rotulos_opostos.sum()))

    def test_piores_por_resolucao(self):
        frame = pd.DataFrame(dict(base='B', image_id=[f'i{i}' for i in range(20)],
                                  largura=[100] * 10 + [200] * 10, altura=100,
                                  nitidez=list(range(10)) + list(range(100, 110)), p50=100.0, contrast=80.0,
                                  shade=10.0, white_fraction=0.0, campo_confiavel=True))
        blurred = worst(frame, n=2)
        blurred = set(blurred[blurred.motivo == 'borrada'].image_id)
        self.assertEqual({'i0', 'i10'}, blurred)  # a pior de cada resolucao

    def test_revisao_preenchida_nao_e_sobrescrita(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = pd.DataFrame(dict(base=['B'], image_id=['a'], motivo=['escura'], valor=[1.0]))
            self.assertTrue(write_review(s, tmp))
            path = Path(tmp) / 'revisao.csv'
            path.write_text(path.read_text().replace('1.0,,', '1.0,ruim,'))
            self.assertFalse(write_review(s, tmp))
            self.assertIn('ruim', path.read_text())

    def test_levantamento_completo(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            folder = tmp / 'dados' / 'B'
            (folder / 'images').mkdir(parents=True)
            rows = []
            for i in range(6):
                save(folder / 'images' / f'{i}.png', fundus(i))
                rows.append(dict(image_id=f'i{i}', file=f'images/{i}.png', orig_split='train',
                                 patient_id='', glaucoma=i % 2))
            rows.append(dict(image_id='i6', file='images/falta.png', orig_split='val', patient_id='', glaucoma=0))
            pd.DataFrame(rows).to_csv(folder / 'labels.csv', index=False)
            cfg = dict(bases=[dict(nome='B', pasta='B', rotulo='glaucoma')], seed=42, piores_n=3,
                       limite_grave_p50=30, hash_p=2, hash_d=4, corte_veredito=30, amostra_sensibilidade=2)
            pairs = pd.DataFrame(dict(base=['B'], image_id_a=['i0'], image_id_b=['i1'], inliers=[50],
                                      rotulo_a=[0], rotulo_b=[1]))
            args = (tmp / 'dados', cfg, CFG, tmp / 'saida', tmp / 'privado', pairs)
            report = run_survey(*args)
            self.assertTrue(report['finished_ok'])
            self.assertEqual(1, report['bases'][0]['ausentes'])
            self.assertTrue((tmp / 'privado' / 'folhas' / 'B_pares_opostos.jpg').is_file())
            self.assertFalse(list((tmp / 'saida').glob('*.jpg')))
            self.assertNotIn(str(tmp), (tmp / 'saida' / 'imagens.csv').read_text(encoding='utf-8'))
            with self.assertRaises(FileExistsError):
                run_survey(*args)


if __name__ == '__main__':
    unittest.main()
