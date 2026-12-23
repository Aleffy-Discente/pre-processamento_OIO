"""Estudo P03: marcas, janela de marcacao, vistas, detector, tabelas e estudo (imagens artificiais)."""
import inspect
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
import pandas as pd

from src import disco_teto as dt
from src import glaucoma_binary as gb
from src import glaucoma_generalizacao as gg
from src import marcar_disco as md
from src.optic_disc import Disc
from tests.test_glaucoma_generalizacao import tiny

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/disco_teto.json').read_text(encoding='utf8'))


def marks_of(ids, base='ORIGA', **k):
    row = dict(base=base, cx=8., cy=8., raio=2., situacao='marcado', origem='aceito')
    return pd.DataFrame([dict(row, image_id=i, **k) for i in ids])[dt.COLUNAS]


class ConfigTest(unittest.TestCase):
    def test_same_parameters_as_p01(self):
        self.assertEqual([b['nome'] for b in CFG['bracos']], ['HYBRID', 'AUTO_25', 'AUTO_40', 'MARCADO_25', 'MARCADO_40'])
        self.assertTrue(all(b['aumento'] for b in CFG['bracos']))
        self.assertEqual(CFG['seeds'], [42, 43, 44])
        p01 = json.loads((ROOT / 'config/glaucoma_generalizacao.json').read_text(encoding='utf8'))
        for k in set(p01) - {'bracos', 'output_root', 'cache_novas', 'previsoes_v1'}:
            self.assertEqual(CFG[k], p01[k], k)


class MarksTests(unittest.TestCase):
    def frame(self, n=60):
        return pd.DataFrame([dict(image_id=f'{b}{i}', base=b, path=f'{b}{i}.png', label=i % 2)
                             for b in ('REFUGE', 'ORIGA', 'PAPILA') for i in range(n)])

    def test_items_have_no_label_and_order_is_stable(self):
        f = self.frame()
        a = dt.items_to_mark(f, CFG)
        self.assertEqual(a.columns.tolist(), ['image_id', 'base', 'path'])
        self.assertEqual(a.base.value_counts().to_dict(), dict(ORIGA=60, PAPILA=60, REFUGE=40))
        gone = a.image_id[a.base == 'ORIGA'].iloc[0]
        b = dt.items_to_mark(f[f.image_id != gone].sample(frac=1, random_state=1), CFG)
        self.assertEqual(b.image_id.tolist(), a.image_id[a.image_id != gone].tolist())
        self.assertGreater(a.base.head(30).nunique(), 1)                 # bases misturadas

    def test_no_function_receives_label(self):
        for f in (dt.items_to_mark, dt.marked_view, dt.load_views, dt.cover_disc, dt.correct_discs, dt.detections,
                  md.Session.__init__, md.Session.record, md.open_window, md.circle_from_clicks):
            self.assertFalse({'label', 'rotulo', 'truth', 'y'} & set(inspect.signature(f).parameters), f.__qualname__)

    def test_correct_discs(self):
        f = pd.DataFrame(dict(image_id=['r', 'a', 'b'], base=['REFUGE', 'ORIGA', 'PAPILA']))
        centers = pd.DataFrame(dict(cx=[5.], cy=[6.], raio=[3.]), index=['r'])
        m = pd.concat([marks_of(['r', 'a']),
                       marks_of(['b'], 'PAPILA').assign(situacao='sem_disco', cx=np.nan)])
        d = dt.correct_discs(f, m, centers)
        self.assertEqual((d['r'].cx, d['r'].dd), (5, 6))                 # REFUGE vem da mascara, nao da marca
        self.assertEqual(d['a'].cx, 8)
        self.assertIsNone(d['b'])
        with self.assertRaisesRegex(RuntimeError, 'Faltam marcas.*ORIGA 1'):
            dt.correct_discs(f, m[m.image_id != 'a'], centers)
        found = pd.DataFrame(dict(cx=[1.], cy=[1.], raio=[1.]), index=['a'])
        self.assertEqual(dt.correct_discs(f, m[m.image_id != 'a'], centers, found)['a'].cx, 1)

    def test_excluded_photo_leaves_the_study(self):
        f = pd.DataFrame(dict(image_id=['r', 'a'], base=['REFUGE', 'ORIGA'], label=[1, 0]))
        centers = pd.DataFrame(dict(cx=[5.], cy=[6.], raio=[3.]), index=['r'])
        m = marks_of(['r', 'a']).assign(situacao='excluida', cx=np.nan, origem='')
        d = dt.correct_discs(f, m, centers)
        self.assertEqual((d['r'], d['a']), (None, None))                 # vale tambem para o REFUGE
        w = dt.without_disc_by_class(f, d, dt.excluded_ids(m))
        self.assertEqual((w.excluidas.sum(), w.sem_disco.sum(), w.avaliadas.sum()), (2, 0, 0))
        items = pd.DataFrame(dict(image_id=[f'r{i}' for i in range(10)], base='REFUGE', path=''))
        good = marks_of(items.image_id, 'REFUGE')
        good.loc[[0, 1], ['situacao', 'origem']] = ['excluida', '']
        c = dt.check_marks(items, good, pd.DataFrame(dict(cx=8., cy=8., raio=2.), index=items.image_id), CFG)
        self.assertEqual((c['aprovado'], len(c['controle'])), (True, 8))     # sai do controle, nao conta como erro

    def test_read_marks_refuses_bad_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'm.csv'
            self.assertEqual(len(dt.read_marks(p)), 0)
            for bad in (marks_of(['a', 'a']), marks_of(['a']).assign(raio=0), marks_of(['a']).assign(cx=np.nan),
                        marks_of(['a']).assign(situacao='x')):
                dt.save_marks(p, bad)
                with self.assertRaises(ValueError):
                    dt.read_marks(p)

    def test_control(self):
        items = pd.DataFrame(dict(image_id=[f'r{i}' for i in range(10)] + ['a'], base=['REFUGE'] * 10 + ['ORIGA'], path=''))
        centers = pd.DataFrame(dict(cx=8., cy=8., raio=2.), index=items.image_id[:10])
        run = lambda m: dt.check_marks(items, m, centers, CFG)
        empty = run(dt.read_marks('nao_existe.csv'))
        self.assertEqual((empty['completo'], empty['aprovado'], len(empty['controle'])), (False, False, 0))
        good = pd.concat([marks_of(items.image_id[:10], 'REFUGE'), marks_of(['a'])], ignore_index=True)
        self.assertEqual((run(good)['completo'], run(good)['aprovado']), (True, True))
        one, two = good.copy(), good.copy()
        one.loc[0, 'cx'] = 9.5                                           # 0,375 DD
        two.loc[[0, 1], 'situacao'] = 'sem_disco'
        self.assertTrue(run(one)['aprovado'])                            # 9 de 10
        self.assertFalse(run(two)['aprovado'])                           # 8 de 10
        self.assertFalse(run(good.assign(raio=2.4))['aprovado'])         # raio 20% maior
        self.assertFalse(run(good.iloc[1:])['aprovado'])                 # controle incompleto


class SessionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'marcas.csv'
        self.items = pd.DataFrame(dict(image_id=list('abcd'), base='ORIGA', path=[f'{Path(tmp.name)}/{i}.png' for i in 'abcd']))
        self.found = pd.DataFrame(dict(cx=10., cy=20., raio=5.), index=list('abcd'))
        self.tmp = tmp.name

    def open(self):
        return md.Session(self.items, self.found, self.path)

    def test_screen_conversion_within_one_pixel(self):
        for shape in ((512, 512), (1934, 2576), (1634, 1634), (2056, 2124)):
            s = md.fit_scale(shape, 1496, 674)
            for x, y in [(0, 0), (300, 217), (673, 555)]:
                sx, sy = md.to_screen(*md.to_original(x, y, s), s)
                self.assertLessEqual(max(abs(sx - x), abs(sy - y)), 1)
            self.assertLessEqual(max(shape[0] * s - 674, shape[1] * s - 1496), 1e-6)

    def test_clicks(self):
        self.assertEqual(md.circle_from_clicks((50, 50), (53, 20)), (50, 50, 30))
        self.assertIsNone(md.circle_from_clicks((50, 50), (80, 48)))     # borda do lado
        self.assertIsNone(md.circle_from_clicks((50, 50), (50, 50)))     # clique duplo

    def test_reopen_neither_loses_nor_repeats(self):
        s = self.open()
        s.record(seconds=2.)
        s.record((1., 2., 3.), 4.)
        self.assertIn('3.0 s por foto', s.progress())
        s = self.open()
        self.assertEqual((s.done, s.item.image_id), (2, 'c'))
        s.record_none()
        s = self.open()
        s.record()
        self.assertTrue(s.finished)
        m = dt.read_marks(self.path)
        self.assertEqual(m.image_id.tolist(), list('abcd'))
        self.assertEqual(m.situacao.tolist(), ['marcado', 'marcado', 'sem_disco', 'marcado'])
        self.assertEqual(m.origem.fillna('').tolist(), ['aceito', 'corrigido', '', 'aceito'])
        self.assertEqual(m.raio.fillna(0).tolist(), [5, 3, 0, 5])

    def test_back_replaces_the_mark(self):
        s = self.open()
        s.record((1., 2., 3.))
        s.back()
        self.assertEqual(s.circle(), (1, 2, 3))                          # mostra a marca, nao a sugestao
        s.record()
        self.assertEqual(dt.read_marks(self.path).origem.tolist(), ['corrigido'])
        s.back()
        s.record_none()
        s.back()
        s.record()
        m = dt.read_marks(self.path)
        self.assertEqual((len(m), m.situacao[0], m.cx[0], s.item.image_id), (1, 'marcado', 10, 'b'))

    def test_exclude_and_undo(self):
        s = self.open()
        s.exclude()
        self.assertEqual((s.item.image_id, dt.read_marks(self.path).situacao.tolist()), ('b', ['excluida']))
        s = self.open()
        self.assertEqual(s.item.image_id, 'b')                           # nao volta a aparecer
        s.back()
        s.record()
        self.assertEqual(dt.read_marks(self.path).situacao.tolist(), ['marcado'])

    def test_failed_write_does_not_advance(self):
        s = self.open()
        with patch.object(md, 'save_marks', side_effect=PermissionError):
            with self.assertRaises(OSError):
                s.record()
        self.assertEqual((s.done, s.position), (0, 0))

    def test_window(self):
        import tkinter as tk
        for p in self.items.path:
            gg.write_rgb(p, np.full((60, 80, 3), 90, np.uint8))
        s = self.open()
        try:
            w = md.Window(s)
        except tk.TclError as e:
            self.skipTest(f'sem tela: {e}')
        self.addCleanup(lambda: w.root.destroy())
        w.root.withdraw()
        def press(k, release=True):
            w.key(SimpleNamespace(keysym=k))
            if release:
                w.down.discard(k)
        at = lambda x, y: w.click(SimpleNamespace(x=x * w.scale, y=y * w.scale))
        texts = lambda: ' '.join([w.root.title(), w.status.cget('text'), w.message.cget('text')])
        self.assertNotIn('.png', texts())
        press('Return', release=False)
        press('Return')                                                  # tecla presa: nao aceita a segunda foto
        self.assertEqual(s.done, 1)
        at(30, 30)
        press('Return')                                                  # falta a borda
        self.assertEqual(s.done, 1)
        at(31, 18)
        press('Return')
        press('s')
        m = dt.read_marks(self.path)
        self.assertEqual(m.situacao.tolist(), ['marcado', 'marcado', 'sem_disco'])
        np.testing.assert_allclose(m.loc[1, ['cx', 'cy', 'raio']].astype(float), [30, 30, 12], atol=.02)
        press('BackSpace')
        self.assertIn('Ja marcada', texts())
        press('Return')
        press('Return')
        self.assertTrue(s.finished)
        press('Return')
        self.assertEqual(s.done, 4)
        press('BackSpace')
        press('Delete')
        self.assertEqual(dt.read_marks(self.path).situacao.tolist()[-1], 'excluida')


