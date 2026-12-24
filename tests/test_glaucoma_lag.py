"""Estudo P05: LAG sem vazamento, escala do disco, DUAS, leitura G1 a G4 e estudo (imagens artificiais)."""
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

from src import disco_teto as dt
from src import efficientnet as ef
from src import glaucoma_generalizacao as gg
from src import glaucoma_lag as gl
from src.optic_disc import Disc

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/glaucoma_lag.json').read_text(encoding='utf8'))
P04 = json.loads((ROOT / 'config/efficientnet.json').read_text(encoding='utf8'))
OLD = CFG['bases_antigas']
PAIR = ['image_id_a', 'image_id_b']
CROSS = ['base_a', 'image_id_a', 'base_b', 'image_id_b']


class Tiny(torch.nn.Module):
    def __init__(self, outputs=1):
        super().__init__()
        torch.manual_seed(0)
        self.f = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, outputs))

    def forward(self, x):
        return self.f(x)


def tiny(name, seed, pretrained, outputs=1):
    return Tiny(outputs)


def fake_views(root, frame, vista, cfg):
    return {i: np.full((8, 8, 3), 60 + 30 * (sum(map(ord, i + vista)) % 5), np.uint8) for i in frame.image_id}


def artificial(n=30):
    rows = [dict(image_id=f'{b}_{i:02d}', path='', mask_path='', base=b, camera='', label=int(i % 3 == 0))
            for b in [*OLD, 'LAG'] for i in range(n)]
    frame = pd.DataFrame(rows).assign(group=lambda f: f.image_id)
    return dict(frame=frame, cruzadas=pd.DataFrame(columns=CROSS),
                usadas=pd.DataFrame(dict(base=['X'], usadas=[1])),
                descartadas=pd.DataFrame(dict(base=['X'], image_id=['x'], motivo='muito_escura', tarefa='glaucoma')))


def scale(approved=True, fov=27.0):
    return dict(completo=True, marcadas=60, fotos=60, sem_disco=0, aceitas_sem_corrigir=0, fov_degrees=fov,
                erro_diametro=.1, centro_errado=.0, conferidas=30, aprovado=approved,
                por_foto=pd.DataFrame(dict(image_id=['a'])))


class ConfigTests(unittest.TestCase):
    def test_jobs_are_the_42_of_the_plan(self):
        jobs = [(a['nome'], a['com_lag'], fold) for a, fold in gl.jobs_for(CFG)]
        self.assertEqual(len(jobs) * len(CFG['seeds']), 42)
        self.assertEqual(sum(fold == 'LAG' for *_, fold in jobs) * 3, 6)
        self.assertFalse([j for j in jobs if j[1] and j[2] == 'LAG'])
        for wrong in ((['X'], None), (None, ['X'])):
            with self.assertRaises(ValueError):
                gl.jobs_for(CFG, *wrong)

    def test_training_parameters_are_those_of_p04(self):
        for key in ('seeds', 'split_seed', 'fracoes', 'batch_size', 'epochs', 'patience', 'learning_rate',
                    'weight_decay', 'pretrained', 'primary_target', 'aumento', 'pares', 'duplicatas', 'cache_dir',
                    'descarte', 'exclude_splits'):
            self.assertEqual(CFG[key], P04[key], key)
        self.assertEqual(OLD, P04['doencas']['glaucoma'])

    def test_no_image_function_receives_label(self):
        for f in (gl.load_views, gl.color_and_field, gl.field_diameter, gl.fov_from_marks, gl.scale_items, gl._locate):
            self.assertFalse({'label', 'rotulo', 'truth'} & set(inspect.signature(f).parameters))


class AuditTests(unittest.TestCase):
    def test_color_and_field(self):
        from src.data import load_config
        rgb = np.zeros((200, 200, 3), np.uint8)
        cv2.circle(rgb, (100, 100), 80, (200, 100, 100), -1)
        t = gl.color_and_field(rgb, load_config(ROOT))
        self.assertAlmostEqual(t['cor_fracao_vermelho'], .5, delta=.02)
        self.assertAlmostEqual(t['area_campo'], np.pi * 80 ** 2 / 200 ** 2, delta=.02)

    def test_shortcut_has_no_direction(self):
        n = np.arange(10.)
        f = pd.DataFrame(dict(rotulo=[1] * 5 + [0] * 5, cor_vermelho=n, area_campo=1., p50=-n, contrast=n, nitidez=n,
                              bytes=n))
        t = gl.shortcut_table(f).set_index('medida')
        self.assertEqual((t.auc['cor_vermelho'], t.auc['p50'], t.auc['area_campo']), (1.0, 1.0, .5))
        self.assertEqual((t.criterio['cor_vermelho'], t.criterio['p50']), ('sim', ''))


