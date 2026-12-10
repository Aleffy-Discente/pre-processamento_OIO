import unittest
from pathlib import Path
import pandas as pd
from src.architecture_compare import load_arch_config
from src.diagnostic_compare import (validate_predictions,statistics,
    choose_threshold,evaluate_predictions)


class ClinicalEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.cfg=load_arch_config(Path(__file__).resolve().parents[1])
        cl=self.cfg['arch_comp']['clinical']
        for name in ('minimum_validation_positives','minimum_validation_negatives','minimum_test_positives','minimum_test_negatives'):
            cl[name]=2
        cl['bootstrap_repeats']=50
        rows=[]
        for split in ('validation','test'):
            for policy in ('HYBRID','ALWAYS3'):
                for i in range(20):
                    truth=int(i%2==1)
                    rows.append(dict(image_id=f'{split}_{i}',patient_id=f'{split}_p{i}',
                     policy=policy,profile='dr',split=split,truth=truth,
                     score=(.8 if truth else .2) if policy=='HYBRID' else (.65 if truth else .4)))
        self.df=pd.DataFrame(rows)

    def test_unequal_prediction_image_sets_rejected(self):
        partial=self.df.drop(self.df.index[-1])
        with self.assertRaisesRegex(ValueError,'nao pareadas'):
            validate_predictions(partial,self.cfg)

    def test_patient_leakage_rejected(self):
        broken=self.df.copy()
        broken.loc[broken['image_id']=='test_0','patient_id']='validation_p0'
        with self.assertRaisesRegex(ValueError,'simultaneamente'):
            validate_predictions(broken,self.cfg)

    def test_truth_inconsistency_rejected(self):
        broken=self.df.copy()
        idx=broken[(broken.policy=='ALWAYS3')&(broken.image_id=='test_0')].index
        broken.loc[idx,'truth']=1
        with self.assertRaisesRegex(ValueError,'inconsistentes'):
            validate_predictions(broken,self.cfg)

    def test_valid_evaluation_selects_threshold_on_validation_only(self):
        thresholds,metrics,deltas=evaluate_predictions(self.df,self.cfg)
        self.assertEqual(len(thresholds),2)
        self.assertEqual(len(metrics),4)
        self.assertTrue((metrics[metrics.split=='test'].sensitivity==1).all())
        self.assertIn('ci95_low',deltas.columns)
        self.assertTrue((deltas.n_patients==20).all())

    def test_insufficient_samples_do_not_produce_winner(self):
        cfg=self.cfg
        cfg['arch_comp']['clinical']['minimum_test_positives']=100
        _,metrics,deltas=evaluate_predictions(self.df,cfg)
        self.assertTrue((metrics.status=='AMOSTRA_INSUFICIENTE').all())
        self.assertTrue(deltas.empty)

    def test_average_precision_with_tied_scores(self):
        result=statistics([0,1,0,1],[.5,.5,.5,.5],.5)
        self.assertAlmostEqual(result['pr_auc'],.5)

    def test_metric_identical(self):
        stat=statistics([0,1,0,1],[.1,.9,.1,.9],.5)
        self.assertEqual(stat['f1'],1.0)
        self.assertEqual(stat['roc_auc'],1.0)
        self.assertEqual(stat['pr_auc'],1.0)

if __name__=='__main__':unittest.main()
