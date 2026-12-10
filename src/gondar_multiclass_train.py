"""Exploratory 4-class, 3-view MobileNetV3-Small comparison for Gondar.

Labels from folder source are used ONLY as four-class targets, not to select
preprocessing or to infer other diseases. All policies see identical splits.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import random
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

from .gondar_multiclass import (audit, read_split, resolution_baseline, select_pilot,
    sha256_file, metrics, compare_predictions)


def _torch_libs():
    try:
        import torch
        from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
    except (ImportError, RuntimeError) as exc:
        raise RuntimeError("PyTorch e torchvision nao estao disponiveis ou sao incompativeis. "
                           "Use a .venv do Python 3.11/3.12 e instale requirements-diagnostico.txt") from exc
    return torch, mobilenet_v3_small, MobileNet_V3_Small_Weights


def preprocess_fingerprint(root, cfg, settings):
    h=hashlib.sha256(json.dumps({'exp':cfg,'size':settings['input_size'],'order':settings['view_order']},
                                sort_keys=True).encode())
    for p in ('src/architecture_compare.py','src/adaptive.py','src/preprocessing.py','src/quality.py',
              'src/gondar_multiclass_train.py'):
        path=Path(root)/p
        if not path.exists():
            raise FileNotFoundError("A atualizacao de arquiteturas deve estar instalada: "+str(path))
        h.update(path.read_bytes())
    return h.hexdigest()[:16]


def render_views(root, row, policy, settings, cfg):
    """Applies each policy ONCE and produces three views WITHOUT reading the label."""
    from .data import read_rgb
    from .architecture_compare import evaluate_policy
    image=read_rgb(Path(root)/row['path'])
    _, outputs, _, _ = evaluate_policy(image, cfg, policy)
    mapped={entry['profile']: entry['image'] for entry in outputs}
    if set(mapped) != set(settings['view_order']):
        raise ValueError("Politica nao retornou os tres perfis.")
    size=int(settings['input_size'])
    prepared=[]
    for profile in settings['view_order']:
        img=mapped[profile]
        interp=cv2.INTER_AREA if max(img.shape[:2])>size else cv2.INTER_LINEAR
        img=cv2.resize(img,(size,size),interpolation=interp)
        if img.shape!=(size,size,3) or img.dtype!=np.uint8:
            raise ValueError("Formato de imagem inesperado.")
        prepared.append(img)
    return np.ascontiguousarray(np.stack(prepared,axis=0))


def make_dataset(root, dataframe, policy, settings, cfg, cache_namespace):
    torch,_,_=_torch_libs()
    cache=Path(root)/'data/processed/gondar_multiclass'/cache_namespace/policy
    if settings['cache_mode']=='disk': cache.mkdir(parents=True,exist_ok=True)
    mean=torch.tensor([0.485,0.456,0.406],dtype=torch.float32).view(1,3,1,1)
    std=torch.tensor([0.229,0.224,0.225],dtype=torch.float32).view(1,3,1,1)
    records=dataframe.to_dict('records')
    class StudyDataset(torch.utils.data.Dataset):
        def __len__(self):return len(records)
        def __getitem__(self,index):
            row=records[index]
            if settings['cache_mode']=='disk':
                cached=cache/(row['sha256']+'.npz')
                if cached.is_file():
                    with np.load(cached, allow_pickle=False) as blob:
                        views=blob['views']
                else:
                    views=render_views(root,row,policy,settings,cfg)
                    temp=cached.with_suffix('.tmp')
                    try:
                        with open(temp,'wb') as f:np.savez_compressed(f,views=views)
                        os.replace(temp,cached)
                    finally:
                        if temp.exists():temp.unlink()
            else:
                views=render_views(root,row,policy,settings,cfg)
            x=torch.from_numpy(np.ascontiguousarray(views.transpose(0,3,1,2))).float().div_(255.0)
            x=(x-mean)/std
            return x,torch.tensor(int(row['label']),dtype=torch.long),str(row['image_id']),str(row['group_id'])
    return StudyDataset()


def _setup(seed,settings):
    torch,_,_=_torch_libs()
    random.seed(int(seed));np.random.seed(int(seed));torch.manual_seed(int(seed))
    torch.set_num_threads(max(1,int(settings['torch_threads'])))
    if torch.cuda.is_available():torch.cuda.manual_seed_all(int(seed))
    try:
        torch.backends.cudnn.deterministic=True
        torch.backends.cudnn.benchmark=False
        torch.use_deterministic_algorithms(True,warn_only=True)
    except (RuntimeError,AttributeError):pass
    return torch.device('cuda' if torch.cuda.is_available() else 'cpu')


def create_model(seed,settings):
    torch,mobilenet_v3_small,Weights=_torch_libs()
    torch.manual_seed(int(seed))
    weight_choice=settings['pretrained']
    if weight_choice not in ('imagenet','none'):
        raise ValueError("pretrained deve ser imagenet ou none.")
    try:
        weights=Weights.IMAGENET1K_V1 if weight_choice=='imagenet' else None
        backbone=mobilenet_v3_small(weights=weights)
    except Exception as exc:
        if weight_choice=='imagenet':
            raise RuntimeError("Nao foi possivel carregar pesos ImageNet. "
                               "Verifique a conexao no PC ou o cache do PyTorch. "
                               "--pesos none e apenas para verificacao tecnica.") from exc
        raise
    backbone.classifier[-1]=torch.nn.Linear(backbone.classifier[-1].in_features,4)
    if settings['freeze_backbone']:
        for p in backbone.features.parameters():p.requires_grad=False
    class ThreeViewCNN(torch.nn.Module):
        def __init__(self,net):
            super().__init__();self.net=net
        def forward(self,x):
            if x.ndim!=5 or x.shape[1]!=3 or x.shape[2]!=3:
                raise ValueError("Esperado B x 3 perfis x 3 cores x H x W")
            batch=x.shape[0]
            # Same backbone and same trainable parameter count across policies.
            logits=self.net(x.reshape(batch*3,*x.shape[2:]))
            return logits.reshape(batch,3,4).mean(dim=1)
    return ThreeViewCNN(backbone)


def _infer(model, loader, device, criterion=None):
    torch,_,_=_torch_libs()
    model.eval();rows=[];weighted_loss=0.0
    with torch.no_grad():
        for x,y,ids,groups in loader:
            x=x.to(device);y=y.to(device)
            logits=model(x)
            if criterion is not None:weighted_loss+=float(criterion(logits,y).item())*len(y)
            probabilities=torch.softmax(logits,dim=1).detach().cpu().numpy()
            for i,prob in enumerate(probabilities):
                row=dict(image_id=str(ids[i]),group_id=str(groups[i]),truth=int(y[i].item()))
                for j,cls in enumerate(loader.dataset.settings_class_names):
                    row['score_'+cls]=float(prob[j])
                rows.append(row)
    return pd.DataFrame(rows),float(weighted_loss/len(loader.dataset))


def _configure_dataset_class_names(dataset, names):
    # Attach public four-class column order for evaluation; not passed into preprocessing.
    dataset.settings_class_names=list(names)
    return dataset


def train_policy(root, frame, settings, cfg, policy, seed, results_root, namespace, overwrite=False):
    torch,_,_=_torch_libs()
    out=results_root/f'seed_{seed}'/policy
    predictions_file=out/'predictions.csv'
    meta_file=out/'model_metadata.json'
    expected_hash=sha256_file(Path(root)/settings['split_manifest'])
    expected_training_hash=hashlib.sha256(json.dumps(
        {'settings':settings, 'subset':frame[['image_id','split','label']].sort_values('image_id').to_dict('records')},
        sort_keys=True).encode()).hexdigest()
    if predictions_file.is_file() and meta_file.is_file() and not overwrite:
        meta=json.loads(meta_file.read_text(encoding='utf8'))
        if (meta.get('split_sha256')!=expected_hash or meta.get('preprocess_fingerprint')!=namespace
            or meta.get('config_sha256')!=sha256_file(Path(root)/'config/gondar_multiclass.json')
            or meta.get('training_signature')!=expected_training_hash):
            raise ValueError(f'Experimento salvo com outros parametros: {out}. Use outra pasta ou --sobrescrever.')
        print(f'Reutilizando previsoes completas {policy}/seed={seed}',flush=True)
        return pd.read_csv(predictions_file,dtype={'image_id':str,'group_id':str})
    device=_setup(seed,settings)
    model=create_model(seed,settings).to(device)
    train=frame[frame.split=='train']
    validation=frame[frame.split=='validation']
    loaders={}
    for split, data in (('train',train),('validation',validation),('test',frame[frame.split=='test'])):
        dataset=_configure_dataset_class_names(make_dataset(root,data,policy,settings,cfg,namespace),settings['class_names'])
        generator=torch.Generator().manual_seed(int(seed))
        loaders[split]=torch.utils.data.DataLoader(dataset,batch_size=int(settings['batch_size']),
            shuffle=(split=='train'),num_workers=int(settings['num_workers']),generator=generator,
            pin_memory=bool(torch.cuda.is_available()),drop_last=False)
    counts=np.bincount(train.label.to_numpy(int),minlength=4)
    if np.any(counts==0):raise ValueError('Classe ausente no treino.')
    # Balanced cross entropy; all policies use exactly the same class weights.
    weights=(counts.sum()/(4*counts)).astype('float32')
    criterion=torch.nn.CrossEntropyLoss(weight=torch.tensor(weights,dtype=torch.float32,device=device))
    optimizer=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),
             lr=float(settings['learning_rate']),weight_decay=float(settings['weight_decay']))
    best=float('inf');best_weights=None;bad_epochs=0;history=[]
    print(f'INICIO {policy} seed={seed}, {len(train)} imagens de treino, GPU={device}, 3 vistas por imagem',flush=True)
    for epoch in range(1,int(settings['epochs'])+1):
        t0=perf_counter();model.train()
        if settings['freeze_backbone']:model.net.features.eval()
        loss_sum=0.0
        for x,y,_,_ in loaders['train']:
            x=x.to(device);y=y.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss=criterion(model(x),y)
            loss.backward();optimizer.step()
            loss_sum+=float(loss.item())*len(y)
        valpred,val_loss=_infer(model,loaders['validation'],device,criterion)
        scores=valpred[["score_"+c for c in settings['class_names']]].to_numpy()
        val_metrics,_,_=metrics(valpred.truth,scores,settings['class_names'])
        hist=dict(epoch=epoch,train_loss=loss_sum/len(train),validation_loss=val_loss,
                  validation_macro_f1=val_metrics['macro_f1'],elapsed_s=perf_counter()-t0)
        history.append(hist)
        print(f'  epoca {epoch}: treino={hist["train_loss"]:.4f}, '
              f'val_loss={val_loss:.4f}, val_macro_F1={hist["validation_macro_f1"]:.4f}',flush=True)
        if val_loss<best-1e-6:
            best=val_loss;best_weights={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
            bad_epochs=0
        else:
            bad_epochs+=1
            if bad_epochs>=int(settings['patience']):break
    if best_weights is None:raise RuntimeError('Treinamento sem modelo selecionado.')
    model.load_state_dict(best_weights)
    out.mkdir(parents=True,exist_ok=True)
    torch.save(best_weights,out/'model_state.pt')
    pd.DataFrame(history).to_csv(out/'training_history.csv',index=False)
    parts=[]
    for split in ('validation','test'):
        pred,_=_infer(model,loaders[split],device)
        pred['split']=split;pred['seed']=int(seed);pred['policy']=policy
        parts.append(pred)
    predictions=pd.concat(parts,ignore_index=True)
    predictions.to_csv(predictions_file,index=False)
    meta=dict(model='MobileNetV3-Small 4-class, shared backbone, mean logit fusion over three views',
              seed=int(seed),policy=policy,model_input='[B,3,3,H,W]',
              class_names=settings['class_names'],view_order=settings['view_order'],
              pretrained=settings['pretrained'],freeze_backbone=settings['freeze_backbone'],
              training_device=str(device),training_epochs=len(history),
              validation_selection='lowest validation cross entropy; test never used for selection',
              split_sha256=expected_hash,config_sha256=sha256_file(Path(root)/'config/gondar_multiclass.json'),
              preprocess_fingerprint=namespace,training_signature=expected_training_hash,
              warning='Classe de pasta, NAO diagnostico independente. Grupos nao sao pacientes.',
              cache_mode=settings['cache_mode'])
    meta_file.write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf8')
    del model
    if torch.cuda.is_available():torch.cuda.empty_cache()
    return predictions


def save_comparison_plots(matrices, classes, output):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return
    for (seed,policy), data in matrices[matrices.split=='test'].groupby(['seed','policy']):
        matrix=(data.pivot(index='truth',columns='predicted',values='n')
                .reindex(index=classes,columns=classes).fillna(0).to_numpy(int))
        fig,ax=plt.subplots(figsize=(6,5))
        ax.imshow(matrix, cmap='Blues')
        ax.set_xticks(range(4),classes,rotation=30,ha='right')
        ax.set_yticks(range(4),classes)
        ax.set_xlabel('Classe predita');ax.set_ylabel('Classe de origem')
        ax.set_title(f'Confusao exploratoria: {policy}, seed={seed}')
        for (i,j),value in np.ndenumerate(matrix):
            ax.text(j,i,str(value),va='center',ha='center')
        fig.tight_layout()
        fig.savefig(output/f'confusao_{policy}_seed_{seed}.png',dpi=130)
        plt.close(fig)


def run(root, settings, pilot=False, policy_selection=None, seed_selection=None, epochs=None,
        weights=None, overwrite=False):
    from .architecture_compare import load_arch_config
    root=Path(root).resolve()
    frame,_,_,_=audit(root,settings,check_files=True)
    if pilot:
        frame=select_pilot(frame,settings)
    settings=dict(settings)
    if epochs is not None:settings['epochs']=epochs
    if weights is not None:settings['pretrained']=weights
    policies=policy_selection or settings['policies']
    seeds=seed_selection or settings['training_seeds']
    if not policies or set(policies)-set(settings['policies']):
        raise ValueError('Politicas invalidas')
    if len(set(seeds))!=len(seeds):raise ValueError('Sementes repetidas')
    if int(settings['epochs'])<1:raise ValueError('epochs precisa ser positivo')
    if pilot and not settings['pretrained']=='imagenet':
        print('AVISO: pesos aleatorios no piloto. Nao tire conclusoes de desempenho.',flush=True)
    if settings['pretrained']=='none':
        print('AVISO: SEM PRETREINAMENTO. Resultados apenas experimentais.',flush=True)
    cfg=load_arch_config(root)
    namespace=preprocess_fingerprint(root,cfg,settings)
    output=root/settings['output_root']
    if pilot:output=output/'pilot'
    output.mkdir(parents=True,exist_ok=True)
    counts=frame.groupby(['split','source_class']).size().unstack(fill_value=0).reindex(columns=settings['class_names'])
    counts.to_csv(output/'dataset_counts.csv')
    resolution_baseline(frame,settings['class_names']).to_csv(output/'resolution_baseline.csv',index=False)
    # Separate the actual image-independent class-only baseline.
    all_pred=[]
    for seed in seeds:
        for policy in policies:
            all_pred.append(train_policy(root,frame,settings,cfg,policy,int(seed),output,namespace,overwrite=overwrite))
    predictions=pd.concat(all_pred,ignore_index=True)
    if len(policies)<2:
        raise ValueError('Compare pelo menos duas politicas para o estudo pareado.')
    results,per_class,matrices,deltas=compare_predictions(predictions,settings)
    predictions.to_csv(output/'all_predictions.csv',index=False)
    results.to_csv(output/'metrics_overall.csv',index=False)
    per_class.to_csv(output/'metrics_per_class.csv',index=False)
    matrices.to_csv(output/'confusion_matrices.csv',index=False)
    deltas.to_csv(output/'paired_delta_bootstrap.csv',index=False)
    save_comparison_plots(matrices,settings['class_names'],output)
    note=['# Gondar: estudo EXPLORATORIO de quatro classes','',
          'Estudo de classificacao de pastas normal, dr, glaucoma, amd. Nao e triagem diagnostica validada.',
          'Os rotulos vieram do manifesto da base, nao de uma avaliacao clinica independente.',
          'Os agrupamentos usam o nome-base dos arquivos, NAO IDs de pacientes.',
          'Possiveis duplicatas visuais e vieses de resolucao permanecem. Validacao externa ainda necessaria.',
          'HYBRID e ALWAYS3 foram testados com um unico backbone compartilhado entre as tres vistas.',
          'A tarefa nao equivale a tres modelos binarios independentes para RD, glaucoma e DMRI.',
          'Os tempos de treinamento e inferencia deste estudo NAO sao tempos no Raspberry Pi 4.',
          'A selecao do melhor estado ocorreu APENAS na validacao.',
          '', '## Contagens por classe/particao','',counts.to_string(),'',
          '## Linha de base baseada somente na resolucao','',
          resolution_baseline(frame,settings['class_names']).to_string(index=False),'',
          '## Metricas','',results.to_string(index=False),'',
          '## Diferencas pareadas no teste, A menos B','',
          deltas.to_string(index=False) if not deltas.empty else 'Nenhuma', '',
          '## Decisao','',
          'Nao declare vencedor clinico. Compare primeiro macro F1, recall por classe, IC95 e confundimento de resolucao.']
    (output/'RELATORIO.md').write_text('\n'.join(note),encoding='utf8')
    print('Relatorios: '+str(output),flush=True)
    return output
