"""Testes das solucoes do plano de melhoria: sementes, isolamento de filtros, benchmark e ambiente."""
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from src.architecture_compare import load_arch_config, evaluate_policy
from src.filter_isolation import ISOLATION_POLICIES, evaluate_isolation, activation_table, summarize_activation
from src.gondar_seeds import discover_predictions, checkpoint_criteria, seed_stability, paired_consistency, consolidate
from src.gondar_multiclass import compare_predictions

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ['normal', 'dr', 'glaucoma', 'amd']


def _fake_predictions(seed, policy, n=24, wrong_every=0):
    rows = []
    for split in ('validation', 'test'):
        for i in range(n):
            truth = i % 4
            score = np.full(4, .02)
            pred = (truth + 1) % 4 if wrong_every and i % wrong_every == 0 else truth
            score[pred] = .94
            rows.append(dict(image_id=f'{split}{i:03d}', group_id=f'g{split}{i:03d}', truth=truth, split=split,
                             seed=seed, policy=policy, **{'score_' + c: score[k] for k, c in enumerate(CLASSES)}))
    return pd.DataFrame(rows)


class SeedConsolidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / 'results'
        self.settings = dict(class_names=CLASSES, policies=['COMMON', 'ALWAYS3'], bootstrap_repeats=20,
                             bootstrap_seed=1, output_root='results')
        for seed in (42, 43, 44):
            for policy, wrong in (('COMMON', 6), ('ALWAYS3', 12)):
                folder = self.out / f'seed_{seed}' / policy
                folder.mkdir(parents=True)
                _fake_predictions(seed, policy, wrong_every=wrong).to_csv(folder / 'predictions.csv', index=False)
                pd.DataFrame(dict(epoch=[1, 2, 3], train_loss=[1, .8, .7], validation_loss=[.5, .3, .35],
                                  validation_macro_f1=[.8, .85, .9], elapsed_s=[10, 10, 10])
                             ).to_csv(folder / 'training_history.csv', index=False)
                (folder / 'model_metadata.json').write_text(json.dumps(
                    dict(training_device='cpu', training_epochs=3, preprocess_fingerprint='x', split_sha256='y')))
        # Semente incompleta: so uma politica.
        folder = self.out / 'seed_45' / 'COMMON'
        folder.mkdir(parents=True)
        _fake_predictions(45, 'COMMON').to_csv(folder / 'predictions.csv', index=False)
        (self.out / 'pilot' / 'seed_42' / 'COMMON').mkdir(parents=True)

    def test_discovers_all_seeds_not_only_config(self):
        preds, inventory = discover_predictions(self.out, ['COMMON', 'ALWAYS3'])
        self.assertEqual(sorted(preds.seed.unique()), [42, 43, 44, 45])
        self.assertNotIn('pilot', set(inventory.policy))

    def test_checkpoint_criteria_reports_both_epochs(self):
        table = checkpoint_criteria(self.out, ['COMMON'])
        row = table[table.seed == 42].iloc[0]
        self.assertEqual(row.epoch_min_val_loss, 2)
        self.assertEqual(row.epoch_max_val_f1, 3)
        self.assertFalse(row.same_epoch)

    def test_stability_and_consistency(self):
        preds, _ = discover_predictions(self.out, ['COMMON', 'ALWAYS3'])
        preds = preds[preds.seed.isin([42, 43, 44])]
        overall, per_class, _, deltas = compare_predictions(preds, self.settings)
        stab = seed_stability(overall, per_class)
        self.assertEqual(set(stab.n_seeds), {3})
        self.assertIn('recall_glaucoma_mean', stab)
        cons = paired_consistency(deltas)
        f1 = cons[(cons.metric == 'macro_f1')].iloc[0]
        self.assertEqual(f1.n_seeds, 3)
        self.assertTrue(f1.same_sign_all_seeds)

    def test_consolidate_ignores_incomplete_seed_and_writes_report(self):
        summary = consolidate(Path(self.tmp.name), self.settings, self.out)
        self.assertEqual(summary['complete_seeds'], [42, 43, 44])
        self.assertEqual(summary['incomplete_seeds'], [45])
        text = (self.out / 'RELATORIO_SEMENTES.md').read_text(encoding='utf8')
        self.assertIn('MENOR PERDA', text)
        self.assertTrue((self.out / 'estabilidade_entre_sementes.csv').is_file())


class FilterIsolationTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_arch_config(ROOT)
        self.cfg['work_size'] = 128
        self.image = np.zeros((220, 340, 3), np.uint8)
        cv2.ellipse(self.image, (170, 110), (120, 96), 0, 0, 360, (170, 100, 50), -1)
        cv2.line(self.image, (80, 55), (280, 160), (100, 55, 30), 2)

    def test_only_target_profile_differs_from_common(self):
        common_state, common_out, _, _ = evaluate_policy(self.image, self.cfg, 'COMMON')
        _, always3, _, _ = evaluate_policy(self.image, self.cfg, 'ALWAYS3')
        always = {o['profile']: o for o in always3}
        for policy, (target, adaptive) in ISOLATION_POLICIES.items():
            state, outputs, _, _ = evaluate_isolation(self.image, self.cfg, policy)
            self.assertTrue(np.array_equal(state.image, common_state.image))
            for o in outputs:
                if o['profile'] != target:
                    self.assertTrue(np.array_equal(o['image'], state.image), policy)
                    self.assertEqual(o['specific_actions'], ())
                elif not adaptive:
                    # Versao fixa = mesmo filtro que o ALWAYS3 aplica naquele perfil.
                    self.assertTrue(np.array_equal(o['image'], always[target]['image']))

    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            evaluate_isolation(self.image, self.cfg, 'ISO_XYZ')

    def test_activation_table_without_labels_in_processing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'a.png'
            cv2.imwrite(str(path), cv2.cvtColor(self.image, cv2.COLOR_RGB2BGR))
            frame = pd.DataFrame([dict(image_id='a', path='a.png', source_class='dr', split='validation')])
            table = activation_table(Path(tmp), self.cfg, frame)
            self.assertEqual(len(table), len(ISOLATION_POLICIES))
            fixed = table[~table.adaptive]
            self.assertTrue(fixed.activated.all())
            summary, reasons, by_class = summarize_activation(table)
            self.assertEqual(set(summary.policy), set(ISOLATION_POLICIES))


class DeviceBenchmarkTests(unittest.TestCase):
    def test_preprocessing_only_run_and_summary(self):
        from src.device_benchmark import run_benchmark, summarize, write_report, device_environment
        cfg = load_arch_config(ROOT)
        cfg['work_size'] = 128
        img = np.zeros((200, 260, 3), np.uint8)
        cv2.circle(img, (130, 100), 90, (160, 90, 40), -1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'x.png'
            cv2.imwrite(str(path), img)
            raw = run_benchmark(Path(tmp), cfg, [path], ['COMMON', 'ALWAYS3'], repeats=2, warmup=0)
            self.assertEqual(len(raw), 4)
            self.assertFalse(raw.inference.any())
            summary = summarize(raw, budget_ms=10_000, budget_mib=1500)
            self.assertTrue(summary.within_time_budget.all())
            write_report(Path(tmp) / 'out', raw, summary, device_environment(), None)
            text = (Path(tmp) / 'out' / 'RELATORIO.md').read_text(encoding='utf8')
            self.assertIn('sem inferencia', text)


class LeakageTests(unittest.TestCase):
    def test_strong_pairs_clusters_and_impact(self):
        from src.leakage_audit import classify_pairs, leakage_table, impact_on_predictions
        pairs = pd.DataFrame(dict(image_id_a=['a', 'b', 'x'], image_id_b=['b', 'c', 'y'],
                                  p_distance=[0, 2, 5], d_distance=[1, 3, 12]))
        pairs = classify_pairs(pairs)
        self.assertEqual(list(pairs.forca), ['forte', 'forte', 'fraco'])
        frame = pd.DataFrame(dict(image_id=['a', 'b', 'c', 'x', 'y'],
                                  split=['train', 'test', 'validation', 'train', 'test'],
                                  source_class=['glaucoma', 'glaucoma', 'amd', 'dr', 'dr']))
        table = leakage_table(frame, pairs[pairs.forca == 'forte'])
        self.assertEqual(table.dup_cluster.nunique(), 1)
        self.assertTrue(table.conflicting_labels.all())
        leaked = table[table.split.isin(('validation', 'test')) & table.copy_in_train]
        self.assertEqual(set(leaked.image_id), {'b', 'c'})
        preds = _fake_predictions(42, 'COMMON', n=8)
        impact = impact_on_predictions(preds, ['test000'], CLASSES)
        self.assertEqual(set(impact.subset), {'teste_completo', 'somente_vazadas', 'teste_limpo'})
        self.assertEqual(int(impact[impact.subset == 'teste_limpo'].n.iloc[0]), 7)


class EnvironmentLogTests(unittest.TestCase):
    def test_writes_json_even_on_error(self):
        from src.training_environment import TrainingEnvironmentLog
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                with TrainingEnvironmentLog(Path(tmp), 'teste', seeds=[42]):
                    raise RuntimeError('falhou')
            files = list(Path(tmp).glob('ambiente_treino_teste_*.json'))
            self.assertEqual(len(files), 1)
            data = json.loads(files[0].read_text(encoding='utf8'))
            self.assertFalse(data['finished_ok'])
            self.assertIn('cuda_available', data)
            self.assertEqual(data['seeds'], [42])


if __name__ == '__main__':
    unittest.main()
