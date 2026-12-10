"""Treino pareado e previsoes de MobileNetV3-Small em CPU/GPU externa ao Pi 4.

As politicas sao aplicadas ANTES do modelo, na mesma forma para treino,
validacao e teste. Os rotulos devem ser confirmados de forma independente.
"""
from __future__ import annotations
import copy
import hashlib
import json
import os
from pathlib import Path
import random
from time import perf_counter
import warnings

import cv2
import numpy as np
import pandas as pd

from .diagnostic_data import PROFILES,read_manifest,validate_training_counts,file_fingerprint


def load_study_config(root,filename='config/diagnostic_study.json'):
    return json.loads((Path(root)/filename).read_text(encoding='utf-8'))


def validate_study_config(config):
    from .architecture_compare import POLICY_NAMES
    policies=config['policies']; profiles=config['profiles']
    if not policies or any(p not in POLICY_NAMES for p in policies):
        raise ValueError('Politica nao suportada no config/diagnostic_study.json')
    if len(set(policies)) != len(policies):raise ValueError('Politicas repetidas.')
    if not profiles or any(p not in PROFILES for p in profiles):
        raise ValueError('Perfil nao suportado.')
    if len(set(profiles)) != len(profiles):raise ValueError('Perfis repetidos.')
    if len(set(config['seeds'])) != len(config['seeds']):raise ValueError('Sementes repetidas.')
    if config['pretrained'] not in ('imagenet','none'):
        raise ValueError('pretrained deve ser imagenet ou none.')
    if config['input_size']<64 or config['input_size']>1024:
        raise ValueError('input_size deve estar entre 64 e 1024.')
    for name in ('epochs','patience','batch_size'):
        if int(config[name])<=0:raise ValueError(name+' deve ser positivo.')


def _torch():
    try:
        import torch
        from torch.utils.data import Dataset,DataLoader
        from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
        return torch,Dataset,DataLoader,mobilenet_v3_small,MobileNet_V3_Small_Weights
    except ImportError as e:
        raise RuntimeError('Falta torch/torchvision. Instale requirements-diagnostico.txt em Python 3.11 ou 3.12 no PC.') from e


def cache_hash(cfg,study):
    """Invalida cache quando parametros OU codigo de pre-processamento mudarem."""
    payload=json.dumps({'exp_config':cfg,'input_size':study['input_size']},sort_keys=True).encode()
    h=hashlib.sha256(payload)
    source_dir=Path(__file__).resolve().parent
    for file in ('architecture_compare.py','adaptive.py','preprocessing.py','quality.py'):
        path=source_dir/file
        if path.exists():
            h.update(file.encode('utf-8'))
            h.update(path.read_bytes())
    return h.hexdigest()[:16]


def prepare_image(root,rel_path,policy,profile,study,cfg):
    """Imagem RGB uint8 e entrada identica a politica experimental."""
    from .data import read_rgb
    from .architecture_compare import evaluate_policy
    rgb=read_rgb(Path(root)/rel_path)
    state,outputs,_,_=evaluate_policy(rgb,cfg,policy)
    image=next((p['image'] for p in outputs if p['profile']==profile),None)
    if image is None:raise ValueError(f'Sem perfil {profile} para politica {policy}')
    size=int(study['input_size'])
    method=cv2.INTER_AREA if image.shape[0]>size or image.shape[1]>size else cv2.INTER_LINEAR
    return cv2.resize(image,(size,size),interpolation=method)


