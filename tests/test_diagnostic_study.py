import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import cv2
from src.diagnostic_data import make_template,read_manifest,audit_counts,validate_training_counts
from src.diagnostic_training import cache_hash,load_study_config

class DiagnosticManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/'data/metadata').mkdir(parents=True)
        (self.root/'data/raw/x').mkdir(parents=True)
        rows=[]
        for i in range(12):
            path=f'data/raw/x/{i}.png'
            cv2.imwrite(str(self.root/path),np.full((24,24,3),i*16,np.uint8))
            rows.append(dict(sha256=f'{i:024x}'+'0'*40,path=path,valid=True,**{'class':'normal'}))
        pd.DataFrame(rows).to_csv(self.root/'data/metadata/manifest.csv',index=False)
        self.p=self.root/'data/metadata/diagnostic_manifest.csv'
        self.rows=rows

    def _fill(self):
        make_template(self.root,self.p)
        d=pd.read_csv(self.p,dtype={'sha256':str,'image_id':str})
        d['patient_id']=[f'p{i}' for i in range(len(d))]
        d['split']=['train']*4+['validation']*4+['test']*4
        d['confirmed_dr']=[i%2 for i in range(len(d))]
        d['confirmed_amd']=[pd.NA]*len(d)
        d['confirmed_glaucoma']=[pd.NA]*len(d)
        d.to_csv(self.p,index=False)
        return d

    def test_template_does_not_invent_labels_or_patients(self):
        count,duplicated=make_template(self.root,self.p)
        self.assertEqual((count,duplicated),(12,0))
        d=pd.read_csv(self.p)
        self.assertTrue(d.confirmed_dr.isna().all())
        self.assertTrue(d.patient_id.isna().all())
        with self.assertRaises(FileExistsError):make_template(self.root,self.p)

    def test_audit_and_minima(self):
        self._fill();d=read_manifest(self.p,self.root)
        self.assertEqual(len(d),12)
        self.assertEqual(audit_counts(d,'dr').positives.sum(),6)
        validate_training_counts(d,'dr',2,2)
        with self.assertRaises(ValueError):validate_training_counts(d,'glaucoma',2,2)

    def test_patient_leakage_rejected(self):
        d=self._fill();d.loc[8,'patient_id']=d.loc[0,'patient_id'];d.to_csv(self.p,index=False)
        with self.assertRaisesRegex(ValueError,'Vazamento'):read_manifest(self.p,self.root)

    def test_unknown_label_not_automatically_zero(self):
        self._fill();d=read_manifest(self.p,self.root)
        self.assertTrue(d.confirmed_amd.isna().all())

    def test_invalid_label_rejected(self):
        d=self._fill();d.loc[0,'confirmed_glaucoma']='talvez';d.to_csv(self.p,index=False)
        with self.assertRaisesRegex(ValueError,'confirmed_glaucoma'):read_manifest(self.p,self.root)

    def test_missing_patient_rejected(self):
        d=self._fill();d.loc[0,'patient_id']='';d.to_csv(self.p,index=False)
        with self.assertRaisesRegex(ValueError,'patient_id'):read_manifest(self.p,self.root)

    def test_same_image_duplicate_rejected(self):
        d=self._fill();d.loc[1,'path']=d.loc[0,'path'];d.to_csv(self.p,index=False)
        with self.assertRaisesRegex(ValueError,'mesma imagem'):read_manifest(self.p,self.root)

if __name__=='__main__':unittest.main()
