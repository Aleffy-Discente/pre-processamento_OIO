"""Politicas _DISCO: so a vista de glaucoma muda."""
import inspect
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.architecture_compare import load_arch_config, evaluate_policy
from tests.test_optic_disc import synthetic_retina

ROOT = Path(__file__).resolve().parents[1]


class DiscPolicyTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_arch_config(ROOT)
        self.cfg['work_size'] = 256
        self.img = synthetic_retina()

    def test_only_glaucoma_view_changes(self):
        from src.disc_policies import DISC_POLICIES, evaluate_disc_policy
        for policy, (base, _, _) in DISC_POLICIES.items():
            _, base_out, _, _ = evaluate_policy(self.img, self.cfg, base)
            _, out, _, _ = evaluate_disc_policy(self.img, self.cfg, policy)
            b = {o['profile']: o for o in base_out}
            o = {x['profile']: x for x in out}
            for p in ('dr', 'amd'):
                self.assertTrue(np.array_equal(o[p]['image'], b[p]['image']), (policy, p))
            self.assertEqual(o['glaucoma']['image'].shape, (224, 224, 3))
            self.assertIn('disc_crop', o['glaucoma']['specific_actions'])

    def test_hybrid_fallback_when_unreliable(self):
        from src.disc_policies import evaluate_disc_policy
        from src.optic_disc import Disc
        with patch('src.disc_policies.locate_disc', return_value=Disc(300, 300, 40, 0.1, False)):
            _, out, _, _ = evaluate_disc_policy(self.img, self.cfg, 'HYBRID_DISCO')
        _, hyb, _, _ = evaluate_policy(self.img, self.cfg, 'HYBRID')
        g = next(o for o in out if o['profile'] == 'glaucoma')
        h = next(o for o in hyb if o['profile'] == 'glaucoma')
        self.assertTrue(np.array_equal(g['image'], h['image']))
        self.assertIn('disc_fallback', g['specific_actions'])

    def test_common_disco_no_clahe(self):
        from src import disc_policies
        calls = []
        real = disc_policies.disc_crop
        def spy(*a, **k):
            calls.append(k.get('clahe_clip'))
            return real(*a, **k)
        with patch('src.disc_policies.disc_crop', side_effect=spy):
            disc_policies.evaluate_disc_policy(self.img, self.cfg, 'COMMON_DISCO')
            disc_policies.evaluate_disc_policy(self.img, self.cfg, 'ALWAYS3_DISCO')
        self.assertEqual(calls, [None, 1.5])

    def test_train_isolation_default_unchanged(self):
        from src.filter_isolation import train_isolation
        params = inspect.signature(train_isolation).parameters
        self.assertEqual(list(params)[:7], ['root', 'policies', 'seeds', 'epochs', 'weights', 'pilot', 'overwrite'])
        self.assertIsNone(params['evaluator'].default)
        self.assertEqual(params['output_name'].default, 'isolamento_filtros_v1')


if __name__ == '__main__':
    unittest.main()
