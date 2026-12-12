"""Auditorias exploratorias de confundimento e de possiveis duplicatas do Gondar.

Este modulo nao renomeia classes, nao muda splits e nao declara diagnósticos.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
import pandas as pd

CLASSES = ('normal', 'dr', 'glaucoma', 'amd')
POLICIES = ('GEOMETRY', 'COMMON', 'HYBRID', 'ALWAYS3')


def load_study(root: Path):
    from .gondar_multiclass import load_settings, audit
    cfg = load_settings(root)
    frame, counts, repeated, table = audit(root, cfg, check_files=False)
    frame = frame.copy()
    frame['resolution'] = frame.width.astype(str) + 'x' + frame.height.astype(str)
    return cfg, frame


def resolution_tables(frame: pd.DataFrame):
    result = (frame.groupby(['split', 'resolution', 'source_class']).size()
              .rename('n').reset_index().sort_values(['split', 'resolution', 'source_class']))
    totals = frame.groupby(['resolution', 'source_class']).size().unstack(fill_value=0).reindex(columns=CLASSES, fill_value=0)
    totals['n_total'] = totals.sum(axis=1)
    totals['class_count'] = (totals[list(CLASSES)] > 0).sum(axis=1)
    totals['majority_fraction'] = totals[list(CLASSES)].max(axis=1) / totals['n_total']
    totals = totals.reset_index().sort_values('n_total', ascending=False)
    return result, totals


def resolution_predictor(frame: pd.DataFrame):
    """Controle sem pixels: aprende apenas a maioria por resolucao no treino."""
    train = frame[frame.split == 'train']
    counts = (train.groupby(['resolution', 'source_class']).size()
              .rename('n').reset_index().sort_values(['resolution','n','source_class'], ascending=[True,False,True]))
    lookup = counts.drop_duplicates('resolution').set_index('resolution').source_class.to_dict()
    fallback = train.source_class.value_counts().idxmax()
    rows = []
    for subset in ('validation','test'):
        for item in frame[frame.split == subset].itertuples(index=False):
            pred = lookup.get(item.resolution, fallback)
            rows.append(dict(split=subset, resolution=item.resolution, source_class=item.source_class,
                             predicted=pred, correct=int(pred==item.source_class),
                             seen_resolution=int(item.resolution in lookup)))
    detailed = pd.DataFrame(rows)
    grouped = detailed.groupby(['split','source_class']).agg(n=('correct','size'),recall=('correct','mean')).reset_index()
    return detailed,grouped


def _metric_3class(rows, allclasses=('normal','dr','glaucoma')):
    """Metrica com classes reais selecionadas; predição para amd segue como erro."""
    y=rows['source_class'].to_numpy()
    pred=rows['predicted'].to_numpy()
    result={'n':len(rows),'accuracy':float((y==pred).mean())}
    f1s=[];rs=[]
    for c in allclasses:
        tp=np.sum((y==c)&(pred==c));fp=np.sum((y!=c)&(pred==c));fn=np.sum((y==c)&(pred!=c))
        f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0
        r=tp/(tp+fn) if tp+fn else float('nan')
        result['recall_'+c]=float(r);f1s.append(f1);rs.append(r)
    result['macro_f1_3classes']=float(np.mean(f1s))
    result['balanced_accuracy_3classes']=float(np.nanmean(rs))
    return result


def predictions_tables(frame:pd.DataFrame, predictions:pd.DataFrame):
    """Reavaliacao por resolucao SEM treinar e SEM mudar a decisao dos modelos."""
    required={'image_id','seed','split','policy','truth',*(f'score_{x}' for x in CLASSES)}
    if required-set(predictions.columns):
        raise ValueError('Previsoes sem colunas: '+str(sorted(required-set(predictions.columns))))
    merged=predictions.merge(frame[['image_id','source_class','resolution','group_id','split']], on='image_id',
                             how='left', validate='many_to_one', suffixes=('','_source'))
    if merged.source_class.isna().any():raise ValueError('Previsoes nao correspondem ao manifesto.')
    if not (merged['split'] == merged['split_source']).all():
        raise ValueError('Particoes mudaram.')
    expected=merged.source_class.map({v:i for i,v in enumerate(CLASSES)})
    if not (merged.truth.astype(int)==expected).all():
        raise ValueError('Rotulo da previsao diverge do manifesto.')
    probs=merged[[f'score_{c}' for c in CLASSES]].to_numpy(float)
    if not np.isfinite(probs).all():raise ValueError('Probabilidade nao finita')
    merged['predicted']=np.array(CLASSES)[np.argmax(probs,axis=1)]
    merged['correct']=(merged.source_class==merged.predicted).astype(int)
    grouped=(merged.groupby(['seed','split','policy','resolution','source_class'])
             .agg(n=('correct','size'), correct=('correct','sum'), recall=('correct','mean')).reset_index())
    totals=(merged.groupby(['seed','split','policy','resolution'])
            .agg(n=('correct','size'), correct=('correct','sum'), accuracy=('correct','mean')).reset_index())
    controlled=[]
    for (seed,split,policy),g in merged[(merged.resolution=='512x512') &
                              (merged.source_class.isin(('normal','dr','glaucoma')))].groupby(['seed','split','policy']):
        controlled.append(dict(seed=seed,split=split,policy=policy,**_metric_3class(g)))
    current_seeds=sorted(set(merged.seed.astype(int)))
    inventory=[]
    for seed in sorted(set(current_seeds).union({42,43,44})):
        for policy in ('COMMON','HYBRID','ALWAYS3'):
            t=merged[(merged.seed==seed)&(merged.policy==policy)]
            inventory.append(dict(seed=seed,policy=policy,n_validation=int((t.split=='validation').sum()),
                                  n_test=int((t.split=='test').sum()),
                                  complete=(int((t.split=='test').sum())==int((frame.split=='test').sum()) and
                                            int((t.split=='validation').sum())==int((frame.split=='validation').sum()))))
    return grouped,totals,pd.DataFrame(controlled),pd.DataFrame(inventory)


def phash_and_dhash(file_path:Path):
    import cv2
    # Decodificacao reduzida diminui RAM quando a origem e muito grande.
    gray=cv2.imread(str(file_path),cv2.IMREAD_REDUCED_GRAYSCALE_4)
    if gray is None:raise ValueError('Imagem nao pode ser aberta: '+str(file_path))
    scaled=cv2.resize(gray,(32,32),interpolation=cv2.INTER_AREA).astype(np.float32)
    dct=cv2.dct(scaled)[:8,:8]
    med=np.median(dct.flat[1:])
    phash=0
    for bit in (dct>med).flat:phash=(phash<<1)|int(bit)
    small=cv2.resize(gray,(9,8),interpolation=cv2.INTER_AREA)
    dhash=0
    for bit in (small[:,1:]>small[:,:-1]).flat:dhash=(dhash<<1)|int(bit)
    return phash,dhash


def hash_candidates(frame,root:Path,out:Path,p_distance:int=5,d_distance:int=12,max_pairs:int=50000,max_images:int=0):
    """Tria possiveis copias. Exige revisao visual; nao agrupa pacientes automaticamente."""
    if p_distance<0 or p_distance>8:raise ValueError('Limite de pHash deve estar entre 0 e 8.')
    if d_distance<0 or d_distance>64:raise ValueError('Limite de dHash deve estar entre 0 e 64.')
    if max_pairs<1:raise ValueError('max_pairs deve ser positivo.')
    frame=frame.sort_values('image_id').reset_index(drop=True)
    if max_images:frame=frame.head(max_images).copy()
    hashes=[];bad=[]
    for i,row in frame.iterrows():
        img=(root/str(row.path)).resolve()
        if not img.is_relative_to(root.resolve()):raise ValueError('Caminho fora do repositorio')
        if not img.is_file():
            bad.append(dict(image_id=row.image_id,path=row.path,error='Imagem ausente'));continue
        try:p,d=phash_and_dhash(img)
        except Exception as exc:
            bad.append(dict(image_id=row.image_id,path=row.path,error=str(exc)));continue
        hashes.append((row,p,d))
        if (i+1)%250==0:print(f'Hashes calculados: {i+1}/{len(frame)}',flush=True)
    pd.DataFrame(bad,columns=['image_id','path','error']).to_csv(out/'imagens_nao_lidas.csv',index=False)
    hrows=[];buckets=defaultdict(list)
    # Com 9 partes, pares a distancia <=8 obrigatoriamente coincidem em pelo menos uma.
    widths=[8]+[7]*8
    assert sum(widths)==64
    offsets=[];s=0
    for w in widths:offsets.append(s);s+=w
    pairs=[];positive_count=0
    for i, (row,p,d) in enumerate(hashes):
        matches=set()
        for k,(o,w) in enumerate(zip(offsets,widths)):
            key=(k,(p>>o)&((1<<w)-1))
            matches.update(buckets[key])
            buckets[key].append(i)
        for j in sorted(matches):
            ra,pa,da=hashes[j]
            hp=(pa^p).bit_count()
            if hp>p_distance:continue
            hd=(da^d).bit_count()
            if hd>d_distance:continue
            positive_count+=1
            if len(pairs)>=max_pairs:continue
            pairs.append(dict(image_id_a=ra.image_id,image_id_b=row.image_id,
                              path_a=ra.path,path_b=row.path,
                              class_a=ra.source_class,class_b=row.source_class,
                              split_a=ra.split,split_b=row.split,
                              p_distance=hp,d_distance=hd,
                              cross_split=int(ra.split!=row.split),cross_class=int(ra.source_class!=row.source_class),
                              decisao='',observacao=''))
        hrows.append(dict(image_id=row.image_id,path=row.path,source_class=row.source_class,
                          split=row.split,phash=f'{p:016x}',dhash=f'{d:016x}'))
    pd.DataFrame(hrows).to_csv(out/'hashes_visuais.csv',index=False)
    result=pd.DataFrame(pairs,columns=['image_id_a','image_id_b','path_a','path_b','class_a','class_b',
        'split_a','split_b','p_distance','d_distance','cross_split','cross_class','decisao','observacao'])
    if len(result):result=result.sort_values(['cross_split','p_distance','d_distance'],ascending=[False,True,True])
    result.to_csv(out/'candidatos_duplicatas.csv',index=False)
    return {'hashed_images':len(hashes),'unreadable_images':len(bad),
            'candidate_pairs_total':positive_count,'candidate_pairs_saved':len(result),
            'cross_split_saved':int(result.cross_split.sum()) if len(result) else 0,
            'truncated':positive_count>max_pairs,
            'warning':'Semelhanca perceptual NAO comprova imagem igual ou mesmo paciente. Revisao manual obrigatoria.'}


def run(root:Path,out:Path,look_for_duplicates:bool=False,p_distance=5,d_distance=12,max_images=0):
    root=root.resolve();out.mkdir(parents=True,exist_ok=True)
    settings,frame=load_study(root)
    dist,purity=resolution_tables(frame)
    allbaseline,perclass=resolution_predictor(frame)
    files={'resolucao_por_classe_e_split.csv':dist,
           'resolucao_pureza.csv':purity,
           'previsao_so_resolucao.csv':allbaseline,
           'previsao_so_resolucao_por_classe.csv':perclass}
    predictions=root/settings['output_root']/'all_predictions.csv'
    if predictions.exists():
        p=pd.read_csv(predictions,dtype={'image_id':str,'group_id':str})
        gr,tot,control,seeds=predictions_tables(frame,p)
        files.update({'acertos_por_resolucao_e_classe.csv':gr,
            'acertos_por_resolucao.csv':tot,'reanalise_512_tres_classes.csv':control,
            'sementes_presentes.csv':seeds})
    for name,df in files.items():df.to_csv(out/name,index=False)
    summary={'n_images':len(frame),'n_classes':4,'classes':list(CLASSES),
             'source_size_512':int((frame.resolution=='512x512').sum()),
             'source_size_512_counts':frame[frame.resolution=='512x512'].source_class.value_counts().to_dict(),
             'n_resolutions':int(frame.resolution.nunique()),
             'resolutions_single_class':purity.loc[purity.class_count==1,'resolution'].tolist(),
             'predictions_present':predictions.exists(),
             'warning':'Recorte 512 elimina DMRI e nao corrige outras diferencas de camera, origem ou pacientes.'}
    if look_for_duplicates:
        summary['similarity_audit']=hash_candidates(frame,root,out,p_distance,d_distance,max_images=max_images)
    (out/'resumo.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    lines=['# Auditoria de vieses do Gondar','','Relatorio exploratorio gerado a partir de arquivos locais.','',
        f'- Total de imagens unicas: {len(frame)}.',
        f'- Resolucao original 512 por 512: {summary["source_size_512"]} imagens.',
        '- Essa resolucao possui as classes normal, RD e glaucoma; nao possui DMRI.',
        '- O modelo de quatro classes atual ja padroniza a imagem em 224 por 224, mas isso nao elimina as pistas da origem.',
        '- Veja `reanalise_512_tres_classes.csv` para desempenho dos modelos existentes, sem novo treinamento.',
        '- Veja `sementes_presentes.csv` para identificar os treinos que faltam.',
        '- Nao ajuste filtros para maximizar o teste anterior: novos ajustes exigem uma avaliacao independente.',
        '- A busca de semelhantes e apenas triagem. Nao substitui IDs de paciente ou revisao humana.',
        '- Controle de resolucao nao significa controle de camera, hospital ou processamento anterior.',
        '']
    if look_for_duplicates:
        a=summary['similarity_audit']
        lines.extend(['## Busca visual de possiveis copias',
              f'- Imagens examinadas: {a["hashed_images"]}.',
              f'- Pares candidatos: {a["candidate_pairs_total"]}.',
              f'- Pares salvos com divisao diferente: {a["cross_split_saved"]}.',
              '- Confira visualmente o CSV e nunca apague ou agrupe automaticamente.', ''])
    (out/'RELATORIO.md').write_text('\n'.join(lines),encoding='utf-8')
    return summary