class ReadLagTests(unittest.TestCase):
    def write(self, d):
        folder, audit = d / 'LAG/LAG', d / 'auditoria'
        (folder / 'images').mkdir(parents=True)
        audit.mkdir()
        ids = [f'LAG_{i}' for i in range(8)]
        for i in ids:
            (folder / 'images' / f'{i}.png').write_bytes(b'x')
        pd.DataFrame(dict(image_id=ids, file=[f'images/{i}.png' for i in ids], glaucoma=[0, 1] * 4)).to_csv(
            folder / 'labels.csv', index=False)
        pd.DataFrame(dict(base='LAG', image_id=ids, p50=[10, *[90] * 7])).to_csv(audit / 'imagens.csv', index=False)
        pd.DataFrame([('LAG', 'LAG_1', 'LAG', 'LAG_2'), ('LAG', 'LAG_7', 'ORIGA', 'ORIGA_1')], columns=CROSS).to_csv(
            audit / 'duplicatas.csv', index=False)
        pd.DataFrame([('LAG_2', 'LAG_3')], columns=PAIR).to_csv(audit / 'pares_mesmo_olho.csv', index=False)
        (audit / 'RELATORIO.md').write_text('x')
        review = d / 'revisao.csv'
        pd.DataFrame(columns=['base', 'image_id', 'motivo', 'veredito']).to_csv(review, index=False)
        return dict(CFG, auditoria_root=str(audit), descarte=dict(CFG['descarte'], revisao=str(review)),
                    escala=dict(CFG['escala'], fotos=6, ajuste=3))

    def test_dark_groups_cross_and_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self.write(Path(tmp))
            r = gl.read_lag(ROOT, tmp, cfg)
            items = gl.scale_items(ROOT, tmp, cfg)
            again = gl.scale_items(ROOT, tmp, cfg)
        self.assertEqual(r['descartadas'].image_id.tolist(), ['LAG_0'])
        g = r['frame'].set_index('image_id').group
        self.assertEqual(g['LAG_1'], g['LAG_3'])
        self.assertEqual(g.nunique(), 5)
        self.assertEqual(r['cruzadas'].image_id_b.tolist(), ['ORIGA_1'])
        self.assertEqual(items.parte.tolist(), ['ajuste'] * 3 + ['conferencia'] * 3)
        self.assertEqual(items.columns.tolist(), ['image_id', 'base', 'path', 'parte'])
        self.assertNotIn('LAG_0', set(items.image_id))
        pd.testing.assert_frame_equal(items, again)

    def test_needs_the_audit(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            gl.read_lag(ROOT, tmp, dict(CFG, auditoria_root=str(Path(tmp) / 'nada')))


class SplitTests(unittest.TestCase):
    def test_no_group_or_copy_crosses(self):
        data = artificial()
        data['frame']['group'] = data['frame'].base + (data['frame'].image_id.str[-2:].astype(int) // 2).astype(str)
        pairs = [('LAG', f'LAG_{i:02d}', 'ORIGA', f'ORIGA_{i:02d}') for i in range(30)]
        data['cruzadas'] = pd.DataFrame(pairs, columns=CROSS)
        for fold, with_lag in [('LAG', False)] + [(b, True) for b in OLD]:
            s = gl.split_for(data, fold, CFG, with_lag)
            self.assertEqual(set(s[s.base == fold].split), {'test'})
            self.assertEqual((s.base == fold).sum(), 30)
            self.assertNotIn('test', set(s[s.base != fold].split))
            self.assertEqual(s.groupby('group').split.nunique().max(), 1)
            part = s.set_index('image_id').split
            for _, a, _, b in pairs:
                if a in part and b in part:
                    self.assertEqual(part[a], part[b])

    def test_old_bases_are_split_as_in_p04_with_and_without_lag(self):
        data = artificial()
        old = data['frame'][data['frame'].base != 'LAG'].reset_index(drop=True)
        p04 = ef.split_fold(old, 'ORIGA', P04)
        pd.testing.assert_frame_equal(gl.split_for(data, 'ORIGA', CFG, False), p04)
        s = gl.split_for(data, 'ORIGA', CFG, True)
        self.assertIn('LAG', set(s.base))
        pd.testing.assert_frame_equal(s[s.base != 'LAG'].reset_index(drop=True), p04)


class ScaleTests(unittest.TestCase):
    def setUp(self):
        self.items = pd.DataFrame(dict(image_id=[f'L{i}' for i in range(10)], base='LAG', path='x',
                                       parte=['ajuste'] * 5 + ['conferencia'] * 5))
        self.marks = pd.DataFrame(dict(image_id=self.items.image_id, base='LAG', cx=250., cy=250., raio=50.,
                                       situacao='marcado', origem='corrigido'))

    def check(self, marks, detector=lambda rgb, arch, fov: Disc(250., 250., 50., 9., True)):
        with patch('src.data.read_rgb', return_value=np.zeros((4, 4, 3), np.uint8)), \
                patch.object(gl, 'field_diameter', return_value=500.), patch.object(gl, '_locate', detector):
            return gl.check_scale(ROOT, self.items, marks, CFG)

    def test_fov(self):
        self.assertEqual(gl.fov_from_marks([100, 100], [700, 700]), 45.0)
        self.assertEqual(gl.fov_from_marks([200, 200, 900], [700, 700, 700]), 22.5)

    def test_only_the_first_part_sets_the_scale(self):
        s = self.check(self.marks)
        self.assertEqual((s['fov_degrees'], s['aprovado'], s['conferidas']), (round(45 / 1.4, 1), True, 5))
        self.marks.loc[5:, 'raio'] = 80.
        s = self.check(self.marks)
        self.assertEqual(s['fov_degrees'], round(45 / 1.4, 1))
        self.assertFalse(s['aprovado'])                            # diametro 37% menor na conferencia

    def test_wrong_center_and_missing_marks(self):
        far = self.check(self.marks, lambda rgb, arch, fov: Disc(320., 250., 50., 9., True))
        self.assertEqual((far['centro_errado'], far['aprovado']), (1.0, False))
        s = self.check(self.marks.iloc[:9])
        self.assertEqual((s['completo'], s['aprovado'], s['fov_degrees']), (False, False, None))
        self.assertIn('Faltam marcas', gl.scale_text(s, CFG))
        self.marks.loc[9, 'situacao'] = 'sem_disco'
        s = self.check(self.marks)
        self.assertEqual((s['sem_disco'], s['conferidas'], s['aprovado']), (1, 4, True))

    def test_training_needs_approved_scale_equal_to_config(self):
        cfg = dict(CFG, lag=dict(CFG['lag'], fov_degrees=27.0))
        gl.require_scale(scale(), cfg)
        for s in (scale(approved=False), scale(fov=30.0)):
            with self.assertRaises(RuntimeError):
                gl.require_scale(s, cfg)

    def test_detector_follows_the_scale(self):
        from src.data import load_config
        rgb = np.zeros((500, 500, 3), np.uint8)
        cv2.circle(rgb, (250, 250), 245, (120, 60, 30), -1)
        cv2.circle(rgb, (330, 250), 60, (250, 200, 120), -1)       # disco com 24% da largura
        arch = load_config(ROOT)
        field = gl.field_diameter(rgb, arch, 768)
        self.assertAlmostEqual(field, 490, delta=6)
        d = gl._locate(rgb, arch, gl.fov_from_marks([120], [field]))
        self.assertAlmostEqual(d.dd, 120, delta=15)
        self.assertLess(np.hypot(d.cx - 330, d.cy - 250), 40)


class ViewTests(unittest.TestCase):
    def test_only_the_lag_crop_uses_the_new_scale(self):
        with tempfile.TemporaryDirectory() as tmp:
            photo = Path(tmp) / 'a.png'
            gg.write_rgb(photo, np.random.default_rng(0).integers(0, 255, (60, 60, 3), np.uint8))
            frame = pd.DataFrame(dict(image_id=['LAG_a', 'ORIGA_a'], base=['LAG', 'ORIGA'], path=str(photo)))
            cfg = dict(CFG, cache_novas=tmp, tamanho=16, lag=dict(CFG['lag'], fov_degrees=27.0))
            calls, asked = [], []

            def views(root, f, vista, size, profile, c):
                asked.append((vista, f.image_id.tolist()))
                return {i: np.zeros((size, size, 3), np.uint8) for i in f.image_id}

            def locate(rgb, arch, fov):
                calls.append(fov)
                return Disc(30., 30., 8., 9., True)
            with patch.object(ef, 'load_views', views), patch.object(gl, '_locate', locate):
                v = gl.load_views(ROOT, frame, 'DISCO_25', cfg)
                gl.load_views(ROOT, frame, 'DISCO_25', cfg)         # usa o cache
                gl.load_views(ROOT, frame, 'HYBRID', cfg)
                with self.assertRaises(RuntimeError):
                    gl.load_views(ROOT, frame, 'DISCO_25', dict(cfg, lag=dict(CFG['lag'], fov_degrees=None)))
        self.assertEqual(set(v), {'LAG_a', 'ORIGA_a'})
        self.assertEqual(calls, [27.0])
        self.assertEqual(asked[0], ('DISCO_25', ['ORIGA_a']))
        self.assertEqual(asked[2], ('HYBRID', ['LAG_a', 'ORIGA_a']))


def fake_preds(folds=(*OLD, 'LAG'), seeds=(42, 43, 44)):
    """Notas com ruido; todos os bracos treinados do config."""
    frame, rows = artificial()['frame'], []
    for arm, fold in gl.jobs_for(CFG, None, list(folds)):
        for seed in seeds:
            s = gl.split_for(artificial(), fold, CFG, arm['com_lag'])
            s = s[s.split != 'train']
            rng = np.random.default_rng([seed, len(arm['nome']), len(fold)])
            rows.append(pd.DataFrame(dict(image_id=s.image_id, split=s.split, truth=s.label, base=s.base, seed=seed,
                                          score=np.clip(.4 * s.label + rng.uniform(.05, .55, len(s)), 0, 1),
                                          tarefa='glaucoma', fold=fold, braco=arm['nome'])))
    return pd.concat(rows, ignore_index=True), frame.set_index('image_id').group


class TableTests(unittest.TestCase):
    def test_mean_in_logit(self):
        np.testing.assert_allclose(gl.mean_in_logit([.5, .9, .8], [.5, .9, .2]), [.5, .9, .5])
        self.assertTrue(np.isfinite(gl.mean_in_logit([0., 1.], [1., 1.])).all())

    def test_combined_uses_same_seed_and_photo(self):
        preds, _ = fake_preds(['LAG', 'ORIGA'])
        t = gl.add_combined(preds, CFG)
        key = ['fold', 'seed', 'split', 'image_id']
        parts = {a: g.set_index(key).score for a, g in t.groupby('braco')}
        self.assertEqual(set(t[t.fold == 'LAG'].braco), {'INTEIRA', 'DISCO25', 'DUAS'})
        self.assertEqual(len(parts['DUAS']), len(parts['INTEIRA']))
        k = parts['DUAS'].index[7]
        self.assertAlmostEqual(parts['DUAS'][k], gl.mean_in_logit(parts['INTEIRA'][k], parts['DISCO25'][k]).item())

    def test_test_scores_change_no_threshold_and_no_best_arm(self):
        preds, _ = fake_preds()

        def choices(p):
            p = gl.add_combined(p, CFG)
            s = gl.per_seed(p, .95)
            g = gl.goal_table(p, s, CFG)
            return s[['base', 'braco', 'seed', 'limiar_f1', 'limiar_sens']], g[['base', 'braco', 'melhor_na_validacao']]
        before = choices(preds)
        other = preds.copy()
        test = other.split == 'test'
        other.loc[test, 'score'] = np.random.default_rng(1).uniform(0, 1, test.sum())
        for a, b in zip(before, choices(other)):
            pd.testing.assert_frame_equal(a, b)
        self.assertEqual(before[1].groupby('base').melhor_na_validacao.apply(lambda v: (v == 'sim').sum()).tolist(),
                         [1] * 4)

    def test_best_arm_ignores_the_validation_of_lag(self):
        preds, _ = fake_preds(['ORIGA'])
        s = gl.per_seed(preds, .95)
        before = gl.goal_table(preds, s, CFG).auc_val_comum
        preds.loc[(preds.split == 'validation') & (preds.base == 'LAG'), 'score'] = .5
        pd.testing.assert_series_equal(gl.goal_table(preds, s, CFG).auc_val_comum, before)

    def test_comparisons(self):
        preds, groups = fake_preds()
        preds = gl.add_combined(preds, CFG)
        cfg = dict(CFG, bootstrap_repeats=20)
        s = gl.per_seed(preds, .95)
        t = gl.compare_arms(s, preds, groups, cfg)
        self.assertEqual(len(t), (4 * 3 + 2) * 2)                   # no LAG so G2 e G3
        self.assertEqual(set(t[t.base == 'LAG'].leitura), {'G2', 'G3'})
        r = t[(t.leitura == 'G2') & (t.base == 'LAG') & (t.metrica == 'auc')].iloc[0]
        a = s[(s.base == 'LAG')].groupby('braco').auc.mean()
        self.assertAlmostEqual(r.diferenca, a['DISCO25'] - a['INTEIRA'])

    def test_check_p04(self):
        ref = pd.DataFrame([dict(tarefa='glaucoma', base=b, braco=a, auc=.80) for b in OLD for a in
                            CFG['bracos_p04'].values()])
        new = pd.DataFrame([dict(base=b, braco=a, auc=.70 if (b, a) == ('ORIGA', 'DISCO25') else .82)
                            for b in OLD for a in CFG['bracos_p04']])
        t = gl.check_p04(new, ref, CFG)
        self.assertEqual(len(t), 6)
        self.assertEqual(t[t.confere == 'nao'][['base', 'braco']].values.tolist(), [['ORIGA', 'DISCO25']])


class ReadingTests(unittest.TestCase):
    def answers(self, specs=(.6, .6, .6, .6), seeds=3, **changes):
        """changes: 'G1_ORIGA'=(veredito, diferenca, ic_baixo) ou None para tirar a linha."""
        values = {(k, b): ('efeito', .1, .05) for k, *_ in gl.LEITURAS for b in [*OLD, 'LAG']
                  if not (k.startswith('G1') and b == 'LAG')}
        for key, v in changes.items():
            k = tuple(key.split('_'))
            values.pop(k) if v is None else values.__setitem__(k, v)
        arms = {k: (a, b) for k, a, b in gl.LEITURAS}
        c = pd.DataFrame([dict(leitura=k, metrica='auc', base=b, braco_a=arms[k][0], braco_b=arms[k][1], veredito=v,
                               diferenca=d, ic95_baixo=low) for (k, b), (v, d, low) in values.items()])
        goal = pd.DataFrame([dict(base=b, braco='DUAS', sementes=seeds, melhor_na_validacao='sim',
                                  atingiu='sim' if v >= .5 else 'nao') for b, v in zip([*OLD, 'LAG'], specs)])
        return gl.read_criteria(c, goal, CFG).set_index('leitura')

    def test_all_in_favor(self):
        t = self.answers()
        self.assertEqual(t.resposta.to_dict(), dict(G1='a favor', G2='a favor', G3='a favor', G4='a favor'))
        self.assertIn('D12', t.acao['G2'])

    def test_g1_needs_two_old_bases_and_no_interval(self):
        tie = ('empate', .1, .05)
        self.assertEqual(self.answers(G1_ORIGA=('efeito', .1, -.05)).resposta['G1'], 'a favor')
        self.assertEqual(self.answers(G1_ORIGA=tie).resposta['G1'], 'a favor')
        self.assertEqual(self.answers(G1_ORIGA=tie, G1_PAPILA=('efeito', -.1, -.2)).resposta['G1'], 'nao')
        self.assertEqual(self.answers(G1_ORIGA=None).resposta['G1'], 'incompleto')

    def test_g2_and_g3_read_only_lag_and_need_the_interval(self):
        for k in ('G2', 'G3'):
            self.assertEqual(self.answers(**{f'{k}_ORIGA': ('efeito', -.1, -.2)}).resposta[k], 'a favor')
            self.assertEqual(self.answers(**{f'{k}_LAG': ('efeito', .1, -.01)}).resposta[k], 'nao')
            self.assertEqual(self.answers(**{f'{k}_LAG': ('empate', .1, .05)}).resposta[k], 'nao')
            self.assertEqual(self.answers(**{f'{k}_LAG': ('sementes insuficientes', .1, .05)}).resposta[k],
                             'incompleto')

    def test_g4_needs_three_of_four_bases(self):
        self.assertEqual(self.answers((.6, .6, .4, .5)).resposta['G4'], 'a favor')
        self.assertEqual(self.answers((.6, .6, .4, .4)).resposta['G4'], 'nao')
        self.assertEqual(self.answers((.6, .6, .6)).resposta['G4'], 'incompleto')
        self.assertEqual(self.answers(seeds=1).resposta['G4'], 'incompleto')


class StudyTests(unittest.TestCase):
    def test_full_study_with_tiny_model_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, loaded = Path(tmp) / 'saida', []
            cfg = dict(CFG, epochs=1, bootstrap_repeats=5, pretrained='none', cache_novas=tmp,
                       lag=dict(CFG['lag'], fov_degrees=27.0))

            def views(root, frame, vista, c):
                loaded.append(set(frame.base))
                return fake_views(root, frame, vista, c)
            with patch.object(gl, 'prepare', return_value=artificial()), patch.object(gl, 'load_views', views), \
                    patch.object(ef, 'create_model', tiny), patch.object(gl, 'scale_items', return_value=None), \
                    patch.object(gl, 'check_scale', return_value=scale()) as checked:
                gl.run_study(ROOT, tmp, cfg, out=out)
                stamps = {f: f.stat().st_mtime_ns for f in out.glob('teste_*/seed_*/*/predictions.csv')}
                gl.run_study(ROOT, tmp, cfg, out=out)                    # retoma sem repetir
                self.assertEqual(stamps, {f: f.stat().st_mtime_ns for f in stamps})
                with self.assertRaises(RuntimeError):
                    gl.run_study(ROOT, tmp, dict(cfg, batch_size=8), out=out)
                pilot = gl.run_study(ROOT, tmp, cfg, None, [42], ['PAPILA'], Path(tmp) / 'piloto')
                calls = checked.call_count
                loaded.clear()
                gl.run_study(ROOT, tmp, cfg, ['INTEIRA', 'DISCO25'], [42], ['PAPILA'], Path(tmp) / 'p04')
                self.assertEqual(checked.call_count, calls)              # sem o LAG, nao precisa de marcas
                self.assertEqual(loaded, [set(OLD)] * 2)
            self.assertEqual(len(stamps), 42)
            for name in ('resultado', 'comparacoes', 'meta', 'leitura', 'validacao_por_base', 'epocas', 'contagens',
                         'escala_disco', 'divisao_LAG', 'divisao_ORIGA', 'divisao_ORIGA_COM_LAG'):
                self.assertTrue((out / f'{name}.csv').is_file(), name)
            self.assertNotIn('incompleto', set(pd.read_csv(out / 'leitura.csv').resposta))
            self.assertEqual(set(pd.read_csv(pilot / 'leitura.csv').resposta), {'incompleto'})
            self.assertFalse((pilot / 'teste_LAG').exists())

    def test_refuses_without_approved_scale(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(gl, 'prepare', return_value=artificial()), \
                patch.object(gl, 'scale_items', return_value=None), \
                patch.object(gl, 'check_scale', return_value=scale(approved=False)):
            with self.assertRaises(RuntimeError):
                gl.run_study(ROOT, tmp, CFG, out=Path(tmp) / 'saida')
            self.assertFalse((Path(tmp) / 'saida').exists())


class CliTests(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/glaucoma_lag.py'), '--help'],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('--escala', r.stdout)


if __name__ == '__main__':
    unittest.main()
