"""Estudo P04: dados, divisao, rede com fotos das outras doencas, tabelas e estudo (imagens artificiais)."""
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

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/efficientnet.json').read_text(encoding='utf8'))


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
    return {i: np.full((8, 8, 3), 60 + int(y) * 100 + k % 40, np.uint8)
            for k, (i, y) in enumerate(zip(frame.image_id, frame.label))}


def artificial_frames():
    out = {}
    for task, bases in CFG['doencas'].items():
        rows = [dict(image_id=f'{b}_{i:02d}', path='', mask_path='', base=b, camera='', label=int(i % 3 == 0))
                for b in bases for i in range(20)]
        out[task] = pd.DataFrame(rows).assign(group=lambda f: f.image_id)
    return out


class ConfigTest(unittest.TestCase):
    def test_arms_seeds_and_bases(self):
        self.assertEqual([b['nome'] for b in CFG['bracos']],
                         ['MNV3_224', 'B0_224', 'B0_224_DISCO25', 'B0_384', 'B0_384_OUTRAS'])
        self.assertEqual(CFG['seeds'], [42, 43, 44])
        self.assertNotIn('G1020', CFG['doencas']['glaucoma'])
        self.assertEqual(len(CFG['pares_opostos']), 4)

    def test_arm_filter_by_disease(self):
        names = [b['nome'] for b in CFG['bracos']]
        self.assertEqual(len(ef.arms_for(CFG, 'glaucoma', names)), 5)
        self.assertEqual(len(ef.arms_for(CFG, 'rdr', names)), 4)
        with self.assertRaises(ValueError):
            ef.arms_for(CFG, 'rdr', ['X'])

    def test_no_view_function_receives_label(self):
        self.assertNotIn('label', inspect.signature(ef.load_views).parameters)


class SplitTests(unittest.TestCase):
    def test_external_has_no_internal_test_and_no_group_crosses(self):
        f = artificial_frames()['glaucoma']
        f['group'] = f.base + (f.image_id.str[-2:].astype(int) // 2).astype(str)   # pares
        s = ef.split_fold(f, 'ORIGA', CFG)
        self.assertEqual(set(s[s.base == 'ORIGA'].split), {'test'})
        self.assertEqual(set(s[s.base != 'ORIGA'].split), {'train', 'validation'})
        self.assertEqual(s.groupby('group').split.nunique().max(), 1)

    def test_single_base_is_internal(self):
        s = ef.split_fold(artificial_frames()['amd'], 'ADAM', CFG)
        self.assertEqual(set(s.split), {'train', 'validation', 'test'})

    def test_aux_pool_never_has_target_base_and_drops_twins(self):
        frames = artificial_frames()
        twins = {'ADAM_00', 'REFUGE_00'}
        pool = ef.aux_pool(frames, 'glaucoma', 'REFUGE', twins)
        self.assertNotIn('REFUGE', set(pool.base))
        self.assertNotIn('glaucoma', set(pool.tarefa))
        self.assertNotIn('ADAM_00', set(pool.image_id))
        self.assertNotIn('REFUGE_00', set(ef.aux_pool(frames, 'amd', 'ADAM', twins).image_id))
        self.assertIn('ADAM_00', set(ef.aux_pool(frames, 'glaucoma', 'ORIGA', twins).image_id))


class PrepareTests(unittest.TestCase):
    def test_discards_opposite_pairs_and_dark_and_links_exact_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for base, column in (('ORIGA', 'glaucoma'), ('ADAM', 'amd')):
                (d / base / 'images').mkdir(parents=True)
                ids = [f'{base}_{i}' for i in range(6)]
                for i in ids:
                    (d / base / 'images' / f'{i}.png').write_bytes(b'x')
                pd.DataFrame({'image_id': ids, 'file': [f'{i}.png' for i in ids], column: [0, 1] * 3}).to_csv(
                    d / base / 'labels.csv', index=False)
            pd.DataFrame(dict(base=['ORIGA'] * 2, image_id=['ORIGA_0', 'ORIGA_1'], p50=[5, 90])).to_csv(
                d / 'i.csv', index=False)
            pd.DataFrame(columns=['base', 'image_id', 'motivo', 'veredito']).to_csv(d / 'r.csv', index=False)
            pd.DataFrame(columns=['image_id_a', 'image_id_b']).to_csv(d / 'p.csv', index=False)
            pd.DataFrame([('ADAM', 'ADAM_2', 'ADAM', 'ADAM_3', True), ('ADAM', 'ADAM_4', 'REFUGE', 'R_1', False)],
                         columns=['base_a', 'image_id_a', 'base_b', 'image_id_b', 'exata']).to_csv(
                d / 'd.csv', index=False)
            cfg = dict(doencas=dict(glaucoma=['ORIGA'], amd=['ADAM']), pares_opostos=[['ADAM_0', 'ADAM_1']],
                       pares=str(d / 'p.csv'), duplicatas=str(d / 'd.csv'),
                       descarte=dict(imagens=str(d / 'i.csv'), revisao=str(d / 'r.csv'), limite_p50=30))
            data = ef.prepare(ROOT, d, cfg)
        amd = data['frames']['amd'].set_index('image_id')
        self.assertEqual(sorted(amd.index), ['ADAM_2', 'ADAM_3', 'ADAM_4', 'ADAM_5'])
        self.assertEqual(amd.group['ADAM_2'], amd.group['ADAM_3'])
        self.assertNotIn('ORIGA_0', set(data['frames']['glaucoma'].image_id))
        self.assertEqual(data['gemeas'], {'ADAM_4', 'R_1'})


class ModelTests(unittest.TestCase):
    def test_networks_and_outputs(self):
        for name in ('mobilenet_v3_small', 'efficientnet_b0'):
            net = ef.create_model(name, 0, 'none', 3).eval()
            with torch.no_grad():
                self.assertEqual(tuple(net(torch.zeros(1, 3, 64, 64)).shape), (1, 3))
        with self.assertRaises(ValueError):
            ef.create_model('resnet', 0, 'none')

    def test_loss_uses_only_the_head_of_the_disease(self):
        logits = torch.zeros(2, 3, requires_grad=True)
        head, y, w = torch.tensor([0, 2]), torch.tensor([1., 0.]), torch.tensor([2., 1., 1.])
        loss = ef.task_loss(logits, y, head, w)
        loss.backward()
        self.assertEqual(float(logits.grad[0, 1:].abs().sum()), 0.0)
        self.assertEqual(float(logits.grad[1, :2].abs().sum()), 0.0)
        other = logits.detach().clone()
        other[0, 1] = other[1, 0] = 9.0
        self.assertAlmostEqual(float(ef.task_loss(other, y, head, w)), float(loss), places=6)
        ref = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([2.]))(torch.zeros(2), torch.tensor([1., 0.]))
        self.assertAlmostEqual(float(ef.task_loss(torch.zeros(2, 1), y, torch.tensor([0, 0]), w[:1])), float(ref),
                               places=6)