def cache_images(root,frame,policy,profile,study,cfg,verbose=True):
    """Cria cache de PNGs, sem modificar imagens clinicas originais."""
    root=Path(root)
    cache=root/'data'/'processed'/'diagnostic_training'/cache_hash(cfg,study)/policy/profile
    cache.mkdir(parents=True,exist_ok=True)
    paths={}
    for i,r in enumerate(frame.to_dict('records')):
        image_id=r['image_id']
        # Nao permitir que ID de pesquisa seja usado para percorrer pastas.
        if not isinstance(image_id,str) or not image_id.isascii() or not image_id.replace('_','').replace('-','').replace('.','').isalnum():
            raise ValueError('image_id contem caracteres nao permitidos: '+str(image_id))
        dst=cache/(image_id+'.png')
        if not dst.exists():
            img=prepare_image(root,r['path'],policy,profile,study,cfg)
            success,buf=cv2.imencode('.png',cv2.cvtColor(img,cv2.COLOR_RGB2BGR))
            if not success:raise IOError(f'Falha ao gravar cache: {dst}')
            tmp=dst.with_suffix('.partial')
            tmp.write_bytes(buf.tobytes());os.replace(tmp,dst)
        paths[image_id]=dst
        if verbose and (i+1)%250==0:print(f'Cache {policy}/{profile}: {i+1}/{len(frame)}',flush=True)
    return paths


def _build_model(seed,weights,freeze):
    torch,_,_,mobilenet_v3_small,Weights=_torch()
    torch.manual_seed(int(seed))
    try:
        pretrained=Weights.IMAGENET1K_V1 if weights=='imagenet' else None
        model=mobilenet_v3_small(weights=pretrained)
    except Exception as e:
        if weights=='imagenet':
            raise RuntimeError('Nao foi possivel obter os pesos ImageNet. Verifique a internet ou '
                               'disponibilize os pesos no cache do PyTorch. --pesos none so para teste de codigo.') from e
        raise
    if freeze:
        for p in model.features.parameters():p.requires_grad=False
    model.classifier[-1]=torch.nn.Linear(model.classifier[-1].in_features,1)
    return model


def _setup(seed,threads=2):
    torch,_,_,_,_=_torch()
    seed=int(seed)
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    torch.set_num_threads(max(1,int(threads)))
    if torch.cuda.is_available():torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic=True
    torch.backends.cudnn.benchmark=False
    try:torch.use_deterministic_algorithms(True,warn_only=True)
    except (AttributeError,RuntimeError):pass
    return torch.device('cuda' if torch.cuda.is_available() else 'cpu')


def _dataset(frame,paths,profile):
    torch,Dataset,_,_,_=_torch()
    mean=torch.tensor([.485,.456,.406],dtype=torch.float32).view(3,1,1)
    std=torch.tensor([.229,.224,.225],dtype=torch.float32).view(3,1,1)
    class DiagnosticDataset(Dataset):
        def __init__(self,records):self.records=records
        def __len__(self):return len(self.records)
        def __getitem__(self,index):
            r=self.records[index]
            # Decodifica BGR e converte para RGB em cada epoca.
            img=cv2.imread(str(paths[r['image_id']]),cv2.IMREAD_COLOR)
            if img is None:raise FileNotFoundError(paths[r['image_id']])
            img=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
            x=torch.from_numpy(np.ascontiguousarray(img.transpose(2,0,1))).float().div_(255)
            x=(x-mean)/std
            return x,torch.tensor([float(r[f'confirmed_{profile}'])],dtype=torch.float32),r['image_id'],r['patient_id']
    return DiagnosticDataset(frame.to_dict('records'))


def _evaluate(model,loader,device,loss_fn=None):
    torch,_,_,_,_=_torch()
    model.eval(); rows=[]; losses=[]
    with torch.no_grad():
        for images,y,ids,patients in loader:
            images=images.to(device);y=y.to(device)
            logits=model(images)
            if loss_fn is not None:losses.append(float(loss_fn(logits,y).item())*len(ids))
            scores=torch.sigmoid(logits).reshape(-1).cpu().numpy()
            for i,score in enumerate(scores):
                rows.append({'image_id':ids[i], 'patient_id':patients[i], 'truth':int(y[i].item()),
                             'score':float(score)})
    avg=float(sum(losses)/max(1,len(loader.dataset))) if losses else float('nan')
    return pd.DataFrame(rows),avg


