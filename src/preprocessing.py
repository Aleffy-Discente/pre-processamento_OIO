"""Transformações fotométricas limitadas ao FOV, sem restauração generativa."""
import cv2
import numpy as np
from .quality import background, interior

def masked(rgb,new,mask):
    result=rgb.copy()
    m=mask>0
    result[m]=np.clip(new,0,255).astype(np.uint8)[m]
    return result

def shade_correct(rgb,mask,cfg):
    f=cfg["filters"]
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    smooth=background(gray,mask,cfg)
    target=np.median(smooth[interior(mask)])
    gain=np.clip(target/np.maximum(smooth,12),f["gain_min"],f["gain_max"])
    gain=1+f["shade_strength"]*(gain-1)
    return masked(rgb,rgb.astype(np.float32)*gain[...,None],mask)

def gamma_correct(rgb,mask,gamma):
    table=np.round(255*(np.arange(256)/255)**gamma).astype(np.uint8)
    return masked(rgb,cv2.LUT(rgb,table),mask)

def clahe_lab(rgb,mask,clip,grid,blend):
    # O histograma das células junto à borda pode incluir fundo preto.
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB)
    l=lab[:,:,0]
    enhanced=cv2.createCLAHE(clipLimit=clip,tileGridSize=(grid,grid)).apply(l)
    lab[:,:,0]=cv2.addWeighted(l,1-blend,enhanced,blend,0)
    return masked(rgb,cv2.cvtColor(lab,cv2.COLOR_LAB2RGB),mask)

def amd_rgb(rgb,mask,cfg):
    """Adaptação conservadora inspirada em Shen et al.; não é reprodução do artigo."""
    f=cfg["filters"]
    means=rgb[interior(mask)].astype(np.float32).mean(axis=0)/255
    gains=np.clip(np.asarray(f["amd_rgb_target"])/np.maximum(means,0.03),
                  f["amd_gain_min"],f["amd_gain_max"])
    gains=1+f["amd_strength"]*(gains-1)
    return masked(rgb,rgb.astype(np.float32)*gains,mask)

def normalize(rgb):
    return rgb.astype(np.float32)/255.0
