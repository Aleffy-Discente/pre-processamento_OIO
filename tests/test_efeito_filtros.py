"""Estudo P07: bracos, fotos pioradas, ativacao, limiar, criterio e estudo completo (imagens artificiais)."""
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

from src import efeito_filtros as ef7
from src import efficientnet as ef
from src.data import load_config

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/efeito_filtros.json').read_text(encoding='utf8'))
ARCH = load_config(ROOT)


class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__()
        torch.manual_seed(0)
        self.f = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 1))

    def forward(self, x):
        return self.f(x)


def tiny(name, seed, pretrained, outputs=1):
    return Tiny()


def fundus(value=110, side=160):
    """Disco claro com textura sobre fundo preto."""
    rgb = np.zeros((side, side * 5 // 4, 3), np.uint8)
    cv2.circle(rgb, (side * 5 // 8, side // 2), side * 45 // 100, (value, value // 2, value // 4), -1)
    noise = np.random.default_rng(value).integers(0, 30, rgb.shape, np.uint8)
    return np.where(rgb > 0, cv2.add(rgb, noise), 0).astype(np.uint8)


class ViewTests(unittest.TestCase):
    def test_config(self):
        self.assertEqual(CFG['bracos'], ['GEOMETRY', 'HYBRID', 'ALWAYS3'])
        self.assertEqual(CFG['seeds'], [42, 43, 44])
        self.assertEqual(CFG['degradacoes'], dict(dark=2, shade=2, contrast=2, blur=3))

    def test_no_processing_function_receives_label(self):
        for f in (ef7.load_views, ef7.policy_output, ef7.degraded_photos, ef7.photo_views, ef7.field_mask,
                  ef7.reduce_long):
            self.assertNotIn('label', inspect.signature(f).parameters, f.__name__)

    def test_same_output_as_p04_for_hybrid_and_no_filter_for_geometry(self):
        from src.glaucoma_binary import render_view
        rgb = fundus()
        image, reason = ef7.policy_output(rgb, ARCH, 'GEOMETRY', 'glaucoma')
        self.assertEqual(reason, '')
        hybrid = ef7.resize_view(ef7.policy_output(rgb, ARCH, 'HYBRID', 'glaucoma')[0], 224)
        np.testing.assert_array_equal(hybrid, render_view(rgb, ARCH, 'HYBRID', 224))
        always = ef7.policy_output(rgb, ARCH, 'ALWAYS3', 'glaucoma')[0]
        self.assertGreater(np.abs(always.astype(int) - image.astype(int)).sum(), 0)

    def test_reduce_never_enlarges(self):
        self.assertEqual(ef7.reduce_long(np.zeros((300, 600, 3), np.uint8), 200).shape, (100, 200, 3))
        self.assertEqual(ef7.reduce_long(np.zeros((30, 60, 3), np.uint8), 200).shape, (30, 60, 3))

    def test_degrade_comes_before_preprocessing_and_arms_get_the_same_photo(self):
        calls = []
        real_degrade, real_policy = ef7.degrade, ef7.policy_output

        def spy_degrade(rgb, mask, kind, level, seed):
            out = real_degrade(rgb, mask, kind, level, seed)
            calls.append(('degrade', kind, out.tobytes()))
            return out

        def spy_policy(rgb, arch, policy, profile):
            calls.append(('policy', policy, rgb.tobytes()))
            return real_policy(rgb, arch, policy, profile)

        cfg = dict(CFG, lado_degradacao=120)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'a.png'
            cv2.imwrite(str(path), cv2.cvtColor(fundus(), cv2.COLOR_RGB2BGR))
            with patch.object(ef7, 'degrade', spy_degrade), patch.object(ef7, 'policy_output', spy_policy):
                views, rows = ef7.photo_views(path, 'a', ARCH, cfg, CFG['bracos'], 'dr')
        self.assertEqual(len(views), 5 * 3)
        self.assertEqual(len(rows), 6 * 3)                   # original + referencia reduzida + 4 pioras
        for kind in cfg['degradacoes']:
            made = next(i for i, c in enumerate(calls) if c[:2] == ('degrade', kind))
            used = [(i, c[1]) for i, c in enumerate(calls) if c[0] == 'policy' and c[2] == calls[made][2]]
            self.assertEqual(sorted(a for _, a in used), sorted(CFG['bracos']), kind)
            self.assertTrue(all(i > made for i, _ in used))
        table = ef7.activation_table(rows)
        self.assertEqual(float(table[table.braco == 'GEOMETRY'].alteradas_pct.sum()), 0.0)

    def test_activation_counts(self):
        t = ef7.activation_table([('original', 'HYBRID', True, 2.0, ''), ('original', 'HYBRID', False, 0.0, 'blur'),
                                  ('original', 'HYBRID', False, 0.0, 'blur+clipped'),
                                  ('original', 'HYBRID', False, 0.0, '')]).iloc[0]
        self.assertEqual((t.alteradas_pct, t.mudanca_media, t.bloqueadas_pct, t.motivos),
                         (25.0, 0.5, 50.0, 'blur:2;clipped:1'))


def preds_a(n=40, seeds=(42, 43, 44)):
    rows = []
    for arm in CFG['bracos']:
        for seed in seeds:
            rng = np.random.default_rng(seed)
            for split in ('validation', 'test'):
                y = np.arange(n) % 2
                rows.append(pd.DataFrame(dict(image_id=[f'{split}{i}' for i in range(n)], split=split, truth=y,
                                              score=rng.random(n) + y, seed=seed, base='ORIGA',
                                              tarefa='glaucoma', fold='ORIGA', braco=arm)))
    return pd.concat(rows, ignore_index=True)


class ThresholdTests(unittest.TestCase):
    def test_thresholds_come_only_from_original_validation(self):
        a = preds_a()
        b = a[a.split == 'test'].drop(columns='split').assign(condicao='dark')
        before = ef7.seeds_table(a, b, .95)
        changed = a.copy()
        changed.loc[changed.split == 'test', 'score'] = .5
        after = ef7.seeds_table(changed, b.assign(score=b.score * .1), .95)
        self.assertEqual(before[before.condicao == 'original'].limiar_f1.tolist(),
                         after[after.condicao == 'original'].limiar_f1.tolist())
        # nota pior na foto escura com o mesmo limiar: mais falsos negativos, mesma AUC
        dark = lambda t: t[t.condicao == 'dark']
        self.assertGreater(dark(after).fn.sum(), dark(before).fn.sum())
        np.testing.assert_allclose(dark(after).auc, dark(before).auc)


def rows_for(task, bases, arm, cond, good=0, bad=0, ic=(.01, .2)):
    """`good` primeiras bases com efeito a favor, `bad` seguintes com efeito contra, o resto empate."""
    out = []
    for k, base in enumerate(bases):
        verdict, diff = (('efeito', .1) if k < good else ('efeito', -.1) if k < good + bad else ('empate', .1))
        low, high = ic if diff > 0 else (-ic[1], -ic[0])
        out.append(dict(comparacao=ef7.comparison_name(arm, cond), condicao=cond, braco=arm, tarefa=task, base=base,
                        veredito=verdict, diferenca=diff, ic95_baixo=low, ic95_alto=high))
    return out


def all_rows(**special):
    rows = []
    for task, bases in CFG['doencas'].items():
        for arm in ('HYBRID', 'ALWAYS3'):
            for cond in ('original', 'ref1024', *CFG['degradacoes']):
                rows += rows_for(task, bases, arm, cond, **special.get(f'{task}_{arm}_{cond}', {}))
    return pd.DataFrame(rows)


class CriteriaTests(unittest.TestCase):
    def answer(self, comparisons):
        r = ef7.read_criteria(comparisons, CFG)
        return r, r.set_index(['leitura', 'tarefa', 'braco']).resposta

    def test_nothing_in_favor_proposes_geometry(self):
        reading, t = self.answer(all_rows())
        self.assertEqual(set(t), {'nao'})
        self.assertIn('propor a GEOMETRY', ef7.conclusion(reading))

    def test_f1_f2_and_against(self):
        reading, t = self.answer(all_rows(glaucoma_HYBRID_original=dict(good=2),
                                          rdr_HYBRID_original=dict(good=1),
                                          glaucoma_ALWAYS3_original=dict(bad=2),
                                          amd_ALWAYS3_original=dict(good=1)))
        self.assertEqual(t[('F1', 'glaucoma', 'HYBRID')], 'a favor')
        self.assertEqual(t[('F1', 'rdr', 'HYBRID')], 'nao')
        self.assertEqual(t[('F2', 'glaucoma', 'ALWAYS3')], 'contra')
        self.assertEqual(t[('F2', 'amd', 'ALWAYS3')], 'a favor')
        self.assertIn('manter a HYBRID', ef7.conclusion(reading))

    def test_amd_needs_interval_without_zero(self):
        _, t = self.answer(all_rows(amd_HYBRID_original=dict(good=1, ic=(-.01, .2))))
        self.assertEqual(t[('F1', 'amd', 'HYBRID')], 'nao')

    def test_f3_needs_two_degradations(self):
        _, t = self.answer(all_rows(rdr_ALWAYS3_dark=dict(good=2), glaucoma_HYBRID_dark=dict(good=2),
                                    glaucoma_HYBRID_shade=dict(good=3),
                                    glaucoma_HYBRID_ref1024=dict(bad=3)))
        self.assertEqual(t[('F3', 'rdr', 'ALWAYS3')], 'nao')
        self.assertEqual(t[('F3', 'glaucoma', 'HYBRID')], 'a favor')

    def test_missing_base_is_incomplete(self):
        reading, t = self.answer(all_rows().query('base != "ORIGA"'))
        self.assertEqual(t[('F1', 'glaucoma', 'HYBRID')], 'incompleto')
        self.assertIn('incompleta', ef7.conclusion(reading))


class StudyTests(unittest.TestCase):
    def test_full_study_with_tiny_model_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            frames = {}
            for task, bases in CFG['doencas'].items():
                rows = []
                for base in bases:
                    for i in range(10):
                        path = tmp / f'{base}_{i:02d}.png'
                        cv2.imwrite(str(path), cv2.cvtColor(fundus(60 + 15 * i, 96), cv2.COLOR_RGB2BGR))
                        rows.append(dict(image_id=path.stem, path=str(path), base=base, label=i % 2))
                frames[task] = pd.DataFrame(rows).assign(group=lambda f: f.image_id)
            data = dict(frames=frames, gemeas=set(), usadas=pd.DataFrame(dict(base=['X'], usadas=[1])),
                        descartadas=pd.DataFrame(dict(base=['X'], image_id=['x'], motivo='par_oposto', tarefa='amd')))
            cfg = dict(CFG, epochs=1, bootstrap_repeats=10, pretrained='none', cache_dir=str(tmp / 'cache'),
                       tamanho=32, lado_degradacao=80, custo=dict(CFG['custo'], fotos=2, repeticoes=1))
            out = tmp / 'saida'
            with patch.object(ef, 'prepare', return_value=data), patch.object(ef, 'create_model', tiny):
                ef7.run_study(ROOT, tmp, cfg, out=out)
                self.assertEqual(len(list(out.glob('teste_*/seed_*/*/predictions.csv'))), 54)
                with patch.object(ef, 'train_model', side_effect=AssertionError('repetiu treino')), \
                        patch.object(ef7, 'evaluate_degraded', side_effect=AssertionError('repetiu a Parte B')):
                    ef7.run_study(ROOT, tmp, cfg, out=out)
                with self.assertRaises(RuntimeError):
                    ef7.run_study(ROOT, tmp, dict(cfg, batch_size=8), out=out)
            for name in ('resultado', 'comparacoes', 'degradadas', 'ativacao', 'custo', 'pesos', 'leitura',
                         'por_semente', 'epocas', 'contagens'):
                self.assertTrue((out / f'{name}.csv').is_file(), name)
            comparisons = pd.read_csv(out / 'comparacoes.csv')
            self.assertEqual(set(comparisons.comparacao), {'F1', 'F2', 'F3', 'ref'})
            self.assertEqual(len(comparisons), 6 * 2 * 6)        # bases x bracos x (original + ref + 4 pioras)
            weights = pd.read_csv(out / 'pesos.csv')
            self.assertEqual(len(weights), 54)
            activation = pd.read_csv(out / 'ativacao.csv')
            self.assertEqual(float(activation[activation.braco == 'GEOMETRY'].alteradas_pct.sum()), 0.0)
            text = (out / 'RELATORIO.md').read_text(encoding='utf8')
            self.assertIn('## Leitura', text)
            self.assertNotIn(str(tmp), text)


class ReferenceTests(unittest.TestCase):
    def test_tolerance_against_p04(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'r.csv'
            pd.DataFrame(dict(braco=['B0_224'] * 2, base=['ORIGA', 'ADAM'], auc=[.75, .97])).to_csv(f, index=False)
            results = pd.DataFrame(dict(braco=['HYBRID'] * 2, base=['ORIGA', 'ADAM'], auc=[.77, .90]))
            t = ef7.check_reference(results, f, CFG).set_index('base')
        self.assertEqual(t.ok.to_dict(), dict(ORIGA=True, ADAM=False))


class CliTests(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/efeito_filtros.py'), '--help'], capture_output=True,
                           text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('--retomar', r.stdout)


if __name__ == '__main__':
    unittest.main()
