import unittest
from pathlib import Path
import copy
import numpy as np
import cv2
import pandas as pd
from src.architecture_compare import (POLICY_NAMES,load_arch_config,evaluate_policy,
    _run_one_benchmark,summary_by_scenario,compare_paired,diagnostic_template)


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parents[1]
        self.cfg=load_arch_config(self.root)
        self.cfg['work_size']=128
        self.image=np.zeros((220,340,3),np.uint8)
        cv2.ellipse(self.image,(170,110),(120,96),0,0,360,(170,100,50),-1)
        cv2.line(self.image,(80,55),(280,160),(100,55,30),2)
        self.cfg['arch_comp']['bootstrap_repeats']=60

    def test_exact_same_common_state_for_competing_architectures(self):
        x=self.image.copy()
        common_state,_,_,_=evaluate_policy(self.image,self.cfg,'COMMON')
        for policy in ('HYBRID','ALWAYS3'):
            state,outputs,_,_=evaluate_policy(self.image,self.cfg,policy)
            self.assertTrue(np.array_equal(state.image,common_state.image))
            self.assertTrue(np.array_equal(state.mask,common_state.mask))
            self.assertEqual(tuple(o['profile'] for o in outputs),('dr','glaucoma','amd'))
        self.assertTrue(np.array_equal(self.image,x))

    def test_always3_outputs_identical_to_redundant(self):
        _,first,_,_=evaluate_policy(self.image,self.cfg,'ALWAYS3')
        _,second,_,_=evaluate_policy(self.image,self.cfg,'ALWAYS3_REDUNDANT')
        for a,b in zip(first,second):
            self.assertEqual(a['profile'],b['profile'])
            self.assertEqual(a['specific_actions'],b['specific_actions'])
            self.assertTrue(np.array_equal(a['image'],b['image']))

    def test_profiles_are_fixed_when_fov_reliable(self):
        st, outputs, _,_=evaluate_policy(self.image,self.cfg,'ALWAYS3')
        self.assertTrue(st.info['fov_reliable'])
        self.assertEqual([bool(o['specific_actions']) for o in outputs],[True,True,True])

    def test_policies_and_benchmark_outputs(self):
        for policy in POLICY_NAMES:
            result=_run_one_benchmark(self.image,self.cfg,policy)
            self.assertGreater(result['total_ms'],0)
            self.assertGreaterEqual(result['specific_profiles'],0)
            self.assertLessEqual(result['specific_profiles'],3)

    def test_template_does_not_invent_disease_labels(self):
        data=pd.DataFrame([dict(image_id='a',source_class='dr',subset='exploration'),
                           dict(image_id='b',source_class='normal',subset='exploration')])
        template=diagnostic_template(data)
        for name in ('confirmed_dr','confirmed_glaucoma','confirmed_amd','patient_id'):
            self.assertTrue(template[name].eq('').all())

    def test_cluster_bootstrap_unit_is_original_image(self):
        rows=[]
        for idx in range(4):
            for method in ('HYBRID','ALWAYS3'):
                for level in (1,2,3):
                    rows.append(dict(image_id=f'patient_{idx}',policy=method,
                       profile='dr',degradation='dark',level=level,
                       restoration_gain=float(idx+(1 if method=='HYBRID' else 0)),
                       stability_ssim=.9,coverage=1,specific_applied=1))
        df=pd.DataFrame(rows)
        ci=compare_paired(df,self.cfg)
        g=ci[(ci.policy_a=='HYBRID')&(ci.policy_b=='ALWAYS3')&(ci.indicator=='mean_gain')]
        self.assertEqual(int(g.iloc[0].n_images),4)
        self.assertAlmostEqual(float(g.iloc[0].mean_delta),1)
        self.assertAlmostEqual(float(g.iloc[0].ci95_low),1)

if __name__=='__main__': unittest.main()
