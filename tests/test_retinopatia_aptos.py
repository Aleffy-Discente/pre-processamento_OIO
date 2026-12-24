"""Estudo P06: copias, divisao sem vazamento, treino com graus, leitura R1 a R4 e estudo (imagens artificiais)."""
import inspect
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import torch

from src import efficientnet as ef
from src import retinopatia_aptos as ra

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/retinopatia_aptos.json').read_text(encoding='utf8'))
P04 = json.loads((ROOT / 'config/efficientnet.json').read_text(encoding='utf8'))
SIZES = [(2416, 1736), (2588, 1958), (1050, 1050)]


class Tiny(torch.nn.Module):
    def __init__(self, outputs=1):
        super().__init__()
        torch.manual_seed(0)
        self.f = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, outputs))

    def forward(self, x):
        return self.f(x)


def tiny(name, seed, pretrained, outputs=1):
    return Tiny(outputs)


def fake_views(root, frame, vista, size, profile, cfg):
    return {i: np.full((8, 8, 3), 60 + 30 * (sum(map(ord, i)) % 5), np.uint8) for i in frame.image_id}


def artificial(n=30):
    rows = [dict(image_id=f'{b}_{i:02d}', path='', mask_path='', base=b, camera='', grau=float(i % 5),
                 label=int(i % 5 >= 2), largura=SIZES[i % 3][0], altura=SIZES[i % 3][1], grau_valido=True)
            for b in ('IDRiD', 'Messidor2', 'APTOS') for i in range(n)]
    frame = pd.DataFrame(rows).assign(group=lambda f: f.image_id)
    cross = pd.DataFrame(columns=['base_a', 'image_id_a', 'base_b', 'image_id_b'])
    return dict(frame=frame, cruzadas=cross, usadas=pd.DataFrame(dict(base=['X'], usadas=[1])),
                descartadas=pd.DataFrame(dict(base=['X'], image_id=['x'], motivo='copia_oposta', tarefa='rdr')))


class ConfigTests(unittest.TestCase):
    def test_jobs_are_the_42_of_the_plan(self):
        jobs = [(a['nome'], fold) for a, fold in ra.jobs_for(CFG)]
        self.assertEqual(len(jobs) * len(CFG['seeds']), 42)
        self.assertNotIn(('B0_384_SEM_APTOS', 'APTOS'), jobs)
        with self.assertRaises(ValueError):
            ra.jobs_for(CFG, ['X'])
        with self.assertRaises(ValueError):
            ra.jobs_for(CFG, None, ['X'])

    def test_training_parameters_are_those_of_p04(self):
        for key in ('seeds', 'split_seed', 'fracoes', 'batch_size', 'epochs', 'patience', 'learning_rate',
                    'weight_decay', 'pretrained', 'primary_target', 'aumento', 'pares', 'duplicatas', 'cache_dir'):
            self.assertEqual(CFG[key], P04[key], key)

    def test_no_view_function_receives_label_or_grade(self):
        for f in (ra.open_views, ef.load_views):
            self.assertFalse({'label', 'rotulo', 'grau', 'grades'} & set(inspect.signature(f).parameters))


class AuditTests(unittest.TestCase):
    def test_copy_groups(self):
        f = pd.DataFrame(dict(image_id=list('abcdefgh'), sha256=['1', '1', '2', '2', '3', '3', '4', None],
                              grau=[0, 2, 2, 3, 1, 1, 0, 0], rotulo=[0, 1, 1, 1, 0, 0, 0, 0]))
        t = ra.copy_groups(f).set_index('image_id').tipo.to_dict()
        self.assertEqual(t, dict(a='oposta', b='oposta', c='grau_diverge', d='grau_diverge', e='igual', f='igual'))

    def test_by_size(self):
        t = ra.by_size(pd.DataFrame(dict(largura=[10, 10, 20], altura=[5, 5, 5], rotulo=[1, 0, 1])))
        self.assertEqual(t.fotos.tolist(), [2, 1])
        self.assertEqual(t.fracao_doentes.tolist(), [.5, 1.0])


