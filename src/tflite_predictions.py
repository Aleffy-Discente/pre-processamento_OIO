"""Inferencia TFLite opcional. So usa modelos fornecidos pelo pesquisador.

Um modelo por politica e doenca, treinado com a MESMA preparacao que recebe aqui.
Nao inclui modelos, nao treina, nao atribui rotulos de doenca pela classe da pasta.
"""
from __future__ import annotations
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from .data import load_row,load_samples,PROFILES
from .architecture_compare import evaluate_policy


def _interpreter(path,threads):
    try:
        from tflite_runtime.interpreter import Interpreter
    except ImportError:
        try:
            import tensorflow as tf
        except ImportError as e:
            raise RuntimeError('Instale tflite-runtime compatível ou TensorFlow para executar modelos TFLite.') from e
        Interpreter=tf.lite.Interpreter
    model=Interpreter(model_path=str(path),num_threads=int(threads))
    model.allocate_tensors()
    return model


def _input_tensor(image,detail,input_range):
    shape=detail['shape']
    if len(shape)!=4 or int(shape[0])!=1 or int(shape[-1])!=3:
        raise ValueError('Modelo requer NHWC com batch=1 e 3 canais RGB.')
    target=(int(shape[2]),int(shape[1]))
    if min(target)<=0:
        raise ValueError('O modelo precisa de dimensoes de entrada fixas positivas.')
    interp=cv2.INTER_AREA if max(image.shape[:2])>max(target) else cv2.INTER_LINEAR
    resized=cv2.resize(image,target,interpolation=interp).astype(np.float32)
    if input_range=='zero_one':
        x=resized/255
    elif input_range=='minus_one_one':
        x=resized/127.5-1.0
    elif input_range=='zero_255':
        x=resized
    else:
        raise ValueError('Faixa de entrada desconhecida: '+input_range)
    dtype=detail['dtype']
    if np.issubdtype(dtype,np.integer):
        scale,zp=detail['quantization']
        if scale<=0:
            raise ValueError('Modelo inteiro sem quantizacao valida no tensor de entrada.')
        x=np.rint(x/scale+zp)
        bounds=np.iinfo(dtype)
        x=np.clip(x,bounds.min,bounds.max)
    return x.astype(dtype)[None,...]


def _output_probability(model,config):
    detail=model.get_output_details()[0]
    raw=model.get_tensor(detail['index'])
    values=np.asarray(raw).reshape(-1).astype(np.float64)
    if np.issubdtype(detail['dtype'],np.integer):
        scale,zp=detail['quantization']
        if scale<=0: raise ValueError('Saida quantizada sem parametros validos.')
        values=(values-zp)*scale
    if config.get('logits',False):
        if len(values)==1:
            values=1/(1+np.exp(-np.clip(values,-80,80)))
        else:
            z=values-values.max()
            e=np.exp(z);values=e/e.sum()
    idx=int(config.get('positive_output_index',0))
    if idx<0 or idx>=len(values): raise ValueError('Indice da classe positiva invalido.')
    p=float(values[idx])
    if not 0<=p<=1 or not np.isfinite(p):
        raise ValueError('A saida nao e probabilidade. Configure logits/indice conforme o modelo.')
    return p


def predict_registry(root,cfg,registry_path,labels_path):
    root=Path(root)
    reg=json.loads(Path(registry_path).read_text(encoding='utf8'))
    labels=pd.read_csv(labels_path,dtype={'image_id':str,'patient_id':str,'split':str})
    columns={'image_id','patient_id','split',*(f'confirmed_{p}' for p in PROFILES)}
    if not columns.issubset(labels.columns):
        raise ValueError('Rotulos exigidos: '+','.join(sorted(columns)))
    if labels.image_id.duplicated().any(): raise ValueError('IDs de imagem duplicados no CSV de rotulos.')
    if labels.patient_id.isna().any() or labels.patient_id.astype(str).str.strip().eq('').any():
        raise ValueError('patient_id deve estar preenchido com identificador anonimo de paciente.')
    if not labels.split.isin(('validation','test')).all():
        raise ValueError('Use somente validation e test; nao misture treinamento.')
    if labels.groupby('patient_id').split.nunique().gt(1).any():
        raise ValueError('Vazamento: mesmo paciente em validacao e teste.')
    sample=load_samples(root,cfg)
    data=sample.merge(labels,on='image_id',how='inner',validate='one_to_one')
    if data.empty: raise ValueError('Nenhum image_id de rotulo encontrado nas amostras do dataset.')
    # Nao supor que cada pasta seja negativa para as demais doencas.
    rows=[]
    for policy,group in reg['models'].items():
        if policy not in cfg['arch_comp']['policies']:
            raise ValueError('Politica do modelo nao esta na comparacao: '+policy)
        for profile in PROFILES:
            if profile not in group: continue
            model_path=root/group[profile]
            if not model_path.exists(): raise FileNotFoundError(model_path)
            model=_interpreter(model_path,cfg['opencv_threads'])
            input_detail=model.get_input_details()[0]
            output_detail=model.get_output_details()[0]
            for rec in data.to_dict('records'):
                truth=rec['confirmed_'+profile]
                if pd.isna(truth) or str(truth).strip()=='': continue
                if str(truth) not in ('0','1','0.0','1.0'):
                    raise ValueError('Rotulo deve ser 0 ou 1 confirmado: '+rec['image_id'])
                img=load_row(root,rec)
                start=perf_counter()
                state,outputs,_,_=evaluate_policy(img,cfg,policy)
                selected=next(r['image'] for r in outputs if r['profile']==profile)
                tensor=_input_tensor(selected,input_detail,reg.get('input_range','zero_one'))
                preprocess_ms=(perf_counter()-start)*1000
                start=perf_counter()
                model.set_tensor(input_detail['index'],tensor)
                model.invoke()
                model_ms=(perf_counter()-start)*1000
                score=_output_probability(model,reg)
                rows.append(dict(image_id=rec['image_id'],patient_id=rec['patient_id'],
                                 policy=policy,profile=profile,split=rec['split'],
                                 truth=int(float(truth)),score=score,
                                 preprocess_ms=preprocess_ms,model_ms=model_ms))
            del model
    if not rows: raise ValueError('Nenhuma previsao gerada. Confira os rotulos.')
    return pd.DataFrame(rows)