class SaveWeightsTests(unittest.TestCase):
    def test_reloaded_weights_give_the_same_scores_and_nothing_is_saved_without_path(self):
        frame = artificial_frames()['amd']
        split = ef.split_fold(frame, 'ADAM', CFG)
        views = fake_views(None, frame, 'HYBRID', 8, 'amd', CFG)
        cfg = dict(CFG, epochs=2, pretrained='none')
        with tempfile.TemporaryDirectory() as tmp, patch.object(ef, 'create_model', tiny):
            ef.train_model(cfg, dict(rede='x'), views, split, 42, 'amd')
            self.assertEqual(list(Path(tmp).iterdir()), [])
            path = Path(tmp) / 'sub' / 'pesos.pt'
            preds, _ = ef.train_model(cfg, dict(rede='x'), views, split, 42, 'amd', salvar=path)
            net = tiny('x', 0, 'none').eval()
            net.load_state_dict(torch.load(path, weights_only=True))
        test = preds[preds.split == 'test']
        x = ef._stack(views, test.image_id).float() / 255
        x = (x - torch.tensor(ef.MEAN).view(1, 3, 1, 1)) / torch.tensor(ef.STD).view(1, 3, 1, 1)
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')   # mesma precisao mista do treino
        with torch.no_grad(), torch.autocast(device.type, enabled=device.type == 'cuda'):
            scores = torch.sigmoid(net.to(device)(x.to(device))[:, 0].float()).cpu().numpy()
        np.testing.assert_allclose(scores, test.score.to_numpy(), atol=1e-5)


def preds_for(scores_by_arm, task='rdr', fold='IDRiD', n=40, seeds=(42, 43, 44), noise=.02):
    """Notas artificiais: `forca` = quanto a nota dos doentes sobe."""
    rows = []
    for arm, forca in scores_by_arm.items():
        for seed in seeds:
            rng = np.random.default_rng(seed)
            for split in ('validation', 'test'):
                y = np.arange(n) % 2
                s = rng.random(n) + forca * y + noise * rng.random(n)
                rows.append(pd.DataFrame(dict(image_id=[f'{split}{i}' for i in range(n)], split=split, truth=y,
                                              score=s, seed=seed, base=fold, tarefa=task, fold=fold, braco=arm)))
    return pd.concat(rows, ignore_index=True)