class ViewTests(unittest.TestCase):
    def test_marked_equals_auto_when_the_disc_is_the_same(self):
        from src.data import load_config
        from src.optic_disc import locate_disc
        from tests.test_optic_disc import synthetic_retina
        arch, rgb = load_config(ROOT), synthetic_retina()
        d = locate_disc(rgb, arch)
        same = Disc(d.cx, d.cy, d.radius, float('inf'), True)
        for marked, auto in (('MARCADO_25', 'DISCO_25'), ('MARCADO_40', 'ALWAYS3_DISCO')):
            np.testing.assert_array_equal(dt.marked_view(rgb, same, marked), gg.render_vista(rgb, arch, auto))

    def test_new_mark_new_view(self):
        rng = np.random.default_rng(0)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.png'
            gg.write_rgb(p, rng.integers(0, 255, (64, 64, 3)).astype(np.uint8))
            f, cfg = pd.DataFrame(dict(image_id=['x'], path=[str(p)])), dict(CFG, cache_novas=d, input_size=32)
            view = lambda cx: dt.load_views(ROOT, f, 'MARCADO_25', cfg, dict(x=Disc(cx, 30, 8, 9, True)))['x']
            first = view(20)
            self.assertFalse(np.array_equal(first, view(40)))
            np.testing.assert_array_equal(first, view(20))

    def test_cover_only_changes_the_disc(self):
        rgb = np.random.default_rng(0).integers(50, 200, (100, 100, 3)).astype(np.uint8)
        out = dt.cover_disc(rgb, Disc(40, 60, 8, 9, True), 1.25)
        yy, xx = np.ogrid[:100, :100]
        inside = np.hypot(xx - 40, yy - 60) <= 20
        np.testing.assert_array_equal(out[~inside], rgb[~inside])
        self.assertEqual(len(np.unique(out[inside], axis=0)), 1)


