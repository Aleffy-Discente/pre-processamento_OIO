import unittest
from pathlib import Path
import numpy as np
import cv2
from src.paired_experiment import load_paired_config
from src.quality import prepare, letterbox, degrade
from src.benchmark import run_case, verify_sharing
from src.adaptive import pipeline
from src.paired_experiment import stable_seed, variants, measures, summarise
import pandas as pd


class PairedTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_paired_config(Path(__file__).resolve().parents[1])
        self.cfg['work_size'] = 128
        self.rgb = np.zeros((200, 320, 3), dtype=np.uint8)
        cv2.ellipse(self.rgb, (160,100), (116,82),0,0,360,(190,100,45),-1)
        cv2.line(self.rgb,(100,70),(190,120),(80,55,20),2)

    def test_letterbox_rejects_invalid_mask(self):
        with self.assertRaises(ValueError):
            letterbox(self.rgb, np.ones((1,1), np.uint8), 128)
        x, m = letterbox(self.rgb, np.ones(self.rgb.shape[:2],np.uint8),128)
        self.assertEqual(x.shape[:2],m.shape)
        self.assertEqual(m.shape,(128,128))

    def test_mask_reprojection_all_sizes(self):
        for h,w in ((70,90),(128,128),(200,320),(1000,250),(270,140)):
            img = cv2.resize(self.rgb,(w,h))
            for crop in (True,False):
                result,mask,info=prepare(img,self.cfg,crop=crop)
                self.assertEqual(result.shape[:2],mask.shape)
                self.assertEqual(mask.dtype,np.uint8)
                self.assertTrue(mask.any())

    def test_three_levels_and_seed(self):
        mask=np.ones(self.rgb.shape[:2],np.uint8)
        for kind in self.cfg['synthetic']['kinds']:
            for level in (1,2,3):
                a=degrade(self.rgb,mask,kind,level,seed=stable_seed('x',kind,level,42))
                b=degrade(self.rgb,mask,kind,level,seed=stable_seed('x',kind,level,42))
                self.assertTrue(np.array_equal(a,b))
        with self.assertRaises(ValueError):
            degrade(self.rgb,mask,'blur',4)

    def test_minimal_benchmark(self):
        result=run_case(self.rgb,self.cfg,'B00_minimal')
        self.assertGreaterEqual(result['total_ms'],0)

    def test_reference_identical(self):
        metric=measures(self.rgb,self.rgb,np.ones(self.rgb.shape[:2],np.uint8))
        self.assertAlmostEqual(metric['ssim'],1,places=5)
        self.assertAlmostEqual(metric['mae'],0)

    def test_all_methods_and_shared(self):
        self.assertTrue(verify_sharing(self.rgb,self.cfg))
        for method in self.cfg['synthetic']['methods']:
            state, outputs = pipeline(self.rgb,self.cfg,method)
            self.assertEqual(len(list(outputs)),3)

    def test_summary_does_not_derive_diagnostic_score(self):
        df=pd.DataFrame([dict(method='E05',profile='dr',degradation='original',level=0,
                              image_id='a',aligned=True,coverage=1.,geometry_changed=False,ssim=1.,mae=0.,psnr=np.inf,restoration_gain=0.,input_mae=0.,restoration_mae=0.,common_ms=3.)])
        f=pd.DataFrame([dict(degradation='original',flag_blur=0,flag_dark=0,
                             flag_low_contrast=0,flag_uneven=0,flag_glare_candidate=0,
                             flag_color_candidate=0)])
        result,_=summarise(df,f)
        self.assertIn('median_mae',result.columns)
        self.assertNotIn('sensitivity',result.columns)


if __name__=='__main__':
    unittest.main()
