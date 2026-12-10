import unittest
import numpy as np
from src.tflite_predictions import _input_tensor, _output_probability

class FakeModel:
    def __init__(self,values,detail):
        self.values=values
        self.detail=detail
    def get_output_details(self):
        return [self.detail]
    def get_tensor(self,index):
        return self.values

class TFLiteHelperTests(unittest.TestCase):
    def test_float_input(self):
        image=np.full((32,32,3),255,np.uint8)
        detail={'shape':np.array([1,16,16,3]),'dtype':np.float32}
        x=_input_tensor(image,detail,'zero_one')
        self.assertEqual(x.shape,(1,16,16,3))
        self.assertTrue(np.all(x==1.0))
    def test_quantized_input(self):
        image=np.full((32,32,3),255,np.uint8)
        detail={'shape':np.array([1,16,16,3]),'dtype':np.uint8,'quantization':(1/255,0)}
        x=_input_tensor(image,detail,'zero_one')
        self.assertTrue(np.all(x==255))
    def test_softmax_logits(self):
        model=FakeModel(np.array([[0.,4.]]),{'index':0,'dtype':np.float32})
        p=_output_probability(model,{'positive_output_index':1,'logits':True})
        self.assertGreater(p,.98)
    def test_invalid_probability_rejected(self):
        model=FakeModel(np.array([[2.]]),{'index':0,'dtype':np.float32})
        with self.assertRaises(ValueError):
            _output_probability(model,{'positive_output_index':0,'logits':False})