class DetectorTests(unittest.TestCase):
    def test_tables(self):
        f = pd.DataFrame(dict(image_id=list('abcd'), base='ORIGA', label=[1, 0, 0, 1]))
        discs = {i: Disc(50, 50, 10, 9, True) for i in 'abc'} | {'d': None}
        found = pd.DataFrame(dict(cx=[50, 65, 50, 5], cy=50., raio=[10, 10, 12, 10], confianca=[5, 3.2, 2.7, 4.],
                                  campo_ok=[True, True, True, True]), index=list('abcd'))
        t, per_image = dt.detector_table(f, discs, found, CFG)
        all_ = t[t.classe == 'todas'].iloc[0]
        self.assertEqual((all_.fotos, all_.sem_disco, all_.erros), (3, 1, 1))      # b: 0,75 DD
        self.assertAlmostEqual(all_.taxa_erro, 1 / 3)
        self.assertEqual(t[t.classe == 'glaucoma'].iloc[0].fotos, 1)
        covered = pd.DataFrame(dict(confianca=[2.6, 3.6, 9.], campo_ok=[True, True, False]), index=list('abc'))
        lock = dt.lock_table(per_image, covered, [2.5, 3.5]).set_index('corte')
        low, high = lock.loc[2.5], lock.loc[3.5]
        self.assertEqual((low.erros_barrados, low.acertos_barrados, low.cobertas_aceitas, low.sem_disco_aceitas), (0, 0, 2, 1))
        self.assertEqual((high.erros_barrados, high.acertos_barrados, high.cobertas_aceitas), (1, 1, 1))