def train_one(root,df,policy,profile,seed,study,cfg,manifest_fingerprint):
    """Treina independentemente um modelo por politica e doenca."""
    torch,_,DataLoader,_,_=_torch()
    device=_setup(seed,cfg.get('opencv_threads',2))
    labeled=df.dropna(subset=[f'confirmed_{profile}']).copy()
    counts=validate_training_counts(labeled,profile,int(study['min_train_each_class']),
                                    int(study['min_validation_test_each_class']))
    print(f'Treinando {profile}/{policy}/seed={seed} em {device}: '\
          f'{counts[["split","positives","negatives"]].to_dict("records")}',flush=True)
    paths=cache_images(root,labeled,policy,profile,study,cfg)
    loaders={}
    for split in ('train','validation','test'):
        sub=labeled[labeled.split==split]
        generator=torch.Generator().manual_seed(int(seed))
        loaders[split]=DataLoader(_dataset(sub,paths,profile),
             batch_size=int(study['batch_size']),shuffle=split=='train',num_workers=0,
             generator=generator,drop_last=False)
    model=_build_model(seed,study['pretrained'],study['freeze_backbone']).to(device)
    tr=labeled[labeled.split=='train']
    n_pos=int((tr[f'confirmed_{profile}']==1).sum());n_neg=int((tr[f'confirmed_{profile}']==0).sum())
    weight=torch.tensor([n_neg/n_pos],device=device,dtype=torch.float32)
    criterion=torch.nn.BCEWithLogitsLoss(pos_weight=weight)
    optimizer=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),
                                lr=float(study['learning_rate']),weight_decay=float(study['weight_decay']))
    best=float('inf');best_state=None;patience=0;history=[]
    for epoch in range(int(study['epochs'])):
        model.train()
        if study['freeze_backbone']:model.features.eval() # nao alterar running-statistics do backbone congelado
        running=0.0
        for x,y,_,_ in loaders['train']:
            x=x.to(device);y=y.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits=model(x)
            loss=criterion(logits,y)
            loss.backward();optimizer.step()
            running+=float(loss.item())*len(x)
        _,val_loss=_evaluate(model,loaders['validation'],device,criterion)
        train_loss=running/len(loaders['train'].dataset)
        history.append(dict(epoch=epoch+1,train_loss=train_loss,val_loss=val_loss))
        print(f'  epoca {epoch+1}: treino={train_loss:.4f} validacao={val_loss:.4f}',flush=True)
        if val_loss<best-1e-6:
            best=val_loss
            best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
            patience=0
        else:
            patience+=1
            if patience>=int(study['patience']):break
    if best_state is None:raise RuntimeError('Treinamento nao gerou estado valido.')
    model.load_state_dict(best_state)
    out=Path(root)/'results'/'diagnostic_study'/f'seed_{seed}'/profile/policy
    out.mkdir(parents=True,exist_ok=True)
    torch.save(best_state,out/'model_state.pt')
    pd.DataFrame(history).to_csv(out/'training_history.csv',index=False)
    records=[]
    for split in ('validation','test'):
        pred,_=_evaluate(model,loaders[split],device)
        pred['split']=split;pred['policy']=policy;pred['profile']=profile
        records.append(pred)
    predictions=pd.concat(records,ignore_index=True)
    predictions.to_csv(out/'predictions.csv',index=False)
    metadata={
        'profile':profile,'policy':policy,'seed':int(seed),'model':'MobileNetV3-Small',
        'pretrained':study['pretrained'],'freeze_backbone':study['freeze_backbone'],
        'input_size':study['input_size'],'manifest_sha256':manifest_fingerprint,
        'preprocess_sha256':cache_hash(cfg,study),
        'architecture': 'classifier final = 1 logit, sigmoid na inferencia',
        'input_normalization':'RGB [0,1] seguido por mean/std ImageNet',
        'device_train':str(device),'epochs_completed':len(history),
        'split_counts':counts.to_dict('records'),
        'caution':'Modelo de pesquisa. Nenhuma validacao clinica ou autorizacao de uso assistencial.'}
    (out/'model_metadata.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding='utf-8')
    del model
    if torch.cuda.is_available():torch.cuda.empty_cache()
    return predictions


def compare_saved_predictions(root,study,seeds=None):
    """Agrega resultados de treinos ja feitos, sem reestimar limiar no teste."""
    from .diagnostic_compare import evaluate_predictions
    from .architecture_compare import load_arch_config
    root=Path(root)
    cfg=load_arch_config(root)
    outputs=[]
    for seed in seeds if seeds is not None else study['seeds']:
        where=root/'results'/'diagnostic_study'/f'seed_{seed}'
        files=[where/profile/policy/'predictions.csv' for profile in study['profiles'] for policy in study['policies']]
        missing=[str(p) for p in files if not p.is_file()]
        if missing:raise FileNotFoundError('Faltam previsoes de treino: '+', '.join(missing[:4]))
        values=pd.concat([pd.read_csv(p,dtype={'image_id':str,'patient_id':str}) for p in files],ignore_index=True)
        values.to_csv(where/'all_predictions.csv',index=False)
        th,m,delta=evaluate_predictions(values,cfg)
        th.to_csv(where/'thresholds_validation.csv',index=False)
        m.to_csv(where/'diagnostic_metrics.csv',index=False)
        delta.to_csv(where/'paired_diagnostic_delta_ci.csv',index=False)
        m['seed']=int(seed)
        for col in ('sensitivity','f1','roc_auc'):
            if col not in m.columns:m[col]=float('nan')
        outputs.append(m)
        lines=['# Comparacao diagnostica com modelos treinados', '',
               f'Semente: {seed}', '',
               '**Atencao:** ainda nao e validacao clinica. Limiar escolhido na validacao.',
               'Mesmo paciente nao pode aparecer em divisões diferentes. Avalie vies de fonte e equipamento.',
               'Treinos independentes com parametros controlados. O desempenho embarcado deve ser medido no Pi 4.',
               '', '## Metricas', '',m.to_string(index=False),'',
               '## Diferencas pareadas (A menos B)', '',delta.to_string(index=False) if len(delta) else 'Nao estimadas.','']
        (where/'RELATORIO.md').write_text('\n'.join(lines),encoding='utf-8')
    combined=pd.concat(outputs,ignore_index=True)
    agg=(combined[combined.split=='test'].groupby(['profile','policy'],dropna=False)
         .agg(seeds=('seed','nunique'),mean_sensitivity=('sensitivity','mean'),
              mean_f1=('f1','mean'),mean_roc_auc=('roc_auc','mean'),
              min_sensitivity=('sensitivity','min'),max_sensitivity=('sensitivity','max')).reset_index())
    report_dir=root/'results'/'diagnostic_study'
    agg.to_csv(report_dir/'comparison_across_seeds.csv',index=False)
    return agg


def run_training(root,study,seeds_override=None,policies_override=None,profiles_override=None):
    from .architecture_compare import load_arch_config
    root=Path(root).resolve()
    study=copy.deepcopy(study)
    if seeds_override is not None:study['seeds']=list(seeds_override)
    if policies_override is not None:study['policies']=list(policies_override)
    if profiles_override is not None:study['profiles']=list(profiles_override)
    validate_study_config(study)
    cfg=load_arch_config(root)
    manifest_path=root/study['manifest']
    df=read_manifest(manifest_path,root)
    for profile in study['profiles']:
        validate_training_counts(df,profile,int(study['min_train_each_class']),
                                 int(study['min_validation_test_each_class']))
    fingerprint=file_fingerprint(manifest_path)
    for seed in study['seeds']:
        for profile in study['profiles']:
            for policy in study['policies']:
                train_one(root,df,policy,profile,seed,study,cfg,fingerprint)
    return compare_saved_predictions(root,study)
