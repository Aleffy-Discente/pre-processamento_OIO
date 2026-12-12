"""Testes das auditorias e do modelo de 3 classes. Nada aqui mede acuracia clinica."""
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from src.gondar_followup import resolution_tables, resolution_predictor, predictions_tables, hash_candidates
from src.retina_external_audit import validate_external_manifest


def _frame():
    names=['normal','dr','glaucoma','amd']
    rows=[]
    for split in ('train','validation','test'):
        for i,c in enumerate(names):
            rows.append(dict(split=split,source_class=c,group_id=f'{split}-{c}',
                 image_id=f'{split}-{c}',path=f'{split}-{c}.png',
                 width=512 if c!='amd' else 300,height=512 if c!='amd' else 300,
                 resolution='512x512' if c!='amd' else '300x300'))
    return pd.DataFrame(rows)


def test_resolution_is_not_independent_label():
    f=_frame(); _, table=resolution_tables(f)
    assert table[table.resolution=='300x300']['class_count'].iloc[0]==1
    details,perclass=resolution_predictor(f)
    assert len(details)==8
    assert set(perclass.source_class)=={'normal','dr','glaucoma','amd'}


def test_predictions_same_original_ids():
    f=_frame();rows=[]
    for method in ('COMMON','HYBRID','ALWAYS3'):
        for item in f[f.split!='train'].itertuples(index=False):
            j=['normal','dr','glaucoma','amd'].index(item.source_class)
            score=[0.01]*4;score[j]=0.97
            rec=dict(image_id=item.image_id,truth=j,split=item.split,seed=42,policy=method)
            rec.update({f'score_{c}':score[k] for k,c in enumerate(['normal','dr','glaucoma','amd'])})
            rows.append(rec)
    sub,tot,control,seeds=predictions_tables(f,pd.DataFrame(rows))
    assert (control.n==3).all()
    assert (control.accuracy==1).all()
    assert not seeds[(seeds.seed==43)&(seeds.policy=='HYBRID')].complete.iloc[0]


def test_false_label_cannot_pass():
    f=_frame();f=f[f.split=='test']
    records=[]
    for item in f.itertuples(index=False):
        x=dict(image_id=item.image_id,truth=2,split='test',seed=42,policy='COMMON')
        x.update({'score_'+c:0.25 for c in ('normal','dr','glaucoma','amd')});records.append(x)
    with pytest.raises(ValueError,match='Rotulo'):
        predictions_tables(f,pd.DataFrame(records))


def test_visual_audit_flags_compressed_duplicate(tmp_path):
    cv2=pytest.importorskip('cv2')
    rng=np.random.default_rng(17)
    sample=rng.integers(0,255,(256,256,3),dtype=np.uint8)
    assert cv2.imwrite(str(tmp_path/'a.png'),sample)
    assert cv2.imwrite(str(tmp_path/'b.png'),sample)
    assert cv2.imwrite(str(tmp_path/'c.jpg'),np.roll(sample,50,axis=1))
    f=pd.DataFrame([dict(image_id=x,path=p,source_class='normal',split=s) for x,p,s in
        [('a','a.png','train'),('b','b.png','test'),('c','c.jpg','train')]])
    out=tmp_path/'results';out.mkdir()
    summary=hash_candidates(f,tmp_path,out)
    assert summary['candidate_pairs_total']>=1
    d=pd.read_csv(out/'candidatos_duplicatas.csv')
    assert ((d.image_id_a=='a')&(d.image_id_b=='b')&(d.cross_split==1)).any()
    assert d.decisao.isna().all()


def test_external_unknown_is_not_negative(tmp_path):
    path=tmp_path/'labels.csv'
    rows=[dict(dataset='testdata',image_id='a',path='a.jpg',patient_id='p1',split='train',
          dr='1',glaucoma='',amd='0',annotation_source='specialist'),
          dict(dataset='testdata',image_id='b',path='b.jpg',patient_id='p2',split='test',
          dr='0',glaucoma='1',amd='',annotation_source='specialist')]
    pd.DataFrame(rows).to_csv(path,index=False)
    f,c,w=validate_external_manifest(path,tmp_path)
    assert c[(c.disease=='glaucoma')&(c.split=='train')].unknown.iloc[0]==1
    assert c[(c.disease=='glaucoma')&(c.split=='train')].negatives.iloc[0]==0
    rows[1]['patient_id']='p1';pd.DataFrame(rows).to_csv(path,index=False)
    with pytest.raises(ValueError,match='Paciente'):
        validate_external_manifest(path,tmp_path)