class ReadingTests(unittest.TestCase):
    def comparisons(self, name, rows):
        """rows: (diferenca, veredito, ic95_alto) por base."""
        return pd.DataFrame([dict(comparacao=name, base=b, diferenca=d, veredito=v, ic95_alto=h)
                             for b, (d, v, h) in zip(CFG['bases'], rows)])

    def read(self, name, *rows):
        return dt.read_comparisons(self.comparisons(name, rows), CFG)[name]

    def test_t1_every_line(self):
        up, down = (.1, 'efeito', .2), (-.1, 'efeito', .0)
        small, wide = (.01, 'empate', .04), (.01, 'empate', .09)
        self.assertIn('gargalo', self.read('T1', up, up, down))
        self.assertIn('indicio', self.read('T1', up, small, small))
        self.assertIn('nao construir detector novo', self.read('T1', small, down, wide))
        self.assertIn('inconclusivo', self.read('T1', small, wide, wide))
        self.assertEqual(self.read('T1', up, up), 'incompleto')
        self.assertEqual(self.read('T1', up, up, (.1, 'sementes insuficientes', .2)), 'incompleto')

    def test_t2_t3(self):
        up, down, tie = (.1, 'efeito', .2), (-.1, 'efeito', 0.), (0., 'empate', .1)
        self.assertIn('2,5 DD', self.read('T2', up, up, tie))
        self.assertIn('4 DD', self.read('T2', down, down, up))
        self.assertEqual(self.read('T2', up, down, tie), 'sem largura melhor')
        self.assertIn('D12', self.read('T3', up, up, tie))
        self.assertIn('manter a HYBRID', self.read('T3', up, down, tie))

    def goal(self, scores_val, scores_test):
        """10 doentes (notas altas primeiro) e 10 saudaveis, uma semente."""
        rows = [dict(image_id=f'{s}{i}', split=s, truth=int(i < 10), score=v, seed=42, base='ORIGA' if s == 'test' else 'PAPILA',
                     fold='ORIGA', braco='MARCADO_25') for s, x in (('validation', scores_val), ('test', scores_test))
                for i, v in enumerate(x)]
        preds = pd.DataFrame(rows)
        by_class = pd.DataFrame(dict(base=['ORIGA'], rotulo=[1], antes=[10], depois=[10]))
        without = pd.DataFrame(dict(base=['ORIGA'], rotulo=[1], sem_disco=[2]))
        cfg = dict(CFG, bootstrap_repeats=2)
        g = dt.goal_table(gg.operating_table(preds, by_class, cfg), preds, without, cfg)
        return g.iloc[0], dt.read_goal(g)['ORIGA']

    def test_t4_every_line(self):
        apart, mixed = [.9] * 10 + [.1] * 10, [.5] * 20
        r, text = self.goal(apart, apart)
        self.assertEqual((r.atingiu_meta, r.fn, r.espec_roc95, r.doentes_sem_disco, r.papel), ('sim', 0, 1, 2, 'teto'))
        self.assertIn('meta atingida', text)
        r, text = self.goal(apart, [.4] * 10 + [.1] * 10)                # separa, mas todos abaixo do limiar
        self.assertEqual((r.atingiu_meta, r.fn, r.espec_roc95), ('nao', 10, 1))
        self.assertIn('calibracao local', text)
        r, text = self.goal(apart, mixed)
        self.assertEqual((r.atingiu_meta, r.espec_roc95), ('nao', 0))
        self.assertIn('mais dados', text)

    def test_t4_without_the_ceiling_arm_is_incomplete(self):
        g = pd.DataFrame(dict(base=['ORIGA'], braco=['HYBRID'], leitura=['nao separa bem']))
        self.assertIn('incompleto', dt.read_goal(g)['ORIGA'])


