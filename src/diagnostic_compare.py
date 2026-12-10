"""Avaliacao diagnostica a partir de predicoes reais, com protecao contra vazamento.

Nao recebe rotulos de classes de pasta, nem fabrica diagnosticos. CSV deve ser
produzido por modelos treinados com protocolos e dados apropriados a cada doenca.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

METRIC_COLUMNS = ('sensitivity','specificity','precision','f1','f2','roc_auc','pr_auc')
REQUIRED = {'image_id','patient_id','policy','profile','split','truth','score'}


def _division_zero(num, den):
    return float(num / den) if den else float('nan')


def _roc_auc(y, prob):
    """AUC via ranks, com empates medios, sem sklearn."""
    y = np.asarray(y, dtype=int); prob=np.asarray(prob, dtype=float)
    pos = y.sum(); neg = len(y)-pos
    if pos == 0 or neg == 0:
        return float('nan')
    r = pd.Series(prob).rank(method='average').to_numpy()
    return float((r[y==1].sum()-pos*(pos+1)/2)/(pos*neg))


def _pr_auc(y, prob):
    """Average precision por limiares UNICOS. Empates nao dependem da ordem."""
    y=np.asarray(y,dtype=int); prob=np.asarray(prob,dtype=float)
    p=int(y.sum())
    if p==0: return float('nan')
    # Cada valor distinto representa uma faixa de decisao e todos os empates
    # entram simultaneamente, sem criar vantagens artificiais pela ordem.
    thresholds=np.unique(prob)[::-1]
    score=0.0; previous_recall=0.0
    for t in thresholds:
        pred=prob>=t
        tp=int(((y==1)&pred).sum())
        precision=tp/max(int(pred.sum()),1)
        recall=tp/p
        score+=(recall-previous_recall)*precision
        previous_recall=recall
    return float(score)


def statistics(y, prob, threshold):
    y=np.asarray(y,int); prob=np.asarray(prob,float)
    pred=prob>=threshold
    tp=int(((y==1)&pred).sum()); tn=int(((y==0)&~pred).sum())
    fp=int(((y==0)&pred).sum()); fn=int(((y==1)&~pred).sum())
    recall=_division_zero(tp,tp+fn); specificity=_division_zero(tn,tn+fp)
    precision=_division_zero(tp,tp+fp)
    f1=_division_zero(2*tp,2*tp+fp+fn)
    f2=_division_zero(5*tp,5*tp+4*fn+fp)
    return dict(tp=tp,tn=tn,fp=fp,fn=fn,
                sensitivity=recall,specificity=specificity,precision=precision,
                f1=f1,f2=f2,roc_auc=_roc_auc(y,prob),pr_auc=_pr_auc(y,prob))


def choose_threshold(validation, min_specificity=0.8):
    """Limite escolhido APENAS na validacao, sem olhar o teste.

    Prioriza recall entre limiares com especificidade minima; desempata por F2.
    """
    y=validation.truth.to_numpy(int); score=validation.score.to_numpy(float)
    if len(np.unique(y))!=2:
        raise ValueError('Validacao deve conter positivos e negativos.')
    choices=np.concatenate(([0.0],np.unique(score),[1.0, np.nextafter(1.0,2.0)]))
    valid=[]
    for threshold in choices:
        m=statistics(y,score,float(threshold))
        if m['specificity'] >= min_specificity:
            valid.append((m['sensitivity'],m['f2'],m['specificity'],float(threshold)))
    if not valid:
        raise ValueError('Nenhum limiar atende especificidade minima na validacao.')
    return sorted(valid, reverse=True)[0][-1]


def validate_predictions(df, cfg):
    missing=REQUIRED-set(df.columns)
    if missing: raise ValueError('Colunas ausentes: '+','.join(sorted(missing)))
    p=df.copy()
    for key in ['image_id','patient_id','policy','profile','split']:
        if p[key].isna().any() or p[key].astype(str).str.strip().eq('').any():
            raise ValueError(f'Preencha {key}; nao inferir informacoes ausentes.')
        p[key]=p[key].astype(str)
    if p[['image_id','policy','profile','split']].duplicated().any():
        raise ValueError('Predicoes duplicadas para a mesma imagem/politica/perfil/divisao.')
    if not p.split.isin(['validation','test']).all():
        raise ValueError('split deve ser validation ou test, nunca training.')
    if not p.profile.isin(['dr','glaucoma','amd']).all():
        raise ValueError('Perfil desconhecido.')
    for col in ['truth','score']:
        p[col]=pd.to_numeric(p[col], errors='coerce')
        if p[col].isna().any(): raise ValueError(f'Valores nao numericos em {col}.')
    if not p.truth.isin([0,1]).all():
        raise ValueError('truth deve ser 0 ou 1, confirmado para a doenca respectiva.')
    if (~p.score.between(0.0,1.0)).any():
        raise ValueError('score deve ser probabilidade no intervalo [0,1].')
    if p.groupby('patient_id').split.nunique().gt(1).any():
        raise ValueError('Um paciente apareceu simultaneamente em validacao e teste.')
    if p.groupby(['image_id','profile','split']).truth.nunique().gt(1).any():
        raise ValueError('Rotulos inconsistentes entre politicas.')
    # Nem todas as bases contêm a mesma cobertura de imagens entre metodos.
    # Fail closed: nao comparar amostras desiguais como se fossem pareadas.
    for (profile,split),group in p.groupby(['profile','split']):
        sets=[set(zip(g.image_id,g.patient_id)) for _,g in group.groupby('policy')]
        if any(s!=sets[0] for s in sets[1:]):
            raise ValueError(f'Amostras nao pareadas em {profile}/{split}.')
    return p


def _patient_bootstrap(frame, threshold, metric, repetitions, rng):
    ids=frame.patient_id.unique()
    if len(ids)<2: return float('nan'),float('nan')
    groups=[frame[frame.patient_id==pid] for pid in ids]
    vals=[]
    for _ in range(repetitions):
        idx=rng.integers(0,len(groups),size=len(groups))
        boot=pd.concat([groups[i] for i in idx],ignore_index=True)
        z=statistics(boot.truth,boot.score,threshold)[metric]
        if np.isfinite(z):vals.append(z)
    if len(vals)<max(30, repetitions//5): return float('nan'),float('nan')
    return tuple(float(x) for x in np.quantile(vals,[.025,.975]))


def _paired_bootstrap(pivot, thresholds, metric, rng, repetitions):
    ids=pivot.patient_id.unique()
    if len(ids)<2: return float('nan'),float('nan')
    groups=[pivot[pivot.patient_id==id_] for id_ in ids]
    vals=[]
    for _ in range(repetitions):
        idx=rng.integers(0,len(groups),size=len(groups))
        boot=pd.concat([groups[i] for i in idx],ignore_index=True)
        x=statistics(boot.truth,boot.score_a,thresholds[0])[metric]
        y=statistics(boot.truth,boot.score_b,thresholds[1])[metric]
        if np.isfinite(x) and np.isfinite(y):vals.append(x-y)
    if len(vals)<max(30,repetitions//5): return float('nan'),float('nan')
    return tuple(float(v) for v in np.quantile(vals,[.025,.975]))


def evaluate_predictions(df,cfg):
    """Retorna limiares, metricas, diferencas com IC e status por politica.

    Nao declara vencedor se os dados forem insuficientes; teste nao ajusta limiar.
    """
    df=validate_predictions(df,cfg)
    conf=cfg['arch_comp']['clinical']
    repeats=int(conf['bootstrap_repeats'])
    rng=np.random.default_rng(int(cfg['arch_comp']['bootstrap_seed']))
    thresholds=[]; results=[]
    for (policy,profile), g in df.groupby(['policy','profile']):
        v=g[g.split=='validation']; t=g[g.split=='test']
        minimum=[int(conf['minimum_validation_positives']),int(conf['minimum_validation_negatives']),
                 int(conf['minimum_test_positives']),int(conf['minimum_test_negatives'])]
        counts=[int(v.truth.sum()),int((v.truth==0).sum()),int(t.truth.sum()),int((t.truth==0).sum())]
        ok=all(a>=b for a,b in zip(counts,minimum))
        if not ok:
            results.append(dict(policy=policy,profile=profile,split='test',status='AMOSTRA_INSUFICIENTE',
                                validation_n=len(v),test_n=len(t)))
            continue
        threshold=choose_threshold(v,float(conf['threshold_min_specificity_on_validation']))
        thresholds.append(dict(policy=policy,profile=profile,threshold=threshold,
                               rule='Escolhido na validacao com especificidade minima, teste intocado.'))
        for split,part in [('validation',v),('test',t)]:
            row=dict(policy=policy,profile=profile,split=split,
                     status='DESCRITIVO_SEM_VALIDADE_CLINICA',threshold=threshold,
                     n_images=len(part),n_patients=part.patient_id.nunique(),
                     positive=int(part.truth.sum()),negative=int((part.truth==0).sum()))
            row.update(statistics(part.truth,part.score,threshold))
            if split=='test':
                for metric in METRIC_COLUMNS:
                    lo,hi=_patient_bootstrap(part,threshold,metric,repeats,rng)
                    row[metric+'_ci95_low']=lo
                    row[metric+'_ci95_high']=hi
                row['point_targets_met']=bool(row['sensitivity']>=conf['sensitivity_target']
                                              and row['f1']>=conf['f1_target'])
                row['status']='METAS_PONTUAIS_ATENDIDAS' if row['point_targets_met'] else 'METAS_NAO_ATENDIDAS'
            results.append(row)
    th=pd.DataFrame(thresholds); metric_rows=pd.DataFrame(results)
    deltas=[]
    if not th.empty:
        vals=metric_rows[(metric_rows.split=='test') & (metric_rows.status!='AMOSTRA_INSUFICIENTE')]
        for profile,sub in vals.groupby('profile'):
            for _,a in sub.iterrows():
                for _,b in sub[sub.policy>a.policy].iterrows():
                    a_rows=df[(df.profile==profile)&(df.split=='test')&(df.policy==a.policy)]
                    b_rows=df[(df.profile==profile)&(df.split=='test')&(df.policy==b.policy)]
                    pivot=a_rows.merge(b_rows,on=['image_id','patient_id','profile','split','truth'],
                                       suffixes=('_a','_b'),validate='one_to_one')
                    for metric in ('sensitivity','f1','roc_auc'):
                        lo,hi=_paired_bootstrap(pivot,(a.threshold,b.threshold),metric,rng,repeats)
                        deltas.append(dict(profile=profile,policy_a=a.policy,policy_b=b.policy,
                                           metric=metric,n_patients=pivot.patient_id.nunique(),
                                           delta_a_minus_b=float(a[metric]-b[metric]),
                                           ci95_low=lo,ci95_high=hi))
    return th,metric_rows,pd.DataFrame(deltas)


def export_diagnostic(csv_file,root,cfg):
    csv_file=Path(csv_file)
    data=pd.read_csv(csv_file)
    th,results,deltas=evaluate_predictions(data,cfg)
    target=Path(root)/'results'/'diagnostic_comparison'
    target.mkdir(parents=True,exist_ok=True)
    th.to_csv(target/'thresholds_validation.csv',index=False)
    results.to_csv(target/'diagnostic_metrics.csv',index=False)
    deltas.to_csv(target/'paired_diagnostic_delta_ci.csv',index=False)
    lines=['# Avaliacao diagnostica do OIO+', '',
       'NENHUM metodo e aprovado clinicamente por este script. Requer dados rotulados',
       'por profissionais, validação externa, controle de pacientes e inferencia no Pi 4.',
       'Os limiares sao definidos EXCLUSIVAMENTE na validacao.',
       'Intervalos de confianca bootstrap consideram o paciente como unidade.',
       'O script nao usa rótulos da pasta Gondar para inferir diagnosticos.', '',
       '## Resultados', '',
       results.to_string(index=False) if not results.empty else 'Sem resultados suficientes.',
       '', '## Diferencas pareadas', '',
       deltas.to_string(index=False) if not deltas.empty else 'Amostras insuficientes.', '',
       '## Interpretacao', '',
       'F1 e sensibilidade precisam atender ao edital em CADA DOENCA.',
       'Custo de tres modelos + camera + sistema operacional ainda deve ser medido.',
       'Ausencia de resultados validos = conclusao pendente, nao empate.', '']
    (target/'RELATORIO.md').write_text('\n'.join(lines),encoding='utf8')
    return target
