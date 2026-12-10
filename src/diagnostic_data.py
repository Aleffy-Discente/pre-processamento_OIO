"""Manifesto de rotulos confirmados para comparacao diagnostica do OIO+.

Nao infere diagnosticos a partir de nomes de pasta ou imagens sinteticas.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
import re
import pandas as pd

PROFILES = ('dr', 'glaucoma', 'amd')
REQUIRED = {'image_id','path','patient_id','split',*(f'confirmed_{p}' for p in PROFILES)}
VALID_SPLITS = {'train','validation','test'}


def make_template(root: Path, output: Path):
    """Gera um modelo sem nenhum rotulo ou identificador de paciente fabricado."""
    root = Path(root).resolve()
    source = root / 'data/metadata/manifest.csv'
    if not source.is_file():
        raise FileNotFoundError(f'Falta {source}. Execute o notebook 01 ou forneca um manifesto manual.')
    metadata = pd.read_csv(source, dtype={'sha256':str,'path':str})
    for field in ('sha256','path'):
        if field not in metadata:
            raise ValueError(f'Manifesto de origem sem coluna: {field}')
    if 'valid' in metadata:
        metadata = metadata[metadata.valid.astype(str).str.lower().isin(['true','1'])]
    metadata = metadata.dropna(subset=['sha256','path'])
    # Somente uma versao por hash exato; duplicatas visuais exigem inspecao.
    duplicated = len(metadata) - len(metadata.drop_duplicates('sha256'))
    metadata = metadata.drop_duplicates('sha256').copy()
    result = pd.DataFrame({
        'image_id':metadata.sha256.astype(str).str[:24], 'path':metadata.path,
        'patient_id':'', 'split':'', 'confirmed_dr':'', 'confirmed_glaucoma':'',
        'confirmed_amd':'', 'annotation_source':'',
        'sha256':metadata.sha256, 'source_class': metadata['class'] if 'class' in metadata else ''
    })
    if result.image_id.duplicated().any():
        raise ValueError('Colisao no prefixo do hash. Use identificadores maiores no template.')
    output = Path(output)
    if output.exists():
        raise FileExistsError(f'{output} ja existe. Nenhum arquivo foi substituido.')
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output,index=False)
    return len(result),duplicated


def _clean_text(series,field):
    if series.isna().any():
        raise ValueError(f'{field} possui campos vazios.')
    series = series.astype(str).str.strip()
    if series.eq('').any():
        raise ValueError(f'{field} possui campos vazios.')
    return series


def read_manifest(file:Path, root:Path, policies=()):
    """Valida origem, rotulos parciais e ausencia de vazamento entre pacientes."""
    root=Path(root).resolve()
    path=Path(file)
    if not path.exists(): raise FileNotFoundError(path)
    df=pd.read_csv(path,dtype={'image_id':str,'patient_id':str,'path':str,'split':str,'sha256':str, **{f'confirmed_{p}':str for p in PROFILES}})
    missing=REQUIRED-set(df.columns)
    if missing:raise ValueError('Faltam colunas: '+', '.join(sorted(missing)))
    if df.empty: raise ValueError('O manifesto esta vazio.')
    # A tabela criada automaticamente pode conter milhares de linhas ainda sem anotacao.
    # Linhas sem NENHUM dos tres rotulos ficam fora do estudo, sem exigir paciente/split.
    for key in ('image_id','path'):
        df[key]=_clean_text(df[key],key)
    for profile in PROFILES:
        col=f'confirmed_{profile}'
        values=df[col].astype('string').str.strip()
        invalid=values.notna() & ~values.isin(['0','1'])
        if invalid.any():
            raise ValueError(f'{col} precisa conter 0, 1 ou vazio. Nao use rotulos de pasta como prova.')
        df[col]=pd.to_numeric(values,errors='coerce')
    labeled=df[[f'confirmed_{p}' for p in PROFILES]].notna().any(axis=1)
    if not labeled.any():
        raise ValueError('Nenhum rotulo clinico confirmado. Nao use a classe da pasta como diagnostico.')
    df=df.loc[labeled].copy()
    for key in ('patient_id','split'):
        df[key]=_clean_text(df[key],key)
    if not df.split.isin(VALID_SPLITS).all():
        raise ValueError('split deve ser train, validation ou test. Nao use exploration/check como grupos clinicos.')
    if df.image_id.duplicated().any():
        raise ValueError('image_id duplicado. Retire versoes repetidas ou revise o agrupamento.')
    if df.path.duplicated().any():
        raise ValueError('A mesma imagem apareceu mais de uma vez no manifesto.')
    if df.groupby('patient_id').split.nunique().gt(1).any():
        raise ValueError('Vazamento: um paciente aparece em mais de um split.')
    if set(df.split)!=VALID_SPLITS:
        raise ValueError('As linhas rotuladas precisam conter train, validation e test.')
    if 'sha256' in df:
        existing=df.sha256.notna() & df.sha256.astype(str).str.strip().ne('')
        if df.loc[existing,'sha256'].duplicated().any():
            raise ValueError('Mesmo SHA-256 em multiplos registros. Deduplicate antes de treinar.')
    for rel in df.path:
        p=(root/rel).resolve()
        try:p.relative_to(root)
        except ValueError:raise ValueError(f'Caminho fora da raiz: {rel}') from None
        if not p.is_file():raise FileNotFoundError(f'Imagem ausente: {rel}')
    return df


def audit_counts(df:pd.DataFrame,profile:str):
    label=f'confirmed_{profile}'
    known=df.dropna(subset=[label])
    return pd.DataFrame([{
        'profile':profile,'split':split,'n_images':int((known.split==split).sum()),
        'n_patients':int(known.loc[known.split==split,'patient_id'].nunique()),
        'positives':int((known.loc[known.split==split,label]==1).sum()),
        'negatives':int((known.loc[known.split==split,label]==0).sum())
    } for split in ('train','validation','test')])


def validate_training_counts(df,profile,min_train=10,min_valtest=10):
    counts=audit_counts(df,profile)
    for r in counts.to_dict('records'):
        minimum=min_train if r['split']=='train' else min_valtest
        if r['positives']<minimum or r['negatives']<minimum:
            raise ValueError(f'{profile} / {r["split"]}: {r["positives"]} positivos e '
                             f'{r["negatives"]} negativos; minimo configurado {minimum} de cada.')
    return counts


def file_fingerprint(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()
