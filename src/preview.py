"""Montagem visual local para inspeção de efeitos, sem avaliação clínica."""
from pathlib import Path
import cv2
import numpy as np
from .adaptive import pipeline
from .data import load_samples, split_samples, load_row
from .quality import fov_mask, degrade, letterbox
from .paired_experiment import canonical_projection, stable_seed


def create_previews(root, cfg, subset='exploration', count=1):
    """Produz prévias PNG somente em results; nunca envia imagens ao GitHub."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    root=Path(root)
    result=root/'results'/cfg['dataset']['name']/'paired'/subset/'figures'
    result.mkdir(parents=True,exist_ok=True)
    samples=split_samples(load_samples(root,cfg),cfg['seed'])
    samples=samples[samples.subset==subset].head(count)
    created=[]
    for record in samples.to_dict('records'):
        raw=load_row(root,record)
        source_mask, _, _, _=fov_mask(raw,cfg)
        if source_mask.shape != raw.shape[:2]:
            source_mask=cv2.resize(source_mask,(raw.shape[1],raw.shape[0]),interpolation=cv2.INTER_NEAREST)
        raw_canvas,_=letterbox(raw,source_mask,cfg['work_size'])
        kinds=(('original',0),('dark',2),('shade',2),('blur',2),('glare',2))
        matrix={profile:[] for profile in cfg['synthetic']['profiles']}
        for kind,level in kinds:
            inp=(raw if kind=='original' else degrade(raw,source_mask,kind,level,
                stable_seed(record['image_id'],kind,level,cfg['seed'])))
            input_canvas,_=letterbox(inp,source_mask,cfg['work_size'])
            processed={}
            for method in ('E00','E05','E04'):
                state,outputs=pipeline(inp,cfg,method)
                processed[method]={p:canonical_projection(img,state.mask,state.info,cfg['work_size'])[0]
                                   for p,img,actions,elapsed in outputs}
            for profile in matrix:
                matrix[profile].append((kind,raw_canvas,input_canvas,
                                        processed['E00'][profile],processed['E05'][profile],processed['E04'][profile]))
        for profile,rows in matrix.items():
            fig,axes=plt.subplots(len(rows),5,figsize=(13,11),dpi=110)
            for i,(kind,*imgs) in enumerate(rows):
                for j,img in enumerate(imgs):
                    axes[i,j].imshow(img)
                    axes[i,j].axis('off')
                    if i==0:
                        axes[i,j].set_title(('Original','Entrada','E00','E05','E04')[j])
                axes[i,0].set_ylabel(kind,rotation=90)
            fig.suptitle('Comparação visual exploratória. Não avalia lesões ou diagnóstico.',fontsize=11)
            fig.tight_layout()
            path=result/f"{record['image_id']}_{profile}.png"
            fig.savefig(path)
            plt.close(fig)
            created.append(str(path))
    return created