class StudyTest(unittest.TestCase):
    def setUp(self):
        from tests.test_multibase import make_base
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        rng = np.random.default_rng(0)
        for b in CFG['bases']:
            make_base(root, b, [1, 0] * 10)
            for f in (root / b / 'images').iterdir():
                cv2.imwrite(str(f), rng.integers(30, 200, (16, 16, 3)).astype(np.uint8))
        pd.DataFrame(dict(base=['ORIGA'], image_id=['ORIGA_0'], p50=[10])).to_csv(root / 'imagens.csv', index=False)
        pd.DataFrame(columns=['base', 'image_id', 'motivo', 'veredito']).to_csv(root / 'revisao.csv', index=False)
        pd.DataFrame(dict(image_id_a=['REFUGE_1'], image_id_b=['REFUGE_3'])).to_csv(root / 'pares.csv', index=False)
        pd.DataFrame(dict(image_id=[f'REFUGE_{i}' for i in range(20)], true_cx=8., true_cy=8., true_dd=4.)).to_csv(
            root / 'centros.csv', index=False)
        self.marks = pd.concat([marks_of([f'{b}_{i}' for i in range(20)], b) for b in CFG['bases']], ignore_index=True)
        self.marks.loc[self.marks.image_id == 'PAPILA_4', ['situacao', 'cx']] = ['sem_disco', np.nan]
        dt.save_marks(root / 'marcas.csv', self.marks)
        self.cfg = dict(CFG, epochs=1, batch_size=4, input_size=16, bootstrap_repeats=5, cache_dir=str(root / 'cache'),
                        cache_novas=str(root / 'novas'), output_root=str(root / 'out'), pares=str(root / 'pares.csv'),
                        discos_marcados=str(root / 'marcas.csv'), centros_refuge=str(root / 'centros.csv'),
                        descarte=dict(imagens=str(root / 'imagens.csv'), revisao=str(root / 'revisao.csv'), limite_p50=30))

    def run_study(self, **k):
        resize = lambda rgb, cfg, policy, size, **kw: cv2.resize(rgb, (size, size))
        with patch.object(gg, 'create_model', tiny), patch.object(gb, 'render_view', resize), \
                patch.object(gg, 'render_vista', resize):
            return dt.run_study(ROOT, self.root, self.cfg, **k)

    def test_full_study_resume_and_refusal(self):
        out = self.run_study()
        for f in ('descartadas', 'descarte_por_classe', 'bases_usadas', 'sem_disco_por_classe', 'divisao_ORIGA', 'epocas',
                  'auc_dentro_fora', 'resumo_dentro_fora', 'pontos_de_operacao', 'comparacoes', 'meta', 'all_predictions'):
            self.assertTrue((out / f'{f}.csv').is_file(), f)
        self.assertTrue(json.loads(next(out.glob('ambiente_treino_*.json')).read_text(encoding='utf8'))['finished_ok'])
        report = (out / 'RELATORIO.md').read_text(encoding='utf8')
        for text in ('teto, nao politica', '- T1: ', '- T4, PAPILA: ', 'aprovado', 'Pendente: rode --detector'):
            self.assertIn(text, report)
        self.assertNotIn('PILOTO', report)
        self.assertNotIn(str(self.root), report)
        self.assertEqual(len(list(out.glob('teste_*/seed_*/*/predictions.csv'))), 45)

        preds, meta = pd.read_csv(out / 'all_predictions.csv'), pd.read_csv(out / 'meta.csv')
        self.assertNotIn('PAPILA_4', set(preds.image_id))                # sai de todos os bracos
        self.assertIn('PAPILA_4', set(pd.read_csv(out / 'divisao_PAPILA.csv').image_id))    # mas so depois da divisao
        self.assertEqual(preds[preds.split == 'test'].groupby(['fold', 'seed', 'braco']).size().groupby('fold').nunique().max(), 1)
        w = pd.read_csv(out / 'sem_disco_por_classe.csv').set_index(['base', 'rotulo']).sem_disco
        self.assertEqual((w['PAPILA', 1], w.sum()), (1, 1))
        self.assertEqual(meta.groupby('base').doentes_sem_disco.first().to_dict(), dict(ORIGA=0, PAPILA=1, REFUGE=0))
        self.assertEqual((len(meta), len(pd.read_csv(out / 'comparacoes.csv'))), (15, 12))

        with patch.object(gg, 'train_views', side_effect=AssertionError('nao devia treinar')):
            self.run_study()
        self.marks.loc[self.marks.image_id == 'ORIGA_1', 'cx'] = 9.
        dt.save_marks(self.root / 'marcas.csv', self.marks)
        with self.assertRaisesRegex(RuntimeError, 'marcas do disco mudaram'):
            self.run_study()

    def test_missing_marks(self):
        dt.save_marks(self.root / 'marcas.csv', self.marks[self.marks.base != 'ORIGA'])
        with self.assertRaisesRegex(RuntimeError, 'Faltam marcas.*ORIGA 19'):
            self.run_study()
        self.assertFalse((self.root / 'out').exists())
        out = self.run_study(arms=['MARCADO_25', 'AUTO_25'], seeds=[42], folds=['PAPILA'], fallback=True)
        report = (out / 'RELATORIO.md').read_text(encoding='utf8')
        self.assertIn('PILOTO', report)
        self.assertIn('- T1: incompleto', report)

    def test_detector_evaluation(self):
        table, lock = dt.evaluate_detector(ROOT, self.root, self.cfg)
        self.assertEqual(table[table.classe == 'todas'].set_index('base').sem_disco.to_dict(), dict(ORIGA=0, PAPILA=1, REFUGE=0))
        self.assertEqual(len(lock), 3 * len(CFG['cortes_trava']))
        with patch.object(dt, 'locate_disc', side_effect=AssertionError('devia vir do cache')):
            dt.detections(ROOT, gg.prepare(ROOT, self.root, self.cfg)['frame'], self.cfg)


class ShaTest(unittest.TestCase):
    def test_line_endings_do_not_change_the_hash(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / 'a', Path(d) / 'b'
            a.write_bytes(b'x\n1\n'); b.write_bytes(b'x\r\n1\r\n')
            self.assertEqual(dt._sha256(a), dt._sha256(b))
            b.write_bytes(b'x\n2\n')
            self.assertNotEqual(dt._sha256(a), dt._sha256(b))


class CliTest(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/disco_teto.py'), '--help'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        for option in ('--marcar', '--conferir', '--detector', '--piloto', '--retomar', '--exigir-gpu', '--bracos'):
            self.assertIn(option, r.stdout)


if __name__ == '__main__':
    unittest.main()
