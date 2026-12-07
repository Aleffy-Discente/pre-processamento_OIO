"""Entrada RGB uint8 e amostras reproduzíveis. Não altera os originais."""
from pathlib import Path
import json
import hashlib
import cv2
import numpy as np
import pandas as pd

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
PROFILES = ("dr", "glaucoma", "amd")

def find_root(start=None):
    p = Path(start or Path.cwd()).resolve()
    for candidate in (p, *p.parents):
        if (candidate / "config/experiment.json").is_file():
            return candidate
    raise FileNotFoundError("Execute no repositório ou em notebooks/.")

def load_config(root):
    cfg = json.loads((Path(root) / "config/experiment.json").read_text(encoding="utf-8"))
    cv2.setNumThreads(int(cfg["opencv_threads"]))
    return cfg

def read_rgb(path):
    content = Path(path).read_bytes()
    if not content:
        raise ValueError(f"Arquivo vazio: {path}")
    bgr = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Imagem ilegível: {path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

def save_rgb(path, rgb):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    if not ok:
        raise IOError(f"Falha ao gravar {path}")
    path.write_bytes(buf.tobytes())

def build_manifest(root, cfg):
    """Use somente quando trocar a base ou quando faltar o CSV."""
    root = Path(root)
    ds = cfg["dataset"]
    base = root / ds["root"]
    rows = []
    for folder, label in ds["classes"].items():
        directory = base / folder
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        for p in sorted(directory.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in EXTENSIONS:
                continue
            content = p.read_bytes()
            img = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_UNCHANGED) if content else None
            rows.append(dict(filename=p.name, path=p.relative_to(root).as_posix(),
                             **{"class":label}, width=img.shape[1] if img is not None else None,
                             height=img.shape[0] if img is not None else None,
                             channels=(img.shape[2] if img.ndim == 3 else 1) if img is not None else None,
                             size_kb=len(content)/1024, sha256=hashlib.sha256(content).hexdigest(),
                             valid=img is not None))
    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError("Nenhuma imagem encontrada.")
    path = root / ds["manifest"]
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df

def generate_samples(root, cfg, manifest):
    valid = manifest[manifest.valid.astype(str).str.lower().isin(["true","1"])]
    eligible = valid[~valid.duplicated("sha256", keep=False)]
    groups = [g.sample(n=min(len(g),cfg["samples_per_class"]),random_state=cfg["seed"])
              for _,g in eligible.groupby("class")]
    if not groups:
        raise ValueError("Não há imagens elegíveis.")
    df = pd.concat(groups,ignore_index=True)
    path = Path(root)/cfg["dataset"]["samples"]
    path.parent.mkdir(parents=True,exist_ok=True)
    df.to_csv(path,index=False)
    return df

def load_samples(root,cfg):
    root = Path(root)
    ds = cfg["dataset"]
    mf, sf = root/ds["manifest"],root/ds["samples"]
    manifest = pd.read_csv(mf) if mf.exists() else build_manifest(root,cfg)
    samples = pd.read_csv(sf) if sf.exists() else generate_samples(root,cfg,manifest)
    required = {"path","class","sha256","width","height"}
    if not required.issubset(samples.columns) or samples.empty:
        raise ValueError("CSV de amostras inválido.")
    base = (root/ds["root"]).resolve()
    for p in samples.path:
        q = (root/p).resolve()
        if not q.is_relative_to(base) or not q.is_file():
            raise ValueError(f"CSV incompatível com dataset configurado: {p}")
    if samples.sha256.duplicated().any():
        raise ValueError("Amostra contém SHA-256 repetido.")
    samples = samples.copy()
    samples["image_id"] = samples.sha256.str[:24]
    if samples.image_id.duplicated().any():
        raise ValueError("Colisão de identificadores.")
    return samples.reset_index(drop=True)

def split_samples(samples,seed=42):
    """Separa exploração e verificação por imagem; não há IDs de paciente."""
    parts=[]
    for _,g in samples.groupby("class",sort=True):
        g=g.sample(frac=1,random_state=seed).copy()
        cut=max(1,len(g)//2)
        g["subset"]=["exploration"]*cut+["check"]*(len(g)-cut)
        parts.append(g)
    return pd.concat(parts,ignore_index=True)

def result_dirs(root,cfg):
    base=Path(root)/"results"/cfg["dataset"]["name"]
    figs,metrics=base/"figures",base/"metrics"
    figs.mkdir(parents=True,exist_ok=True); metrics.mkdir(parents=True,exist_ok=True)
    return figs,metrics

def representative(samples,n=2,seed=42):
    return pd.concat([g.sample(min(n,len(g)),random_state=seed)
                      for _,g in samples.groupby("class")],ignore_index=True)

def load_row(root,row):
    return read_rgb(Path(root)/row["path"])
