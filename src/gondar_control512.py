"""Estudo de sensibilidade exploratorio: SOMENTE originais 512x512, 3 classes.

Nao substitui o estudo 4 classes, nao inclui DMRI, nao produz validacao clinica.
O teste anterior ja foi visto; todo resultado deste estudo e exploratorio.
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd

from .gondar_multiclass import load_settings, audit, select_pilot, sha256_file, metrics, compare_predictions
from .gondar_multiclass_train import (_torch_libs, _setup, make_dataset, _infer,
                                       _configure_dataset_class_names, preprocess_fingerprint,
                                       save_comparison_plots)

CLASSES=['normal','dr','glaucoma']
POLICIES=['GEOMETRY','COMMON','HYBRID','ALWAYS3']


def study_settings(root):
    base=load_settings(root)
    specific=json.loads((Path(root)/'config/gondar_resolucao_512.json').read_text(encoding='utf8'))
    if specific['source_resolution']!='512x512' or specific['class_names']!=CLASSES:
        raise ValueError('Controle 512x512 permite exclusivamente normal, dr e glaucoma.')
    if set(specific['policies'])-set(POLICIES) or not specific['policies']:
        raise ValueError('Politica nao suportada.')
    settings={**base,**specific}
    if set(settings['view_order'])!={'dr','glaucoma','amd'}:
        raise ValueError('Ordem de vistas alterada.')
    if settings['input_size']!=224:
        print('ATENCAO: mudar tamanho do tensor exige novo estudo.',flush=True)
    return base,settings


def filtered_frame(root,base):
    frame,counts,groups,_=audit(root,base,check_files=False)
    before=len(frame)
    frame=frame[(frame.width==512)&(frame.height==512)&frame.source_class.isin(CLASSES)].copy()
    if frame.source_class.nunique()!=3 or frame.empty:raise ValueError('Subconjunto 512 incompleto.')
    if frame.groupby(['split','source_class']).size().min()<10:
        raise ValueError('Poucas imagens de alguma classe e particao.')
    # Conforme config original, normal=0, dr=1, glaucoma=2.
    frame['label']=frame.source_class.map({s:i for i,s in enumerate(CLASSES)}).astype(int)
    frame['resolution']='512x512'
    if frame.groupby('group_id').split.nunique().gt(1).any():raise ValueError('Grupo em diferentes particoes.')
    return frame, before


def three_class_model(seed, settings):
    torch,mobilenet_v3_small,Weights=_torch_libs()
    torch.manual_seed(int(seed))
    try:
        wt=Weights.IMAGENET1K_V1 if settings['pretrained']=='imagenet' else None
        backbone=mobilenet_v3_small(weights=wt)
    except Exception as exc:
        raise RuntimeError('Falha ao carregar MobileNetV3-Small. Confira pesos PyTorch.') from exc
    backbone.classifier[-1]=torch.nn.Linear(backbone.classifier[-1].in_features,3)
    if settings['freeze_backbone']:
        for p in backbone.features.parameters():p.requires_grad=False
    class ThreeViewNet(torch.nn.Module):
        def __init__(self,net):super().__init__();self.net=net
        def forward(self,x):
            if x.ndim!=5 or x.shape[1:3]!=(3,3):raise ValueError('Esperado B,3 vistas,3 cores,H,W.')
            batch=x.shape[0]
            return self.net(x.reshape(batch*3,*x.shape[2:])).reshape(batch,3,3).mean(1)
    return ThreeViewNet(backbone)


def _hash_config(root,settings,cfg,frame):
    base_hash=preprocess_fingerprint(root,cfg,settings)
    digest=hashlib.sha256()
    digest.update(json.dumps(settings,sort_keys=True).encode())
    digest.update(str(base_hash).encode())
    digest.update((Path(root)/'src/gondar_control512.py').read_bytes())
    digest.update(frame[['image_id','label','split']].sort_values('image_id').to_csv(index=False).encode())
    return digest.hexdigest()


def train_one(root,frame,settings,cfg,policy,seed,out,pilot=False,overwrite=False):
    torch,_,_=_torch_libs()
    folder=out/f'seed_{seed}'/policy
    pred_path=folder/'predictions.csv';meta_path=folder/'model_metadata.json'
    signature=_hash_config(root,settings,cfg,frame)
    if pred_path.exists() and meta_path.exists() and not overwrite:
        meta=json.loads(meta_path.read_text(encoding='utf-8'))
        if meta.get('signature')!=signature:raise ValueError(f'Configuracoes mudaram para {folder}; revise antes de sobrescrever.')
        print('Reutilizando',policy,'semente',seed,flush=True)
        return pd.read_csv(pred_path,dtype={'image_id':str,'group_id':str})
    device=_setup(seed,settings)
    model=three_class_model(seed,settings).to(device)
    criterion=None
    loaders={}
    from .gondar_multiclass_train import make_dataset
    cache_ns='controlled_512_'+signature[:16]
    for split in ('train','validation','test'):
        subset=frame[frame.split==split]
        ds=_configure_dataset_class_names(make_dataset(root,subset,policy,settings,cfg,cache_ns),CLASSES)
        loaders[split]=torch.utils.data.DataLoader(ds,batch_size=int(settings['batch_size']),
            shuffle=split=='train',num_workers=int(settings['num_workers']),
            pin_memory=device.type=='cuda',drop_last=False,
            generator=torch.Generator().manual_seed(int(seed)))
    train=frame[frame.split=='train']
    counts=np.bincount(train.label.astype(int),minlength=3)
    weights=torch.tensor(counts.sum()/(3*counts),dtype=torch.float32,device=device)
    criterion=torch.nn.CrossEntropyLoss(weight=weights)
    optimizer=torch.optim.AdamW((x for x in model.parameters() if x.requires_grad),
         lr=float(settings['learning_rate']),weight_decay=float(settings['weight_decay']))
    if settings.get('selection_metric') != 'validation_macro_f1':
        raise ValueError('O criterio principal deste estudo deve ser macro F1 na validacao.')
    best_f1=float('-inf');best_val_loss=float('inf');best_weights=None;loss_weights=None;bad=0;history=[]
    print(f'INICIO 512x512 {policy} seed={seed} dispositivo={device} classes={CLASSES}',flush=True)
    for epoch in range(1,int(settings['epochs'])+1):
        t=perf_counter();model.train()
        if settings['freeze_backbone']:model.net.features.eval()
        running=0.0
        for x,y,_,_ in loaders['train']:
            x=x.to(device);y=y.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss=criterion(model(x),y);loss.backward();optimizer.step()
            running+=loss.item()*len(y)
        val,vloss=_infer(model,loaders['validation'],device,criterion)
        met,_,_=metrics(val.truth.to_numpy(int),val[[f'score_{c}' for c in CLASSES]].to_numpy(float),CLASSES)
        history.append(dict(epoch=epoch,train_loss=running/len(train),validation_loss=vloss,
                            validation_macro_f1=met['macro_f1'],elapsed_s=perf_counter()-t))
        print(f'  epoca {epoch}: val_loss={vloss:.4f} F1={met["macro_f1"]:.4f}',flush=True)
        if vloss<best_val_loss-1e-6:
            best_val_loss=vloss
            loss_weights={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
        if met['macro_f1']>best_f1+1e-6:
            best_f1=met['macro_f1']
            best_weights={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
            bad=0
        else:
            bad+=1
            if bad>=int(settings['patience']):break
    if best_weights is None:raise RuntimeError('Nenhum checkpoint valido.')
    model.load_state_dict(best_weights)
    folder.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(history).to_csv(folder/'training_history.csv',index=False)
    torch.save(best_weights,folder/'model_state.pt')
    if loss_weights is not None:torch.save(loss_weights,folder/'model_by_lowest_validation_loss.pt')
    predictions=[]
    for split in ('validation','test'):
        p,_=_infer(model,loaders[split],device)
        p['split']=split;p['seed']=int(seed);p['policy']=policy
        predictions.append(p)
    full=pd.concat(predictions,ignore_index=True)
    full.to_csv(pred_path,index=False)
    metadata=dict(signature=signature,source_resolution='512x512',class_names=CLASSES,seed=seed,
         policy=policy,device=str(device),epochs=len(history),split_sha256=sha256_file(root/settings['split_manifest']),
         model='MobileNetV3-Small 3 classes, tres vistas, logits medios',
         selected_on='highest validation_macro_f1',secondary_checkpoint='lowest validation_loss',
         pretrained=settings['pretrained'],
         warning='Nao ha DMRI nesta amostra; o teste anterior ja foi consultado; estudo EXPLORATORIO.')
    meta_path.write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding='utf-8')
    del model
    if device.type=='cuda':torch.cuda.empty_cache()
    return full


def _short_pilot(frame,settings):
    # Reutiliza o sorteio do piloto dos dados originais, com as 3 classes deste estudo.
    return select_pilot(frame,settings)


def run(root,pilot=False,seeds=None,policies=None,epochs=None,weights=None,overwrite=False,audit_only=False):
    root=Path(root).resolve();base,settings=study_settings(root)
    frame,n_orig=filtered_frame(root,base)
    counts=frame.groupby(['split','source_class']).size().unstack(fill_value=0).reindex(columns=CLASSES)
    if audit_only:
        print('Amostra exploratoria 512x512, tres classes; NAO contem DMRI.')
        print('Imagens originais antes:',n_orig,'depois:',len(frame));print(counts.to_string());return counts
    settings=settings.copy()
    if epochs is not None:settings['epochs']=epochs
    if weights is not None:settings['pretrained']=weights
    if settings['pretrained'] not in ('imagenet','none'):raise ValueError('pesos devem ser imagenet ou none')
    chosen_policies=policies or settings['policies'];chosen_seeds=seeds or settings['training_seeds']
    if set(chosen_policies)-set(settings['policies']) or len(chosen_policies)<2:raise ValueError('Escolha pelo menos duas politicas validas.')
    if len(set(chosen_seeds))!=len(chosen_seeds):raise ValueError('Sementes repetidas.')
    if pilot:frame=_short_pilot(frame,settings)
    from .architecture_compare import load_arch_config
    arch_cfg=load_arch_config(root)
    out=root/settings['output_root']
    if pilot:out=out/'pilot'
    out.mkdir(parents=True,exist_ok=True)
    counts.to_csv(out/'dataset_counts_completo.csv')
    if pilot:frame.groupby(['split','source_class']).size().unstack(fill_value=0).to_csv(out/'dataset_counts_piloto.csv')
    preds=[]
    for seed in chosen_seeds:
        for policy in chosen_policies:
            preds.append(train_one(root,frame,settings,arch_cfg,policy,int(seed),out,pilot=pilot,overwrite=overwrite))
    combined=pd.concat(preds,ignore_index=True)
    overall,per_class,confusion,paired=compare_predictions(combined,settings)
    for filename,df in [('all_predictions.csv',combined),('metrics_overall.csv',overall),
                        ('metrics_per_class.csv',per_class),('confusion_matrices.csv',confusion),
                        ('paired_delta_bootstrap.csv',paired)]:
        df.to_csv(out/filename,index=False)
    save_comparison_plots(confusion,CLASSES,out)
    text=['# Sensibilidade com resolucao original controlada: 512x512', '',
          'Este estudo nao contem imagens DMRI e NAO mede acuracia clinica.',
          'O estudo de 4 classes ja utilizou o mesmo teste: os resultados sao exploratorios.',
          'Imagens originais sao todas 512x512, mas fontes/cameras/cores ainda podem ser confundidores.',
          'Divisoes herdadas do Gondar. Grupos por nome-base nao equivalem a IDs de pacientes.',
          f'Imagens no experimento: {len(frame)}. Imagens no Gondar anterior: {n_orig}.',
          '', '## Contagens','',frame.groupby(['split','source_class']).size().to_string(),
          '', '## Metricas','',overall.to_string(index=False),
          '', '## Diferencas pareadas','',paired.to_string(index=False),
          '', 'Nao compare o F1 de 3 classes diretamente ao de 4 classes.']
    (out/'RELATORIO.md').write_text('\n'.join(text),encoding='utf-8')
    print('Resultados exploratorios:',out,flush=True)
    return out