def test_three_class_model_shape_and_backward():
    torch=pytest.importorskip('torch')
    from src.gondar_control512 import three_class_model
    torch.set_num_threads(1)
    model=three_class_model(17,{'pretrained':'none','freeze_backbone':False})
    model.train()
    y=model(torch.randn(2,3,3,32,32))
    assert y.shape==(2,3)
    y.sum().backward()
    assert model.net.classifier[-1].weight.grad is not None


def test_training_one_epoch_with_synthetic_views(tmp_path, monkeypatch):
    """Smoke test real do loop de treino, sem usar imagens ou rótulos de pacientes."""
    torch=pytest.importorskip('torch')
    import src.gondar_control512 as m
    import src.gondar_multiclass_train as original
    torch.set_num_threads(1)
    rel='splits.csv'
    pd.DataFrame({'test':[1]}).to_csv(tmp_path/rel,index=False)
    rows=[]
    for split,count in [('train',2),('validation',1),('test',1)]:
        for label,c in enumerate(['normal','dr','glaucoma']):
            for i in range(count):
                uid=f'{split}_{c}_{i}'
                rows.append(dict(image_id=uid,group_id=uid,path=f'{uid}.png',label=label,
                                 split=split,sha256=f'{len(rows)+1:064x}'))
    frame=pd.DataFrame(rows)
    settings=dict(class_names=['normal','dr','glaucoma'],view_order=['dr','glaucoma','amd'],
        split_manifest=rel,cache_mode='none',input_size=32,batch_size=2,num_workers=0,
        torch_threads=1,pretrained='none',freeze_backbone=False,learning_rate=1e-4,
        weight_decay=1e-4,epochs=1,patience=1,selection_metric='validation_macro_f1')
    monkeypatch.setattr(m,'_hash_config',lambda *args:'fixture-signature')
    def make_fake_dataset(root,df,policy,settings,cfg,namespace):
        records=df.to_dict('records')
        class Fake(torch.utils.data.Dataset):
            def __len__(self):return len(records)
            def __getitem__(self,i):
                row=records[i];g=torch.Generator().manual_seed(i+int(row['label'])*10)
                x=torch.randn(3,3,32,32,generator=g)
                return x,torch.tensor(int(row['label'])),row['image_id'],row['group_id']
        return Fake()
    monkeypatch.setattr(original,'make_dataset',make_fake_dataset)
    pred=m.train_one(tmp_path,frame,settings,{},'COMMON',42,tmp_path/'output')
    assert len(pred)==6
    assert set(pred.split)=={'validation','test'}
    assert all(x in pred.columns for x in ['score_normal','score_dr','score_glaucoma'])
    assert (tmp_path/'output/seed_42/COMMON/model_metadata.json').is_file()


def test_comparador_aceita_tres_classes():
    from src.gondar_multiclass import compare_predictions
    rows=[]
    for seed in [42]:
        for split in ['validation','test']:
            for policy in ('GEOMETRY','ALWAYS3'):
                for label,c in enumerate(['normal','dr','glaucoma']):
                    for i in range(2):
                        rec=dict(seed=seed,split=split,policy=policy,truth=label,
                                 image_id=f'{split}_{c}_{i}',group_id=f'{split}_{c}_{i}')
                        prob=[0.05,0.05,0.05];prob[label]=0.9
                        rec.update({f'score_{v}':prob[k] for k,v in enumerate(['normal','dr','glaucoma'])})
                        rows.append(rec)
    settings=dict(class_names=['normal','dr','glaucoma'],policies=['GEOMETRY','ALWAYS3'],
                  bootstrap_repeats=12,bootstrap_seed=17)
    overall,per_class,confusion,paired=compare_predictions(pd.DataFrame(rows),settings)
    assert len(overall)==4
    assert len(per_class)==12
    assert not paired.empty
