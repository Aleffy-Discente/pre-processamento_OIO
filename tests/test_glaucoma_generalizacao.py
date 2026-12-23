"""Estudo P01: descarte, vistas, divisao por grupo, aumento, treino e tabelas (imagens artificiais)."""
import inspect
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import pandas as pd
import torch

from src import glaucoma_binary as gb
from src import glaucoma_generalizacao as gg

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/glaucoma_generalizacao.json').read_text(encoding='utf8'))
OFF = dict(giro_graus=0, cor_contraste=0, p_escuro=0, fator_escuro=[.3, .8], p_desfoque=0, sigma_px=[.5, 2.])


class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__()
        torch.manual_seed(0)
        self.f = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 1))

    def forward(self, x):
        return self.f(x)


def tiny(*a, **k):
    return Tiny()


class ConfigTest(unittest.TestCase):
    def test_nine_arms_and_controls_without_augmentation(self):
        self.assertEqual(len(CFG['bracos']), 9)
        for b in CFG['bracos']:
            if b['vista'] in gg.CONTROLES:
                self.assertFalse(b['aumento'])
        self.assertNotIn('G1020', CFG['bases'])


class DiscardTests(unittest.TestCase):
    def lista(self, d, review):
        pd.DataFrame(dict(base=['A', 'A', 'A', 'A', 'Z'], image_id=['a1', 'a2', 'a3', 'a4', 'z1'],
                          p50=[10, 30, 80, 80, 5])).to_csv(Path(d) / 'i.csv', index=False)
        pd.DataFrame(review, columns=['base', 'image_id', 'motivo', 'veredito']).to_csv(Path(d) / 'r.csv', index=False)
        return gg.descartadas(Path(d) / 'i.csv', Path(d) / 'r.csv', ['A'])

    def test_rules(self):
        with tempfile.TemporaryDirectory() as d:
            out = self.lista(d, [('A', 'a1', 'borrada', 'ruim'), ('A', 'a2', 'borrada', ''),
                                 ('A', 'a3', 'escura', 'ruim'), ('A', 'a4', 'borrada', 'Ruim ')])
        self.assertEqual(out.image_id.tolist(), ['a1', 'a4'])      # a1 nas duas listas sai uma vez; z1 e de outra base
        self.assertEqual(out.motivo.tolist(), ['muito_escura', 'borrada_revista'])

    def test_split_and_counts(self):
        f = pd.DataFrame(dict(base='A', image_id=['a1', 'a2', 'a3'], label=[1, 0, 0]))
        lista = pd.DataFrame(dict(base='A', image_id=['a1', 'nao_existe'], motivo='muito_escura'))
        kept, gone = gg.split_discard(f, lista)
        self.assertEqual(kept.image_id.tolist(), ['a2', 'a3'])
        self.assertEqual(gone.image_id.tolist(), ['a1'])
        t = gg.discard_by_class(f, gone).set_index('rotulo')
        self.assertEqual((t.loc[1, 'antes'], t.loc[1, 'muito_escura'], t.loc[1, 'depois']), (1, 1, 0))
        self.assertEqual(t.loc[0, 'depois'], 2)