class PrepareTests(unittest.TestCase):
    def write(self, d):
        """APTOS com copias: 0 e 2 opostas; 3 e 4 so com o grau diferente; 6 e 7 iguais."""
        grades = {'IDRiD': [0, 1, 2, 3], 'Messidor2': [0, 1, 2, 4], 'APTOS': [0, 0, 2, 3, 4, 1, 2, 2]}
        for base, g in grades.items():
            folder = d / ('APTOS/APTOS' if base == 'APTOS' else base)
            (folder / 'images').mkdir(parents=True)
            ids = [f'{base}_{i}' for i in range(len(g))]
            for i in ids:
                (folder / 'images' / f'{i}.png').write_bytes(b'x')
            pd.DataFrame(dict(image_id=ids, file=[f'images/{i}.png' for i in ids], dr_grade=g,
                              rdr=[int(v >= 2) for v in g])).to_csv(folder / 'labels.csv', index=False)
        audit = d / 'auditoria'
        audit.mkdir()
        (audit / 'RELATORIO.md').write_text('x')
        images = pd.DataFrame(dict(image_id=[f'APTOS_{i}' for i in range(8)], sha256=list('ABACCDEE'),
                                   grau=grades['APTOS'], rotulo=[int(v >= 2) for v in grades['APTOS']],
                                   largura=2416, altura=1736))
        images.to_csv(audit / 'imagens.csv', index=False)
        ra.copy_groups(images).to_csv(audit / 'copias_exatas.csv', index=False)
        pd.DataFrame([('APTOS_1', 'APTOS_5')], columns=['image_id_a', 'image_id_b']).to_csv(
            audit / 'pares_mesmo_olho.csv', index=False)
        columns = ['base_a', 'image_id_a', 'base_b', 'image_id_b', 'exata']
        pd.DataFrame([('APTOS', 'APTOS_7', 'IDRiD', 'IDRiD_2', False)], columns=columns).to_csv(
            audit / 'duplicatas.csv', index=False)
        pd.DataFrame(columns=['image_id_a', 'image_id_b']).to_csv(d / 'p.csv', index=False)
        pd.DataFrame(columns=columns).to_csv(d / 'd.csv', index=False)
        return dict(CFG, auditoria_root=str(audit), pares=str(d / 'p.csv'), duplicatas=str(d / 'd.csv'),
                    pares_opostos=[])

    def test_copies_groups_and_grades(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = ra.prepare(ROOT, tmp, self.write(Path(tmp)))
        f = data['frame'].set_index('image_id')
        self.assertNotIn('APTOS_0', f.index)
        self.assertNotIn('APTOS_2', f.index)
        self.assertEqual(set(data['descartadas'].motivo), {'copia_oposta'})
        self.assertEqual(sorted(f.index[~f.grau_valido]), ['APTOS_3', 'APTOS_4'])
        for a, b in (('APTOS_3', 'APTOS_4'), ('APTOS_6', 'APTOS_7'), ('APTOS_1', 'APTOS_5')):
            self.assertEqual(f.group[a], f.group[b])
        self.assertEqual(f.base.value_counts().to_dict(), dict(APTOS=6, IDRiD=4, Messidor2=4))
        self.assertEqual(data['cruzadas'].image_id_b.tolist(), ['IDRiD_2'])

    def test_needs_the_audit(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            ra.prepare(ROOT, tmp, dict(CFG, auditoria_root=str(Path(tmp) / 'nada')))


class SplitTests(unittest.TestCase):
    def test_no_group_or_copy_crosses(self):
        data = artificial()
        data['frame']['group'] = data['frame'].base + (data['frame'].image_id.str[-2:].astype(int) // 2).astype(str)
        pairs = [('APTOS', f'APTOS_{i:02d}', 'IDRiD', f'IDRiD_{i:02d}') for i in range(30)]
        data['cruzadas'] = pd.DataFrame(pairs, columns=data['cruzadas'].columns)
        for fold in ('APTOS', 'IDRiD', 'Messidor2'):
            s = ra.split_for(data, fold, CFG)
            self.assertEqual(set(s[s.base == fold].split), {'test'})
            self.assertEqual((s.base == fold).sum(), 30)
            self.assertNotIn('test', set(s[s.base != fold].split))
            self.assertEqual(s.groupby('group').split.nunique().max(), 1)
            part = s.set_index('image_id').split
            for _, a, _, b in pairs:
                if a in part and b in part:
                    self.assertEqual(part[a], part[b])

    def test_without_aptos_is_the_split_of_p04(self):
        data = artificial()
        data['cruzadas'] = pd.DataFrame([('APTOS', 'APTOS_01', 'IDRiD', 'IDRiD_01')],
                                        columns=data['cruzadas'].columns)
        s = ra.split_for(data, 'IDRiD', CFG, with_aptos=False)
        old = data['frame'][data['frame'].base != 'APTOS'].reset_index(drop=True)
        pd.testing.assert_frame_equal(s, ef.split_fold(old, 'IDRiD', P04))


class ViewTests(unittest.TestCase):
    def test_file_is_reused_and_rebuilt_when_photos_change(self):
        frame = artificial()['frame']
        with tempfile.TemporaryDirectory() as tmp, patch.object(ef, 'load_views', side_effect=fake_views) as load:
            cfg = dict(CFG, cache_novas=tmp)
            v = ra.open_views(ROOT, frame, 'HYBRID', 8, cfg, chunk=7)
            expected = fake_views(None, frame, '', 0, '', None)
            for i in frame.image_id:
                np.testing.assert_array_equal(v[i], expected[i])
            calls = load.call_count
            del v
            v = ra.open_views(ROOT, frame, 'HYBRID', 8, cfg)
            self.assertEqual(load.call_count, calls)
            del v
            v = ra.open_views(ROOT, frame.iloc[::-1], 'HYBRID', 8, cfg)
            self.assertGreater(load.call_count, calls)
            np.testing.assert_array_equal(v['APTOS_03'], expected['APTOS_03'])
            del v


class GradeTests(unittest.TestCase):
    def test_targets(self):
        self.assertEqual(ra.grade_targets([2]).tolist(), [[1, 1, 0, 0]])
        self.assertEqual(ra.grade_targets([0, 4]).tolist(), [[0, 0, 0, 0], [1, 1, 1, 1]])
        self.assertEqual(ra.SAIDAS_GRAU[ra.SAIDA_DOENTE], 2)

    def test_diverging_grade_does_not_change_loss(self):
        y, w = torch.tensor(ra.grade_targets([2, 3])), torch.tensor([1., 2., 3., 4.])
        logits, valid = torch.tensor([[.5, -1., 2., 0.], [1., 1., 1., 1.]]), torch.tensor([1., 0.])
        base = float(ra.grade_loss(logits, y, valid, w))
        other = logits.clone()
        other[1] = -7.0
        self.assertEqual(float(ra.grade_loss(other, y, valid, w)), base)
        self.assertAlmostEqual(float(ra.grade_loss(logits[:1], y[:1], valid[:1], w)), base, places=6)
        ref = torch.nn.BCEWithLogitsLoss(pos_weight=w)(logits[:1], y[:1])
        self.assertAlmostEqual(base, float(ref), places=6)
        self.assertEqual(float(ra.grade_loss(logits, y, torch.zeros(2), w)), 0.0)

    def test_score_is_the_output_for_grade_2_or_more(self):
        class Fixed(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.b = torch.nn.Parameter(torch.tensor([3., 1., -1., -3.]))

            def forward(self, x):
                return self.b.expand(len(x), 4)
        frame = artificial()['frame']
        split = ef.split_fold(frame, 'IDRiD', CFG)
        cfg = dict(CFG, epochs=1, learning_rate=0.0, weight_decay=0.0)
        with patch.object(ef, 'create_model', lambda *a: Fixed()):
            p, _ = ra.train_grades(cfg, CFG['bracos'][3], fake_views(None, frame, '', 0, '', None), split, 42)
        np.testing.assert_allclose(p.score, 1 / (1 + np.exp(-1)), atol=1e-3)
        self.assertEqual(set(p.split), {'validation', 'test'})


def comparisons(values):
    """{(leitura, base): (veredito, diferenca, ic_baixo)}"""
    arms = {k: (a, b) for k, a, b in ra.LEITURAS}
    return pd.DataFrame([dict(leitura=k, metrica='auc', base=base, braco_a=arms[k][0], braco_b=arms[k][1],
                              veredito=v, diferenca=d, ic95_baixo=low)
                         for (k, base), (v, d, low) in values.items()])


class ReadingTests(unittest.TestCase):
    def answers(self, **changes):
        good = ('efeito', .1, .05)
        values = {(k, b): good for k, _, _ in ra.LEITURAS for b in ('APTOS', 'IDRiD', 'Messidor2')
                  if (k, b) != ('R1', 'APTOS')}
        for key, v in changes.items():
            k, b = key.split('_')
            if v is None:
                values.pop((k, b))
            else:
                values[(k, b)] = v
        t = ra.read_criteria(comparisons(values), CFG).set_index('leitura')
        return t.resposta.to_dict(), t.acao

    def test_all_in_favor(self):
        r, action = self.answers()
        self.assertEqual(set(r.values()), {'a favor'})
        self.assertEqual(action['R2'], 'treinar com graus')

    def test_r1_needs_messidor_and_nothing_against_in_idrid(self):
        tie, against = ('empate', .1, .05), ('efeito', -.1, -.2)
        self.assertEqual(self.answers(R1_IDRiD=tie)[0]['R1'], 'a favor')
        self.assertEqual(self.answers(R1_IDRiD=against)[0]['R1'], 'nao')
        self.assertEqual(self.answers(R1_Messidor2=tie)[0]['R1'], 'nao')

    def test_r2_and_r3_need_two_bases(self):
        tie = ('empate', .1, .05)
        for k in ('R2', 'R3'):
            self.assertEqual(self.answers(**{f'{k}_IDRiD': tie})[0][k], 'a favor')
            self.assertEqual(self.answers(**{f'{k}_IDRiD': tie, f'{k}_APTOS': tie})[0][k], 'nao')
            self.assertEqual(self.answers(**{f'{k}_IDRiD': None})[0][k], 'incompleto')

    def test_r4_reads_only_aptos_and_needs_the_interval(self):
        self.assertEqual(self.answers(R4_IDRiD=('efeito', -.1, -.2))[0]['R4'], 'a favor')
        self.assertEqual(self.answers(R4_APTOS=('efeito', .1, -.01))[0]['R4'], 'nao')
        self.assertEqual(self.answers(R4_APTOS=('empate', .1, .05))[0]['R4'], 'nao')
        self.assertEqual(self.answers(R4_APTOS=('sementes insuficientes', .1, .05))[0]['R4'], 'incompleto')


class TableTests(unittest.TestCase):
    def setUp(self):
        self.info = artificial()['frame'].set_index('image_id')
        rows = []
        for split, base in (('validation', 'IDRiD'), ('test', 'APTOS')):
            f = self.info[self.info.base == base]
            rows.append(pd.DataFrame(dict(image_id=f.index, split=split, truth=f.label, score=f.grau / 4 + .1,
                                          seed=42, base=base, tarefa='rdr', fold='APTOS', braco='B0_384')))
        self.preds = pd.concat(rows, ignore_index=True)

    def test_main_test_keeps_only_the_two_sizes_in_aptos(self):
        kept = ra.main_test(self.preds, self.info, CFG)
        ids = kept[kept.split == 'test'].image_id
        self.assertEqual(set(zip(self.info.largura[ids], self.info.altura[ids])), set(SIZES[:2]))
        self.assertEqual((kept.split == 'validation').sum(), 30)
        t = ra.aptos_by_size(self.preds, self.info, CFG).set_index('tamanho').fotos
        self.assertEqual((t['todas'], t['principais'], t['1050x1050']), (30, 20, 10))

    def test_thresholds_come_from_validation_only(self):
        columns = ['limiar_f1', 'limiar_sens']
        before = ra.per_seed(self.preds, self.info.grau, .95)[columns]
        self.preds.loc[self.preds.split == 'test', 'score'] = .5
        pd.testing.assert_frame_equal(ra.per_seed(self.preds, self.info.grau, .95)[columns], before)

    def test_by_grade_counts_missed_patients(self):
        lost = (self.preds.split == 'test') & (self.preds.image_id.map(self.info.grau) == 2)
        self.preds.loc[lost, 'score'] = 0.0
        t = ra.by_grade(self.preds, self.info.grau, .95).set_index('grau')
        self.assertEqual((t.fn[2], t.fn[3], t.fotos[2]), (6, 0, 6))
        self.assertTrue(np.isnan(t.fn[0]))
        self.assertEqual((t.auc_vs_g0[2], t.auc_vs_g0[4]), (0.0, 1.0))

    def test_check_p04(self):
        ref = pd.DataFrame(dict(tarefa='rdr', base=['IDRiD', 'Messidor2'], braco='B0_384', auc=[.88, .83]))
        new = pd.DataFrame(dict(base=['IDRiD', 'Messidor2'], braco='B0_384_SEM_APTOS', auc=[.86, .70]))
        self.assertEqual(ra.check_p04(new, ref, CFG).confere.tolist(), ['sim', 'nao'])


class StudyTests(unittest.TestCase):
    def test_full_study_with_tiny_model_and_resume(self):
        data = artificial()
        data['frame'].loc[data['frame'].image_id == 'APTOS_03', 'grau_valido'] = False
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'saida'
            cfg = dict(CFG, epochs=1, bootstrap_repeats=10, pretrained='none', cache_novas=tmp)
            with patch.object(ra, 'prepare', return_value=data), patch.object(ef, 'load_views', fake_views), \
                    patch.object(ef, 'create_model', tiny):
                ra.run_study(ROOT, tmp, cfg, out=out)
                stamps = {f: f.stat().st_mtime_ns for f in out.glob('teste_*/seed_*/*/predictions.csv')}
                ra.run_study(ROOT, tmp, cfg, out=out)                    # retoma sem repetir
                self.assertEqual(stamps, {f: f.stat().st_mtime_ns for f in stamps})
                with self.assertRaises(RuntimeError):
                    ra.run_study(ROOT, tmp, dict(cfg, batch_size=8), out=out)
                pilot = ra.run_study(ROOT, tmp, cfg, None, [42], ['IDRiD'], Path(tmp) / 'piloto')
            self.assertEqual(len(stamps), 42)
            for name in ('resultado', 'comparacoes', 'leitura', 'por_grau', 'aptos_por_tamanho', 'epocas',
                         'contagens', 'divisao_APTOS', 'divisao_IDRiD', 'divisao_IDRiD_SEM_APTOS'):
                self.assertTrue((out / f'{name}.csv').is_file(), name)
            c = pd.read_csv(out / 'comparacoes.csv')
            self.assertEqual(len(c), (2 + 3 * 3) * len(ra.METRICAS))
            self.assertEqual(set(pd.read_csv(pilot / 'leitura.csv').resposta), {'incompleto'})
            self.assertFalse((pilot / 'teste_APTOS').exists())


class CliTests(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/retinopatia_aptos.py'), '--help'],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('--conferir-p04', r.stdout)


if __name__ == '__main__':
    unittest.main()
