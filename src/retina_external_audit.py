"""Auditoria de manifesto multirrotulo externo, sem inferir diagnosticos.

Cada campo de doenca usa 1 (presente), 0 (ausente confirmado) ou vazio (desconhecido).
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import json

REQUIRED=('dataset','image_id','path','patient_id','split','dr','glaucoma','amd','annotation_source')
TARGETS=('dr','glaucoma','amd')
SPLITS={'train','validation','test'}


def validate_external_manifest(csv_path:Path,root:Path,check_files=False):
    frame=pd.read_csv(csv_path,dtype=str,keep_default_na=False)
    missing=set(REQUIRED)-set(frame.columns)
    if missing:raise ValueError('Colunas obrigatorias ausentes: '+','.join(sorted(missing)))
    if frame.empty:raise ValueError('Manifesto vazio.')
    for k in REQUIRED:frame[k]=frame[k].astype(str).str.strip()
    for k in ('dataset','image_id','path','annotation_source'):
        if (frame[k]=='').any():raise ValueError(f'Campo {k} precisa ter fonte real em todas as linhas.')
    if not frame.split.isin(SPLITS).all():raise ValueError('Split deve ser train, validation ou test.')
    if frame.duplicated(['dataset','image_id']).any():raise ValueError('Imagem repetida no mesmo dataset.')
    for k in TARGETS:
        if not frame[k].isin(('', '0', '1')).all():raise ValueError(f'{k}: use 0, 1 ou vazio para desconhecido.')
    known=frame[frame.patient_id!='']
    if not known.empty and known.groupby(['dataset','patient_id']).split.nunique().gt(1).any():
        raise ValueError('Paciente conhecido em particoes diferentes.')
    if 'sha256' in frame.columns:
        h=frame[frame.sha256!='']
        if not h.empty and h.groupby('sha256').split.nunique().gt(1).any():
            raise ValueError('Hash de imagem aparece em particoes diferentes.')
    if check_files:
        base=Path(root).resolve()
        for f in frame.path:
            p=(base/f).resolve()
            if not p.is_relative_to(base):raise ValueError('Caminho de imagem fora da raiz permitida.')
            if not p.exists():raise FileNotFoundError(p)
    total=[]
    for (dataset,split),g in frame.groupby(['dataset','split']):
        for disease in TARGETS:
            total.append(dict(dataset=dataset,split=split,disease=disease,n=len(g),
                              positives=int((g[disease]=='1').sum()),
                              negatives=int((g[disease]=='0').sum()),
                              unknown=int((g[disease]=='').sum()),
                              missing_patient_ids=int((g.patient_id=='').sum())))
    counts=pd.DataFrame(total)
    concerns=[]
    if (frame.patient_id=='').any():concerns.append('Ha pacientes sem identificacao. Nao e possivel garantir independencia por pessoa.')
    if ((counts.positives==0)|(counts.negatives==0)).any():concerns.append('Uma ou mais tarefas estao sem positivos ou sem negativos em alguma particao.')
    if (counts.unknown>0).any():concerns.append('Rotulos desconhecidos devem ser ignorados nas tarefas respectivas, nunca interpretados como zero.')
    concerns.append('Verifique manualmente se os rotulos representam diagnosticos da imagem, nao do paciente ou sinais substitutos.')
    return frame,counts,concerns


def export_report(csv_path,root,out,check_files=False):
    f,c,concerns=validate_external_manifest(Path(csv_path),Path(root),check_files)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    c.to_csv(out/'contagens_multirrotulo.csv',index=False)
    summary=dict(rows=len(f),datasets=sorted(f.dataset.unique().tolist()),
                 n_known_patient_ids=int((f.patient_id!='').sum()),issues=concerns)
    (out/'resumo_multirrotulo.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Auditoria de rotulos externos','','Este programa nao altera rótulos.','',
           '## Contagens','',c.to_string(index=False),'','## Ressalvas','']+[f'- {x}' for x in concerns]
    (out/'RELATORIO_MULTIRROTULO.md').write_text('\n'.join(lines),encoding='utf-8')
    return summary
