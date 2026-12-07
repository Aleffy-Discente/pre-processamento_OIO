import copy
import unittest
from pathlib import Path
import numpy as np
import cv2
from src.data import load_config,PROFILES
from src.quality import prepare,quality,degrade
from src.adaptive import pipeline,status
from src.benchmark import verify_sharing
from src.preprocessing import normalize

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.cfg=load_config(Path(__file__).resolve().parents[1])
        self.cfg["work_size"]=256
        self.rgb=np.zeros((240,320,3),np.uint8)
        cv2.ellipse(self.rgb,(160,120),(112,108),0,0,360,(170,95,45),-1)
        for x in range(80,241,12):
            cv2.line(self.rgb,(160,120),(x,60),(100,40,20),2)
        cv2.circle(self.rgb,(200,120),12,(220,180,90),-1)

    def test_profiles_and_original(self):
        old=self.rgb.copy()
        for method in ("E00","E01","E02","E03","E04","E05"):
            st,outputs=pipeline(self.rgb,self.cfg,method)
            names=[]
            for p,img,actions,ms in outputs:
                names.append(p)
                self.assertEqual(img.shape,(256,256,3))
                self.assertEqual(img.dtype,np.uint8)
                self.assertTrue(np.array_equal(img[st.mask==0],st.base[st.mask==0]))
                if not actions: self.assertTrue(np.array_equal(img,st.image))
                x=normalize(img)
                self.assertEqual(x.dtype,np.float32)
                self.assertTrue(x.min()>=0 and x.max()<=1)
            self.assertEqual(tuple(names),PROFILES)
        self.assertTrue(np.array_equal(self.rgb,old))

    def test_quality_directions(self):
        ref,m,info=prepare(self.rgb,self.cfg)
        q=quality(ref,m,self.cfg)
        dark=quality(degrade(ref,m,"dark",2),m,self.cfg)
        blur=quality(degrade(ref,m,"blur",2),m,self.cfg)
        self.assertLess(dark["p50"],q["p50"])
        self.assertLess(blur["laplacian"],q["laplacian"])

    def test_review_and_no_corrections(self):
        blank=np.zeros((100,100,3),np.uint8)
        st,outputs=pipeline(blank,self.cfg,"E04")
        self.assertEqual(status(st)[0],"review")
        self.assertFalse(st.info["fov_reliable"])
        self.assertFalse(st.actions)
        self.assertTrue(all(not a for _,_,a,_ in outputs))

    def test_shared_equivalence(self):
        self.assertTrue(verify_sharing(self.rgb,self.cfg))

if __name__=="__main__":
    unittest.main()