class TableTests(unittest.TestCase):
    def test_f1_threshold_comes_from_validation_only(self):
        self.assertEqual(ef.f1_threshold([0, 0, 1, 1], [.1, .4, .6, .9]), .6)
        p = preds_for(dict(MNV3_224=1.0))
        before = ef.per_seed(p, .95).limiar_f1.tolist()
        p.loc[p.split == 'test', 'score'] = 0.5
        self.assertEqual(ef.per_seed(p, .95).limiar_f1.tolist(), before)

    def test_candidate_ignores_test_and_prefers_cheaper_on_tie(self):
        order = [b['nome'] for b in CFG['bracos']]
        p = preds_for(dict(MNV3_224=.1, B0_224=2.0, B0_384=2.0), noise=0)
        chosen = ef.candidates(p, order)
        self.assertEqual(chosen[chosen.candidato == 'sim'].braco.tolist(), ['B0_224'])
        p.loc[p.split == 'test', 'score'] = p.loc[p.split == 'test', 'score'].iloc[::-1].to_numpy()
        pd.testing.assert_frame_equal(ef.candidates(p, order), chosen)

    def test_criteria_for_each_line(self):
        cfg = dict(CFG, doencas=dict(glaucoma=['A', 'B', 'C'], rdr=['D', 'E'], amd=['F']))
        chosen = pd.DataFrame([dict(tarefa=t, braco='B0_384', candidato='sim') for t in cfg['doencas']])
        rows = []
        for task, bases in cfg['doencas'].items():
            for name, a, b in ef.COMPARACOES + [('E5', 'B0_384', 'MNV3_224')]:
                for k, base in enumerate(bases):
                    good = name in ('E1', 'E5') or (name == 'E2' and k == 0)
                    rows.append(dict(comparacao=name, metrica='auc', tarefa=task, base=base, braco_a=a, braco_b=b,
                                     veredito='efeito' if good else 'empate', diferenca=.1))
        t = ef.read_criteria(pd.DataFrame(rows), chosen, cfg).set_index(['tarefa', 'comparacao']).resposta
        for task in cfg['doencas']:
            self.assertEqual(t[(task, 'E1')], 'a favor')
            self.assertEqual(t[(task, 'E5')], 'a favor')
            self.assertEqual(t[(task, 'E3')], 'nao')
        self.assertEqual(t[('amd', 'E2')], 'a favor')
        self.assertEqual(t[('rdr', 'E2')], 'nao')
        self.assertEqual(t[('glaucoma', 'E4')], 'nao')
        self.assertNotIn(('rdr', 'E4'), t.index)
        half = pd.DataFrame(rows).query('base != "B"')
        t = ef.read_criteria(half, chosen, cfg).set_index(['tarefa', 'comparacao']).resposta
        self.assertEqual(t[('glaucoma', 'E1')], 'incompleto')


class StudyTests(unittest.TestCase):
    def test_full_study_with_tiny_model_and_resume(self):
        frames = artificial_frames()
        data = dict(frames=frames, gemeas={'ADAM_00'},
                    usadas=pd.DataFrame(dict(base=['X'], usadas=[1])),
                    descartadas=pd.DataFrame(dict(base=['X'], image_id=['x'], motivo='par_oposto', tarefa='amd')))
        cfg = dict(CFG, epochs=1, seeds=[42, 43, 44], bootstrap_repeats=20, pretrained='none')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'saida'
            pd.DataFrame(dict(image_id=['ADAM_00'], largura=[2124], altura=[2056])).to_csv(
                Path(tmp) / 'i.csv', index=False)
            cfg['descarte'] = dict(CFG['descarte'], imagens=str(Path(tmp) / 'i.csv'))
            with patch.object(ef, 'prepare', return_value=data), patch.object(ef, 'load_views', fake_views), \
                    patch.object(ef, 'create_model', tiny):
                ef.run_study(ROOT, tmp, cfg, out=out)
                n = len(list(out.glob('teste_*/seed_*/*/predictions.csv')))
                ef.run_study(ROOT, tmp, cfg, out=out)                    # retoma sem repetir
                with self.assertRaises(RuntimeError):
                    ef.run_study(ROOT, tmp, dict(cfg, batch_size=8), out=out)
            self.assertEqual(n, 81)
            for name in ('resultado', 'comparacoes', 'candidato', 'leitura', 'adam_por_resolucao', 'epocas',
                         'contagens', 'divisao_ADAM'):
                self.assertTrue((out / f'{name}.csv').is_file(), name)
            self.assertIn('Leitura por doenca', (out / 'RELATORIO.md').read_text(encoding='utf8'))
            comparisons = pd.read_csv(out / 'comparacoes.csv')
            self.assertTrue({'E1', 'E2', 'E3', 'E4'} <= set(comparisons.comparacao))
            self.assertEqual(set(comparisons.metrica), {'auc', 'f1'})


class CliTests(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/efficientnet.py'), '--help'], capture_output=True,
                           text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('--retomar', r.stdout)


if __name__ == '__main__':
    unittest.main()
