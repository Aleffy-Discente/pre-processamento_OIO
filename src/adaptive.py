"""Políticas comparáveis. Nenhuma recebe o diagnóstico da imagem."""
from dataclasses import dataclass
from time import perf_counter
from .quality import prepare, quality, flags, review_reasons
from .preprocessing import shade_correct,gamma_correct,clahe_lab,amd_rgb
from .data import PROFILES

METHODS={
    "E00":"Imagem inteira; tamanho fixo",
    "E01":"FOV e tamanho fixo",
    "E02":"FOV + correções comuns fixas",
    "E03":"FOV + correções comuns e específicas fixas",
    "E04":"FOV + correções comuns e específicas adaptativas",
    "E05":"FOV + correções comuns adaptativas",
}
@dataclass
class State:
    base: object
    image: object
    mask: object
    info: dict
    before: dict
    after: dict
    initial_flags: dict
    current_flags: dict
    actions: list
    common_ms: float

def common(rgb,cfg,method):
    if method not in METHODS: raise ValueError(method)
    start=perf_counter()
    base,mask,info=prepare(rgb,cfg,crop=method!="E00")
    q=quality(base,mask,cfg); f=flags(q,info,cfg)
    img=base; actions=[]
    # FOV incerto: conserva o enquadramento e não corrige com máscara suspeita.
    if info["fov_reliable"] and not (method in ("E04","E05") and review_reasons(f)):
        if method in ("E02","E03") or (method in ("E04","E05") and f["uneven"]):
            img=shade_correct(img,mask,cfg); actions.append("shade")
        if method in ("E02","E03"):
            img=gamma_correct(img,mask,cfg["filters"]["gamma_fixed"]); actions.append("gamma_fixed")
        elif method in ("E04","E05"):
            if f["dark"]:
                img=gamma_correct(img,mask,cfg["filters"]["gamma_dark"]); actions.append("gamma_dark")
            elif f["bright"]:
                img=gamma_correct(img,mask,cfg["filters"]["gamma_bright"]); actions.append("gamma_bright")
    q2=quality(img,mask,cfg) if actions else q
    f2=flags(q2,info,cfg)
    return State(base,img,mask,info,q,q2,f,f2,actions,(perf_counter()-start)*1000)

def specific(state,cfg,profile,adaptive=True):
    if profile not in PROFILES: raise ValueError(profile)
    img=state.image
    f=cfg["filters"]; actions=[]
    if not state.info["fov_reliable"] or (adaptive and review_reasons(state.initial_flags)):
        return img,actions
    # Não usa rótulo da doença; profile é o destino da imagem.
    if profile in ("dr","glaucoma"):
        if not adaptive or (state.current_flags["low_contrast"] and not state.initial_flags["blur"]):
            clip=f["clahe_rd"] if profile=="dr" else f["clahe_glaucoma"]
            blend=f["clahe_blend_rd"] if profile=="dr" else f["clahe_blend_glaucoma"]
            img=clahe_lab(img,state.mask,clip,f["clahe_grid"],blend); actions.append("clahe_"+profile)
    elif not adaptive or (state.current_flags["color_candidate"] and not state.initial_flags["clipped"]):
        img=amd_rgb(img,state.mask,cfg); actions.append("rgb_amd")
    return img,actions

def iter_profiles(state,cfg,method):
    """Gera as três versões sequencialmente; não precisa acumular imagens."""
    for profile in PROFILES:
        t=perf_counter()
        if method in ("E03","E04"):
            img,actions=specific(state,cfg,profile,adaptive=method=="E04")
        else:
            img,actions=state.image,[]
        yield profile,img,actions,(perf_counter()-t)*1000

def pipeline(rgb,cfg,method="E04"):
    state=common(rgb,cfg,method)
    return state,iter_profiles(state,cfg,method)

def status(state):
    reasons=review_reasons(state.initial_flags)
    return ("review" if reasons else "experimental_ok"),";".join(reasons)
