"""Tests for exploratory Gondar study; clinical labels must never be inferred."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np
import pandas as pd

from src.gondar_multiclass import (audit,build_split,read_split,metrics,compare_predictions,
    resolution_baseline, select_pilot, load_settings)


class FourClassStudyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for s in ('config','data/metadata','data/raw/gondar'):
            (self.root/s).mkdir(parents=True,exist_ok=True)
        cfg=json.loads((Path(__file__).parents[1]/'config/gondar_multiclass.json').read_text())
        cfg['input_size']=64
        cfg['cache_mode']='none'
        cfg['epochs']=1
        cfg['batch_size']=2
        cfg['bootstrap_repeats']=24
        cfg['pilot_train_per_class']=3
        cfg['pilot_validation_per_class']=1
        cfg['pilot_test_per_class']=1
        (self.root/'config/gondar_multiclass.json').write_text(json.dumps(cfg))
        self.cfg=load_settings(self.root)
        records=[]
        rng=np.random.default_rng(42)
        for k,cls in enumerate(cfg['class_names']):
            directory=self.root/'data/raw/gondar'/cls
            directory.mkdir(parents=True,exist_ok=True)
            for i in range(9):
                img=rng.integers(0,255,size=(64,64,3),dtype=np.uint8)
                img[:,:,0]=np.uint8(k*55)
                file=directory/f'{cls} ({i}).png'
                success,buffer=cv2.imencode('.png',img)
                self.assertTrue(success)
                content=buffer.tobytes();file.write_bytes(content)
                records.append(dict(filename=file.name,path=file.relative_to(self.root).as_posix(),
                                    **{'class':cls},width=64,height=64,channels=3,size_kb=len(content)/1024,
                                    sha256=hashlib.sha256(content).hexdigest(),valid=True))
        pd.DataFrame(records).to_csv(self.root/'data/metadata/manifest.csv',index=False)

    def test_splits_class_and_group_independent(self):
        frame,_=build_split(self.root,self.cfg)
        self.assertEqual(len(frame),36)
        loaded=read_split(self.root,self.cfg,check_files=True)
        self.assertEqual(len(loaded),36)
        self.assertTrue((pd.crosstab(loaded.source_class,loaded.split)>0).all().all())
        self.assertTrue(loaded.groupby('group_id').split.nunique().eq(1).all())
        self.assertEqual(set(loaded.label),{0,1,2,3})

    def test_split_prevent_replacement_or_modification(self):
        build_split(self.root,self.cfg)
        with self.assertRaises(FileExistsError):build_split(self.root,self.cfg)
        path=self.root/self.cfg['split_manifest']
        frame=pd.read_csv(path)
        frame.loc[0,'split']='train' if frame.loc[0,'split']!='train' else 'test'
        frame.to_csv(path,index=False)
        with self.assertRaises(ValueError):read_split(self.root,self.cfg)

    def test_baseline_and_pilot(self):
        frame, counts, repeated, resolutions=audit(self.root,self.cfg,check_files=True)
        self.assertEqual(len(frame),36)
        self.assertEqual(counts.values.sum(),36)
        self.assertFalse(resolutions.empty)
        base=resolution_baseline(frame,self.cfg['class_names'])
        self.assertEqual(set(base.split),{'validation','test'})
        self.assertTrue(base.accuracy.between(0,1).all())
        subset=select_pilot(frame,self.cfg)
        self.assertLess(len(subset),len(frame))
        self.assertTrue(subset.groupby('group_id').split.nunique().eq(1).all())

    def test_metric_perfect_predictions(self):
        classes=self.cfg['class_names']
        y=np.asarray([0,1,2,3,0,1,2,3])
        score=np.eye(4)[y]*.97+.03/4
        score=score/score.sum(axis=1,keepdims=True)
        result, per, matrix=metrics(y,score,classes)
        self.assertAlmostEqual(result['accuracy'],1.)
        self.assertAlmostEqual(result['macro_f1'],1.)
        self.assertAlmostEqual(result['balanced_accuracy'],1.)
        self.assertAlmostEqual(result['macro_roc_auc_ovr'],1.)
        self.assertTrue(np.array_equal(np.diag(matrix),[2,2,2,2]))
        self.assertEqual(per.fn.sum(),0)

    def test_paired_bootstrap_and_invalid_pairs(self):
        frame,_=build_split(self.root,self.cfg)
        test=frame[frame.split=='test']
        val=frame[frame.split=='validation']
        rows=[]
        for split,part in (('validation',val),('test',test)):
            for row in part.to_dict('records'):
                for policy in self.cfg['policies']:
                    score=np.full(4,.02)
                    correct=int(row['label'])
                    if policy=='ALWAYS3':
                        wrong=(correct+1)%4
                        score[wrong]=.94
                    else:
                        score[correct]=.94
                    rows.append(dict(image_id=row['image_id'],group_id=row['group_id'],
                              policy=policy,truth=correct,split=split,seed=42,
                              **{'score_'+c:score[i] for i,c in enumerate(self.cfg['class_names'])}))
        preds=pd.DataFrame(rows)
        overall,per,cm,diff=compare_predictions(preds,self.cfg)
        self.assertEqual(len(overall),6)
        self.assertAlmostEqual(overall.query("policy == 'HYBRID' and split == 'test'").accuracy.iloc[0],1.)
        row=diff[(diff.policy_a=='ALWAYS3')&(diff.policy_b=='HYBRID')&(diff.metric=='accuracy')]
        self.assertEqual(len(row),1)
        self.assertLess(row.delta_a_minus_b.iloc[0],0)
        broken=preds.drop(preds.query("policy=='HYBRID' and split=='test'").index[:1])
        with self.assertRaises(ValueError):compare_predictions(broken,self.cfg)

    def test_four_class_trainer_without_real_network(self):
        from src.gondar_multiclass_train import train_policy
        import torch
        frame,_=build_split(self.root,self.cfg)
        class TinyNet(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.net=torch.nn.Sequential(torch.nn.Flatten(),torch.nn.Linear(64*64*3,4))
            def forward(self,x):
                b=x.shape[0]
                return self.net(x.reshape(b*3,3,64,64)).reshape(b,3,4).mean(dim=1)
        # Simulate preprocessing, verifying training/metrics/save/resume without network download.
        def fake_views(root,row,policy,settings,cfg):
            raw=cv2.imread(str(Path(root)/row['path']))
            img=cv2.cvtColor(raw,cv2.COLOR_BGR2RGB)
            return np.stack([img]*3)
        out=self.root/'results/smoke'
        with patch('src.gondar_multiclass_train.create_model',side_effect=lambda s,settings:TinyNet()),\
             patch('src.gondar_multiclass_train.render_views',side_effect=fake_views):
            pred=train_policy(self.root,frame,self.cfg,{},'COMMON',42,out,'test_preprocess')
            self.assertEqual(len(pred),len(frame[frame.split!='train']))
            self.assertEqual(set(pred.split),{'validation','test'})
            self.assertTrue((out/'seed_42/COMMON/model_state.pt').exists())
            same=train_policy(self.root,frame,self.cfg,{},'COMMON',42,out,'test_preprocess')
            self.assertEqual(len(same),len(pred))
            changed=copy.deepcopy(self.cfg);changed['epochs']=2
            with self.assertRaises(ValueError):train_policy(self.root,frame,changed,{},'COMMON',42,out,'test_preprocess')

    def test_views_no_label_routing(self):
        from src.gondar_multiclass_train import render_views
        import sys,types
        row=dict(path='data/raw/gondar/normal/normal (0).png',label=3)
        calls=[]
        fake_data=types.ModuleType('src.data')
        fake_data.read_rgb=lambda path:np.zeros((80,80,3),dtype=np.uint8)
        fake_arch=types.ModuleType('src.architecture_compare')
        def evaluate_policy(rgb,cfg,policy):
            calls.append((policy,rgb.shape))
            return None,[{'profile':p,'image':np.full((80,80,3),i,dtype=np.uint8)} for i,p in enumerate(self.cfg['view_order'])],0,0
        fake_arch.evaluate_policy=evaluate_policy
        with patch.dict(sys.modules,{'src.data':fake_data,'src.architecture_compare':fake_arch}):
            a=render_views(self.root,row,'HYBRID',self.cfg,{})
            row['label']=0
            b=render_views(self.root,row,'HYBRID',self.cfg,{})
        self.assertTrue(np.array_equal(a,b))
        self.assertEqual(a.shape,(3,64,64,3))
        self.assertEqual(len(calls),2)

    def test_full_pilot_reports(self):
        from src.gondar_multiclass_train import run
        import sys,types,torch
        # The user already has the architecture patch. Here its interfaces are mocked
        # to validate the whole report generator without shipping or using clinical data.
        arch=types.ModuleType('src.architecture_compare')
        arch.load_arch_config=lambda root:{}
        for name in ['architecture_compare.py','adaptive.py','preprocessing.py','quality.py','gondar_multiclass_train.py']:
            file=self.root/'src'/name
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text('test source fingerprint')
        class TinyNet(torch.nn.Module):
            def __init__(self):
                super().__init__();self.net=torch.nn.Sequential(torch.nn.Flatten(),torch.nn.Linear(3*64*64,4))
            def forward(self,x):
                b=x.shape[0]
                return self.net(x.reshape(b*3,3,64,64)).reshape(b,3,4).mean(dim=1)
        def fake_views(root,row,policy,settings,cfg):
            img=cv2.cvtColor(cv2.imread(str(Path(root)/row['path'])),cv2.COLOR_BGR2RGB)
            return np.stack([img]*3)
        cfg=copy.deepcopy(self.cfg)
        cfg['pretrained']='none'
        with patch.dict(sys.modules,{'src.architecture_compare':arch}),\
             patch('src.gondar_multiclass_train.create_model',side_effect=lambda seed,settings:TinyNet()),\
             patch('src.gondar_multiclass_train.render_views',side_effect=fake_views):
            output=run(self.root,cfg,pilot=True,policy_selection=['COMMON','HYBRID'],seed_selection=[42],epochs=1)
        for p in ['metrics_overall.csv','metrics_per_class.csv','paired_delta_bootstrap.csv',
                  'confusion_matrices.csv','all_predictions.csv','resolution_baseline.csv','RELATORIO.md']:
            self.assertTrue((output/p).is_file(),p)
        result=pd.read_csv(output/'metrics_overall.csv')
        self.assertEqual(set(result.policy),{'COMMON','HYBRID'})
        self.assertEqual(set(result.split),{'validation','test'})
        delta=pd.read_csv(output/'paired_delta_bootstrap.csv')
        self.assertFalse(delta.empty)


if __name__=='__main__':unittest.main()
