"""Indicadores comparativos, não métricas de diagnóstico."""
import numpy as np
from skimage.metrics import structural_similarity
from .quality import interior,quality
from .adaptive import pipeline,status,METHODS
from .data import load_row,save_rgb

def compare(reference,image,mask,cfg):
    a,b=quality(reference,mask,cfg),quality(image,mask,cfg)
    m=interior(mask)
    _,ssim_map=structural_similarity(reference,image,channel_axis=2,data_range=255,full=True)
    delta=image[m].astype(float)-reference[m].astype(float)
    return dict(ssim_fov=float(ssim_map[m].mean()),mae_rgb=float(np.abs(delta).mean()),
                contrast_before=a["contrast"],contrast_after=b["contrast"],
                contrast_delta=b["contrast"]-a["contrast"],
                shade_before=a["shade"],shade_after=b["shade"],
                shade_delta=b["shade"]-a["shade"],
                sharpness_before=a["laplacian"],sharpness_after=b["laplacian"],
                clipped_before=a["clipped_fraction"],clipped_after=b["clipped_fraction"],
                clipped_delta=b["clipped_fraction"]-a["clipped_fraction"])

def evaluate(root,cfg,samples,methods,profiles=None):
    for row in samples.to_dict("records"):
        rgb=load_row(root,row)
        for method in methods:
            state,outputs=pipeline(rgb,cfg,method)
            label,reasons=status(state)
            for profile,img,actions,elapsed in outputs:
                if profiles is not None and profile not in profiles: continue
                result=dict(image_id=row["image_id"],source_class=row["class"],subset=row["subset"],
                            method=method,profile=profile,status=label,review_reasons=reasons,
                            common_actions=";".join(state.actions),specific_actions=";".join(actions),
                            common_ms=state.common_ms,branch_ms=elapsed,**state.info)
                result.update(compare(state.base,img,state.mask,cfg))
                if cfg["save_processed_images"]:
                    path=root/"data/processed"/cfg["dataset"]["name"]/method/profile/(row["image_id"]+".png")
                    save_rgb(path,img)
                yield result