class ViewTests(unittest.TestCase):
    def setUp(self):
        from src.data import load_config
        from tests.test_optic_disc import synthetic_retina
        self.arch, self.rgb = load_config(ROOT), synthetic_retina()

    def test_shapes_and_blur(self):
        v = {n: gg.render_vista(self.rgb, self.arch, n) for n in ('HYBRID', *gg.VISTAS_NOVAS)}
        for name, x in v.items():
            self.assertEqual((x.shape, x.dtype), ((224, 224, 3), np.uint8), name)
        self.assertLess(v['BORRADA'].var(), v['HYBRID'].var())

    def test_fill_disc_only_changes_the_disc(self):
        from src.optic_disc import expected_disc_diameter, locate_disc
        from src.quality import fov_mask
        out = gg.fill_disc(self.rgb, self.arch)
        d = locate_disc(self.rgb, self.arch, work=768)
        dd = expected_disc_diameter(fov_mask(self.rgb, dict(self.arch, work_size=768))[0])
        yy, xx = np.ogrid[:600, :600]
        far = np.hypot(xx - d.cx, yy - d.cy) > 1.25 * dd + 1
        self.assertTrue((out[far] == self.rgb[far]).all())
        self.assertFalse((out[int(d.cy), int(d.cx)] == self.rgb[int(d.cy), int(d.cx)]).all())

    def test_no_processing_function_receives_label(self):
        for f in (gg.fill_disc, gg.render_vista, gg.load_views, gg.descartadas, gg.augment_batch):
            self.assertFalse({'label', 'rotulo', 'truth', 'y'} & set(inspect.signature(f).parameters), f.__name__)

    def test_views_are_the_same_without_the_label_column(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'olho é.png'
            gg.write_rgb(p, self.rgb)
            f = pd.DataFrame(dict(image_id=['x'], path=[str(p)], mask_path=['']))
            cfg = dict(CFG, input_size=32, cache_novas=d, cache_dir=d)
            first = gg.load_views(ROOT, f, 'DISCO_25', cfg)['x']
            again = gg.load_views(ROOT, f, 'DISCO_25', cfg)['x']         # agora vem do cache
        self.assertEqual(first.shape, (32, 32, 3))
        np.testing.assert_array_equal(first, again)


class SplitTests(unittest.TestCase):
    def frame(self):
        f = pd.DataFrame([dict(image_id=f'{b}{i:02d}', base=b, label=int(i < 16)) for b in 'ABC' for i in range(60)])
        pairs = pd.DataFrame(dict(image_id_a=['A00', 'A20', 'A30'], image_id_b=['A01', 'A21', 'fora']))
        patients = {f'C{i:02d}': f'C:{i // 2}' for i in range(60)}
        return gg.add_groups(f, pairs, patients)

    def test_groups(self):
        g = self.frame().set_index('image_id').group
        self.assertEqual(g['A00'], g['A01'])
        self.assertEqual(g['C10'], g['C11'])
        self.assertNotEqual(g['C11'], g['C12'])
        self.assertEqual(g['A30'], 'A30')                                # o par nao esta no estudo
        self.assertEqual(g['B05'], 'B05')

    def test_split(self):
        f = self.frame()
        s = gg.grouped_split(f, 'B', 1)
        self.assertEqual(s.groupby('group').split.nunique().max(), 1)
        self.assertEqual(set(s[s.base == 'B'].split), {'test'})
        for base in 'AC':
            self.assertEqual(set(s[s.base == base].split), {'train', 'validation', 'test'})
        pd.testing.assert_frame_equal(s, gg.grouped_split(f, 'B', 1))
        other = gg.grouped_split(f, 'C', 1)                              # a divisao de A nao depende da rodada
        self.assertEqual(s[s.base == 'A'].split.tolist(), other[other.base == 'A'].split.tolist())


class AugmentTests(unittest.TestCase):
    def batch(self):
        x = np.random.default_rng(0).uniform(.2, .8, (8, 32, 32, 3)).astype(np.float32)
        return torch.from_numpy(((x - gb.MEAN) / gb.STD).transpose(0, 3, 1, 2).copy())

    def run_aug(self, a, seed=3):
        return gg.augment_batch(self.batch(), torch.Generator().manual_seed(seed), a)

    def test_same_seed_same_output(self):
        a, b = self.run_aug(CFG['aumento']), self.run_aug(CFG['aumento'])
        self.assertTrue(torch.equal(a, b))
        self.assertEqual(a.shape, self.batch().shape)
        self.assertTrue(torch.isfinite(a).all())
        self.assertFalse(torch.equal(a, self.run_aug(CFG['aumento'], 4)))

    def test_darken(self):
        self.assertLess(self.run_aug(dict(OFF, p_escuro=1)).mean(), self.batch().mean())

    def test_all_off_is_original_or_mirrored(self):
        x, y = self.batch(), self.run_aug(OFF)
        mirrored = 0
        for a, b in zip(x, y):
            same, flip = (a - b).abs().max(), (a.flip(2) - b).abs().max()
            self.assertLess(float(min(same, flip)), .3)
            mirrored += int(flip < same)
        self.assertTrue(0 < mirrored < len(x))


class TrainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        rng = np.random.default_rng(0)
        rows, self.views = [], {}
        for i in range(40):
            f = Path(self.tmp.name) / f'{i}.png'
            gg.write_rgb(f, rng.integers(60 + 60 * (i % 2), 120 + 60 * (i % 2), (24, 24, 3)).astype(np.uint8))
            rows.append(dict(image_id=f'i{i}', path=str(f), mask_path='', base='A', label=i % 2,
                             split='train' if i < 24 else 'validation' if i < 32 else 'test'))
        self.frame = pd.DataFrame(rows)
        self.cfg = dict(CFG, input_size=24, batch_size=8, epochs=3, learning_rate=.05, label_column='label',
                        cache_dir=self.tmp.name)

    def test_same_scores_as_train_binary(self):
        resize = lambda rgb, cfg, policy, size, **k: cv2.resize(rgb, (size, size))
        with patch.object(gb, 'create_model', tiny), patch.object(gg, 'create_model', tiny), \
                patch.object(gb, 'render_view', resize):
            old = gb.train_binary(ROOT, self.cfg, 'HYBRID', 42, self.frame)
            views = gg.load_views(ROOT, self.frame, 'HYBRID', self.cfg)
            new, info = gg.train_views(ROOT, self.cfg, views, self.frame, 42, False)
            aug, _ = gg.train_views(ROOT, self.cfg, views, self.frame, 42, True)
        self.assertEqual(old.image_id.tolist(), new.image_id.tolist())
        np.testing.assert_allclose(old.score, new.score, atol=1e-4)
        self.assertGreater(np.abs(aug.score - new.score).max(), 1e-4)    # o aumento muda o treino
        self.assertTrue(1 <= info['melhor_epoca'] <= info['epocas_rodadas'] <= 3)


class TableTests(unittest.TestCase):
    def test_effect_rule(self):
        e = gg.effect([.80, .81, .82], [.70, .71, .72])
        self.assertEqual((e['veredito'], e['mesmo_sinal']), ('efeito', 'sim'))
        self.assertAlmostEqual(e['diferenca'], .10)
        self.assertEqual(gg.effect([.80, .70, .75], [.79, .69, .74])['veredito'], 'empate')      # menor que o desvio
        self.assertEqual(gg.effect([.90, .90, .69], [.70, .70, .70])['veredito'], 'empate')      # sinal muda
        self.assertEqual(gg.effect([.9], [.5])['veredito'], 'sementes insuficientes')

    def preds(self):
        """Base A: nas rodadas B e C, 4 imagens no teste interno; na rodada A, 8 imagens."""
        rows = []
        def add(fold, ids, scores):
            for i, s in zip(ids, scores):
                rows.append(dict(image_id=f'a{i}', split='test', truth=int(i % 2 == 0), score=s, seed=42, base='A',
                                 fold=fold, braco='HYBRID'))
        add('B', range(4), [.9, .1, .8, .2])                             # AUC 1,0
        add('C', range(4), [.9, .1, .2, .8])                             # AUC 0,75
        add('A', range(8), [.9, .1, .3, .5, .1, .9, .1, .9])             # nas 4 primeiras: 0,75; em todas: 0,3125
        return pd.DataFrame(rows)

    def test_inside_outside(self):
        r = gg.inside_outside(self.preds()).iloc[0]
        self.assertAlmostEqual(r.auc_dentro, .875)
        self.assertAlmostEqual(r.auc_fora_mesmas, .75)
        self.assertAlmostEqual(r.auc_fora, gb.auc([1, 0] * 4, [.9, .1, .3, .5, .1, .9, .1, .9]))
        self.assertAlmostEqual(r.queda, .125)

    def test_bootstrap_statistics_match_the_table(self):
        s = gg._Scores(self.preds())
        r = gg.inside_outside(self.preds()).iloc[0]
        for m in ('auc_dentro', 'auc_fora', 'queda'):
            ids, stat = s.metric('A', 'HYBRID', m)
            self.assertAlmostEqual(stat(np.arange(len(ids))), r[m])

    def test_group_bootstrap_keeps_groups_whole(self):
        groups, truth = ['g1', 'g1', 'g2', 'g3'], np.array([1, 0, 0, 0])
        seen = []
        gg.group_bootstrap(groups, truth, lambda i: seen.append(i) or 0., 20, 0)
        for i in seen:
            self.assertEqual((i == 0).sum(), (i == 1).sum())
            self.assertEqual((i == 0).sum(), 1)                          # o unico grupo com doente sempre entra


class StudyTest(unittest.TestCase):
    def setUp(self):
        from tests.test_multibase import make_base
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = root = Path(self.tmp.name)
        bases = ['REFUGE', 'ORIGA', 'PAPILA']
        rng = np.random.default_rng(0)
        for b in bases:
            make_base(root, b, [1, 0] * 10)
            for f in (root / b / 'images').iterdir():
                cv2.imwrite(str(f), rng.integers(30, 200, (16, 16, 3)).astype(np.uint8))
        pd.DataFrame(dict(base=['ORIGA', 'PAPILA'], image_id=['ORIGA_0', 'PAPILA_1'],
                          p50=[10, 90])).to_csv(root / 'imagens.csv', index=False)
        self.review('')
        pd.DataFrame(dict(image_id_a=['REFUGE_1'], image_id_b=['REFUGE_3'])).to_csv(root / 'pares.csv', index=False)
        v1 = [dict(image_id=f'ORIGA_{i}', split=s, truth=(i + 1) % 2, score=i / 20, seed=42, policy='HYBRID',
                   fold='ORIGA', task='glaucoma') for i in range(20) for s in ('validation', 'test')]
        pd.DataFrame(v1).to_csv(root / 'v1.csv', index=False)
        self.cfg = dict(CFG, seeds=[42, 43, 44], epochs=1, batch_size=4, input_size=16, bootstrap_repeats=5,
                        cache_dir=str(root / 'cache'), cache_novas=str(root / 'novas'), output_root=str(root / 'out'),
                        pares=str(root / 'pares.csv'), previsoes_v1=str(root / 'v1.csv'), bases=bases,
                        descarte=dict(imagens=str(root / 'imagens.csv'), revisao=str(root / 'revisao.csv'),
                                      limite_p50=30))

    def review(self, veredito):
        pd.DataFrame(dict(base=['PAPILA'], image_id=['PAPILA_1'], motivo=['borrada'],
                          veredito=[veredito])).to_csv(self.root / 'revisao.csv', index=False)

    def run_study(self, **k):
        resize = lambda rgb, cfg, policy, size, **kw: cv2.resize(rgb, (size, size))
        with patch.object(gg, 'create_model', tiny), patch.object(gb, 'render_view', resize), \
                patch.object(gg, 'render_vista', resize):
            return gg.run_study(ROOT, self.root, self.cfg, **k)

    def test_full_study_resume_and_refusal(self):
        out = self.run_study()
        for f in ('descartadas', 'descarte_por_classe', 'divisao_ORIGA', 'bases_usadas', 'epocas', 'auc_dentro_fora',
                  'resumo_dentro_fora', 'pontos_de_operacao', 'comparacoes', 'referencia_v1', 'all_predictions'):
            self.assertTrue((out / f'{f}.csv').is_file(), f)
        report = (out / 'RELATORIO.md').read_text(encoding='utf8')
        self.assertIn('doentes_descartados', report)
        self.assertNotIn(str(self.root), report)
        env = json.loads(next(out.glob('ambiente_treino_*.json')).read_text(encoding='utf8'))
        self.assertTrue(env['finished_ok'])

        files = list(out.glob('teste_*/seed_*/*/predictions.csv'))
        self.assertEqual(len(files), 81)
        p = pd.read_csv(files[0])
        self.assertEqual(p.columns.tolist(), ['image_id', 'split', 'truth', 'score', 'seed', 'base', 'fold', 'braco'])
        self.assertNotIn('path', pd.read_csv(out / 'divisao_ORIGA.csv').columns)
        self.assertNotIn('ORIGA_0', pd.read_csv(out / 'all_predictions.csv').image_id.tolist())

        points = pd.read_csv(out / 'pontos_de_operacao.csv')
        self.assertEqual(points.groupby('base').doentes_descartados.first().to_dict(),
                         dict(ORIGA=1, PAPILA=0, REFUGE=0))
        self.assertEqual(points[points.base == 'ORIGA'].n_pos.unique().tolist(), [9])   # so a base externa
        self.assertEqual(len(pd.read_csv(out / 'comparacoes.csv')), 7 * 3)
        self.assertEqual(pd.read_csv(out / 'referencia_v1.csv').n.tolist(), [19])

        with patch.object(gg, 'train_views', side_effect=AssertionError('nao devia treinar')):
            self.run_study()
        self.cfg['epochs'] = 2
        with self.assertRaisesRegex(RuntimeError, 'configuracao'):
            self.run_study()
        self.cfg['epochs'] = 1
        self.review('ruim')
        with self.assertRaisesRegex(RuntimeError, 'descarte'):
            self.run_study()

    def test_partial_run_does_not_break_tables(self):
        out = self.run_study(arms=['HYBRID', 'HYBRID_DISCO'], seeds=[42], folds=['PAPILA'])
        c = pd.read_csv(out / 'comparacoes.csv')
        self.assertEqual(set(c.veredito), {'sementes insuficientes'})
        with self.assertRaisesRegex(ValueError, 'desconhecido'):
            self.run_study(arms=['XYZ'])

    def test_crop_review_hides_ids_and_summarizes(self):
        from src.optic_disc import Disc
        with patch.object(gg, 'locate_disc', return_value=Disc(8, 8, 2, 3, True)):
            folder = gg.crop_review(ROOT, self.root, self.cfg, per_base=5)
        review = folder / 'revisao_recortes.csv'
        r = pd.read_csv(review, dtype=str, keep_default_na=False)
        self.assertEqual((len(r), r.columns.tolist()), (15, ['codigo', 'base', 'disco_ok']))
        with self.assertRaises(ValueError):
            gg.summarize_review(ROOT, self.root, self.cfg)
        r['disco_ok'] = ['n', ' S '] + ['s'] * 12 + ['']
        r.to_csv(review, index=False)
        t = gg.summarize_review(ROOT, self.root, self.cfg)
        t = t[t.classe == 'todas'].set_index('base')
        self.assertAlmostEqual(t.loc['REFUGE', 'taxa_erro'], .2)
        self.assertEqual(t.loc['PAPILA', 'sem_resposta'], 1)
        with self.assertRaises(RuntimeError):                            # nao apaga respostas
            gg.crop_review(ROOT, self.root, self.cfg, per_base=5)


class CliTest(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/glaucoma_generalizacao.py'), '--help'],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        for option in ('--conferir', '--piloto', '--retomar', '--revisao', '--resumir-revisao', '--exigir-gpu'):
            self.assertIn(option, r.stdout)


if __name__ == '__main__':
    unittest.main()
