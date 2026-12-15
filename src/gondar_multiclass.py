"""Gondar four-folder study. Original folder labels, NEVER three binary clinical diagnoses.

Separated from src/diagnostic_data.py by design; no fake patient IDs are created.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
import pandas as pd

SPLITS = ("train", "validation", "test")
REQUIRED_SOURCE = {"path", "class", "sha256", "valid", "width", "height"}
REQUIRED_SPLIT = {"image_id", "path", "source_class", "label", "group_id", "split", "sha256", "width", "height"}


def load_settings(root):
    root = Path(root)
    settings = json.loads((root / "config/gondar_multiclass.json").read_text(encoding="utf8"))
    classes = settings["class_names"]
    if len(classes) != 4 or len(classes) != len(set(classes)):
        raise ValueError("Esperadas quatro classes unicas de origem.")
    if set(settings["policies"]) - {"GEOMETRY", "COMMON", "HYBRID", "ALWAYS3"}:
        raise ValueError("Politica desconhecida; nenhuma politica pode usar o rotulo para decidir.")
    if set(settings["view_order"]) != {"dr", "glaucoma", "amd"}:
        raise ValueError("view_order precisa conter dr, glaucoma e amd.")
    for k in ("test_fraction", "validation_fraction"):
        if not 0 < float(settings[k]) < 0.4:
            raise ValueError(k)
    if settings["test_fraction"] + settings["validation_fraction"] >= 0.6:
        raise ValueError("Reservar pelo menos 40% para treinamento.")
    if settings["cache_mode"] not in ("disk", "none"):
        raise ValueError("cache_mode deve ser disk ou none")
    return settings


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for data in iter(lambda: f.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


def sha256_text_variants(path):
    """Hashes do arquivo como esta, com fim de linha LF e com CRLF.

    O Git (``* text=auto``) grava CSV/JSON com LF e o Windows os extrai com CRLF.
    A procedencia foi gravada no Windows; sem isto, o mesmo split parece "alterado"
    em Linux ou no Raspberry Pi. O conteudo continua precisando ser identico.
    """
    raw = Path(path).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    crlf = lf.replace(b"\n", b"\r\n")
    return {hashlib.sha256(x).hexdigest() for x in (raw, lf, crlf)}


def _inside_root(root, value):
    root = Path(root).resolve()
    p = (root / str(value)).resolve()
    if not p.is_relative_to(root):
        raise ValueError("Caminho fora da raiz: " + str(value))
    return p


def read_source(root, settings):
    root = Path(root).resolve()
    path = root / settings["dataset_manifest"]
    if not path.is_file():
        raise FileNotFoundError("Falta o manifesto local: " + str(path))
    raw = pd.read_csv(path, dtype={"path": str, "sha256": str, "class": str})
    missing = REQUIRED_SOURCE - set(raw.columns)
    if missing:
        raise ValueError("Manifesto sem colunas: " + ", ".join(sorted(missing)))
    raw = raw[raw["valid"].astype(str).str.lower().isin(("true", "1"))].copy()
    raw["class"] = raw["class"].str.lower().str.strip()
    if raw.empty or not raw["class"].isin(settings["class_names"]).all():
        raise ValueError("Classes de origem inesperadas ou manifesto vazio.")
    if raw[["path", "sha256", "width", "height"]].isna().any().any():
        raise ValueError("Manifesto contem valores obrigatorios vazios.")
    raw["sha256"] = raw["sha256"].str.lower().str.strip()
    if not raw["sha256"].str.fullmatch(r"[0-9a-f]{64}").all():
        raise ValueError("SHA-256 invalido.")
    # Cross-class hash conflicts must not be treated as trusted training labels.
    cross = raw.groupby("sha256")["class"].nunique()
    conflicting = set(cross[cross > 1].index)
    excluded = raw[raw.sha256.isin(conflicting)].copy()
    raw = raw[~raw.sha256.isin(conflicting)].copy()
    raw = raw.sort_values(["sha256", "path"], kind="stable").drop_duplicates("sha256").copy()
    raw["image_id"] = raw["sha256"].str[:24]
    if raw.image_id.duplicated().any():
        raise ValueError("Colisao de image_id.")
    raw["group_id"] = raw.apply(
        lambda row: row["class"] + "/" + Path(row["path"]).stem.casefold().strip(), axis=1)
    raw["source_class"] = raw["class"]
    raw["label"] = raw["class"].map({c: i for i, c in enumerate(settings["class_names"])}).astype(int)
    for col in ("width", "height"):
        raw[col] = pd.to_numeric(raw[col], errors="raise").astype(int)
        if (raw[col] <= 0).any():
            raise ValueError("Dimensao de imagem invalida.")
    for p in raw.path:
        _inside_root(root, p)
    return raw, excluded


def _grouped_split(frame, settings):
    seed = int(settings["split_seed"])
    rng = np.random.default_rng(seed)
    outputs = []
    for class_name, subset in frame.groupby("source_class", sort=False):
        groups = [g.copy() for _, g in subset.groupby("group_id", sort=True)]
        if len(groups) < 6:
            raise ValueError(f"{class_name}: insuficientes grupos independentes para separar dados (minimo 6).")
        perm = rng.permutation(len(groups))
        groups = [groups[int(i)] for i in perm]
        n = sum(len(g) for g in groups)
        target_test = max(1, round(n * float(settings["test_fraction"])))
        target_val = max(1, round(n * float(settings["validation_fraction"])))
        target = {"test": target_test, "validation": target_val}
        selected = {"test": [], "validation": [], "train": []}
        counts = {k: 0 for k in selected}
        for i, group in enumerate(groups):
            remain_groups = len(groups) - i
            # Never consume all remaining groups with holdout splits.
            if counts["test"] < target["test"] and remain_groups > 2:
                split = "test"
            elif counts["validation"] < target["validation"] and remain_groups > 1:
                split = "validation"
            else:
                split = "train"
            selected[split].append(group)
            counts[split] += len(group)
        if any(not selected[x] for x in SPLITS):
            raise ValueError(f"{class_name}: particao vazia.")
        for split, group_list in selected.items():
            for group in group_list:
                group["split"] = split
                outputs.append(group)
    result = pd.concat(outputs, ignore_index=True)
    return result


def build_split(root, settings):
    root = Path(root).resolve()
    source, excluded = read_source(root, settings)
    splits = _grouped_split(source, settings)
    split_path = root / settings["split_manifest"]
    if split_path.exists():
        raise FileExistsError("Split ja existe e nao sera sobrescrito: " + str(split_path))
    split_path.parent.mkdir(parents=True, exist_ok=True)
    columns = ["image_id", "path", "source_class", "label", "group_id", "split", "sha256", "width", "height", "filename"]
    splits[[c for c in columns if c in splits]].to_csv(split_path, index=False)
    provenance = dict(source_sha256=sha256_file(root / settings["dataset_manifest"]),
                      split_sha256=sha256_file(split_path), seed=int(settings["split_seed"]),
                      class_names=settings["class_names"],
                      excluded_cross_class_hashes=int(excluded.sha256.nunique()),
                      discarded_exact_copies=int(len(pd.read_csv(root / settings["dataset_manifest"])) - len(excluded) - len(splits)),
                      note="group_id deriva de nome-base de arquivo. NAO representa patient_id e nao elimina todas as duplicatas visuais.")
    (split_path.with_suffix(".provenance.json")).write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf8")
    return splits, provenance


def read_split(root, settings, check_files=False):
    root = Path(root).resolve()
    path = root / settings["split_manifest"]
    if not path.is_file():
        raise FileNotFoundError("Falta o split, execute --auditar para cria-lo: " + str(path))
    df = pd.read_csv(path, dtype={"image_id": str, "path": str, "source_class": str,
                                  "group_id": str, "split": str, "sha256": str})
    missing = REQUIRED_SPLIT - set(df.columns)
    if missing:
        raise ValueError("Split sem colunas: " + ", ".join(sorted(missing)))
    if df.empty or df[["image_id", "path", "source_class", "group_id", "split", "sha256"]].isna().any().any():
        raise ValueError("Split vazio ou com campos ausentes.")
    if not df.source_class.isin(settings["class_names"]).all():
        raise ValueError("Classe desconhecida no split.")
    if not df.split.isin(SPLITS).all():
        raise ValueError("Particao desconhecida no split.")
    if df.image_id.duplicated().any() or df.sha256.duplicated().any():
        raise ValueError("A mesma imagem ou hash aparece varias vezes.")
    if df.groupby("group_id").split.nunique().gt(1).any():
        raise ValueError("Vazamento: grupo de nome-base em diferentes particoes.")
    classes = {c: i for i, c in enumerate(settings["class_names"])}
    if not (df.source_class.map(classes) == df.label.astype(int)).all():
        raise ValueError("Inconsistencia entre label e classe.")
    matrix = pd.crosstab(df.source_class, df.split)
    if any(x not in matrix.columns for x in SPLITS) or any(x not in matrix.index for x in classes):
        raise ValueError("Nem todas as classes e particoes estao representadas.")
    if (matrix < 1).any().any():
        raise ValueError("Pelo menos uma classe nao aparece em uma particao.")
    for rel in df.path:
        p = _inside_root(root, rel)
        if check_files and not p.is_file():
            raise FileNotFoundError("Imagem do manifesto ausente: " + str(p))
    provenance_path = path.with_suffix(".provenance.json")
    if not provenance_path.exists():
        raise ValueError("Falta arquivo de procedencia; nao confie em particoes desconhecidas.")
    provenance = json.loads(provenance_path.read_text(encoding="utf8"))
    if provenance["split_sha256"] not in sha256_text_variants(path):
        raise ValueError("O split foi alterado depois de ser criado; requer auditoria manual.")
    if provenance["source_sha256"] not in sha256_text_variants(root / settings["dataset_manifest"]):
        raise ValueError("O manifesto de origem mudou. Nao misture estudos anteriores.")
    if provenance["seed"] != int(settings["split_seed"]) or provenance["class_names"] != settings["class_names"]:
        raise ValueError("O split nao corresponde a configuracao atual.")
    return df


def audit(root, settings, check_files=False):
    path = Path(root) / settings["split_manifest"]
    if not path.exists():
        build_split(root, settings)
    frame = read_split(root, settings, check_files=check_files)
    counts = (frame.groupby(["source_class", "split"]).size().unstack(fill_value=0)
              .reindex(index=settings["class_names"], columns=SPLITS, fill_value=0))
    repeated = int((frame.groupby("group_id").size() > 1).sum())
    # Data origin/resolution association: count bucket distribution.
    frame = frame.copy()
    frame["resolution"] = frame.width.astype(str) + "x" + frame.height.astype(str)
    resolution = (frame.groupby(["resolution", "source_class"]).size().reset_index(name="n")
                  .sort_values("n", ascending=False))
    return frame, counts, repeated, resolution


def select_pilot(df, settings):
    selected = []
    limits = {"train": settings["pilot_train_per_class"],
              "validation": settings["pilot_validation_per_class"],
              "test": settings["pilot_test_per_class"]}
    # Keep all images in any selected filename group, to avoid splitting a group.
    for (split, cls), part in df.groupby(["split", "source_class"], sort=True):
        limit = int(limits[split])
        if limit <= 0:
            raise ValueError("Limites do piloto precisam ser positivos.")
        rng = np.random.default_rng(int(settings["split_seed"]) + int(part.label.iloc[0]) + {"train":0,"validation":1000,"test":2000}[split])
        groups = [g for _, g in part.groupby("group_id", sort=True)]
        groups = [groups[int(i)] for i in rng.permutation(len(groups))]
        rows = []
        for group in groups:
            if rows and len(rows) >= limit:
                break
            rows.extend(group.to_dict("records"))
        selected.extend(rows)
    result = pd.DataFrame(selected)
    if result.groupby(["source_class", "split"]).size().min() < 1:
        raise ValueError("Piloto sem exemplos de alguma classe.")
    return result


def resolution_baseline(df, classes):
    """Prognostico de CLASSE a partir apenas de resolucao (confundimento de dataset)."""
    df = df.copy()
    df["resolution"] = df.width.astype(str) + "x" + df.height.astype(str)
    train = df[df.split == "train"]
    counts = train.groupby(["resolution", "source_class"]).size().reset_index(name="n")
    best = (counts.sort_values(["resolution", "n", "source_class"], ascending=[True, False, True])
            .drop_duplicates("resolution").set_index("resolution").source_class.to_dict())
    fallback = train.source_class.value_counts().idxmax()
    results=[]
    for split in ("validation", "test"):
        data = df[df.split == split]
        prediction = data.resolution.map(best).fillna(fallback)
        results.append(dict(split=split, accuracy=float((prediction.to_numpy() == data.source_class.to_numpy()).mean()),
                            total=int(len(data)), unknown_resolution=int((~data.resolution.isin(best)).sum()),
                            majority_fallback=fallback))
    return pd.DataFrame(results)


def _auc_ovr(y, prob, n_classes):
    result=[]
    for k in range(n_classes):
        truth=(y == k)
        n_pos=int(truth.sum()); n_neg=len(truth)-n_pos
        if n_pos == 0 or n_neg == 0:
            result.append(float("nan"))
            continue
        ranks=pd.Series(prob[:, k]).rank(method="average").to_numpy(dtype=float)
        result.append(float((ranks[truth].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)))
    return result


def metrics(y_true, probabilities, classes):
    y=np.asarray(y_true, dtype=int)
    score=np.asarray(probabilities, dtype=float)
    n=len(classes)
    if score.shape != (len(y), n) or not np.isfinite(score).all() or np.any(score < 0) or np.any(score > 1):
        raise ValueError("Probabilidades invalidas.")
    if not np.allclose(score.sum(axis=1), 1, atol=1e-3):
        raise ValueError("Cada vetor de quatro probabilidades deve somar 1.")
    if not len(y) or (y < 0).any() or (y >= n).any():
        raise ValueError("Rotulos ausentes ou desconhecidos.")
    pred=score.argmax(axis=1)
    matrix=np.zeros((n, n), dtype=int)
    np.add.at(matrix, (y, pred), 1)
    per=[]
    for k, cls in enumerate(classes):
        tp=int(matrix[k,k]); fn=int(matrix[k].sum()-tp); fp=int(matrix[:,k].sum()-tp)
        precision=tp/(tp+fp) if tp+fp else 0.0
        recall=tp/(tp+fn) if tp+fn else float("nan")
        f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0
        per.append(dict(source_class=cls, n=int(matrix[k].sum()), precision=precision,
                        recall=recall, f1=f1, tp=tp, fn=fn, fp=fp))
    auc=_auc_ovr(y,score,n)
    for row, value in zip(per,auc):
        row["roc_auc_ovr"]=value
    overall=dict(n=int(len(y)),accuracy=float(np.mean(y==pred)),
                 macro_f1=float(np.mean([p["f1"] for p in per])),
                 balanced_accuracy=float(np.nanmean([p["recall"] for p in per])),
                 macro_roc_auc_ovr=float(np.nanmean(auc)) if np.isfinite(auc).any() else float("nan"))
    return overall, pd.DataFrame(per), matrix


def validate_predictions(frame, settings):
    needed={"image_id","group_id","split","truth","policy","seed",*("score_"+c for c in settings["class_names"])}
    if needed-set(frame.columns):
        raise ValueError("Colunas faltando nas predicoes: "+str(sorted(needed-set(frame.columns))))
    if frame[["image_id","group_id","split","policy"]].isna().any().any():
        raise ValueError("Predicoes com chave ausente.")
    if frame.duplicated(["seed","policy","image_id","split"]).any():
        raise ValueError("Predicoes duplicadas.")
    for (_, _), grouped in frame.groupby(["seed","split"]):
        policies=list(grouped.policy.unique())
        ref=grouped[grouped.policy==policies[0]][["image_id","group_id","truth"]].sort_values("image_id")
        for p in policies[1:]:
            other=grouped[grouped.policy==p][["image_id","group_id","truth"]].sort_values("image_id")
            if not ref.reset_index(drop=True).equals(other.reset_index(drop=True)):
                raise ValueError("Politicas nao avaliaram as mesmas imagens e grupos!")
    if frame.groupby(["seed","group_id"]).split.nunique().gt(1).any():
        raise ValueError("Grupo em diferentes particoes!")
    for _, row in frame.iterrows():
        if row["policy"] not in settings["policies"] or row["split"] not in ("validation","test"):
            raise ValueError("Politica/split de predicao inesperado.")
    score=frame[["score_"+c for c in settings["class_names"]]].to_numpy(float)
    metrics(frame.truth.to_numpy(int),score,settings["class_names"])
    return frame


def stratified_group_bootstrap_indices(df, labels, repeats, seed):
    """Reamostragem por grupo de nome-base, estratificada por classe, sem fingir IDs de pacientes."""
    # Each group in this dataset is assigned a single source class.
    groups = df.groupby("group_id", sort=True).indices
    keys_by_class=defaultdict(list)
    for key, idx in groups.items():
        labels_here=np.unique(labels[idx])
        if len(labels_here) != 1:
            raise ValueError("Grupo de nome-base possui varias classes.")
        keys_by_class[int(labels_here[0])].append(key)
    rng=np.random.default_rng(int(seed))
    for _ in range(int(repeats)):
        pieces=[]
        for cls in sorted(keys_by_class):
            keys=keys_by_class[cls]
            sampled=rng.choice(keys,size=len(keys),replace=True)
            pieces.extend(groups[k] for k in sampled)
        yield np.concatenate(pieces)


def compare_predictions(predictions, settings):
    """Outputs per seed and policy, plus bootstrap of PAIRED differences."""
    classes=settings["class_names"]
    validate_predictions(predictions, settings)
    result=[]; per_class=[]; matrices=[]; differences=[]
    score_cols=["score_"+c for c in classes]
    for (seed, split, policy), g in predictions.groupby(["seed","split","policy"],sort=True):
        overall, per, matrix=metrics(g.truth.to_numpy(int),g[score_cols].to_numpy(float),classes)
        result.append(dict(seed=seed,split=split,policy=policy,**overall))
        per["seed"]=seed;per["split"]=split;per["policy"]=policy
        per_class.append(per)
        for i,cls in enumerate(classes):
            for j,dst in enumerate(classes):
                matrices.append(dict(seed=seed,split=split,policy=policy,truth=cls,predicted=dst,n=int(matrix[i,j])))
    for (seed,split), frame in predictions.groupby(["seed","split"],sort=True):
        if split!="test":continue
        policies=sorted(frame.policy.unique())
        base=frame[frame.policy==policies[0]].sort_values("image_id").reset_index(drop=True)
        labels=base.truth.to_numpy(int)
        for i,a in enumerate(policies):
            pa=frame[frame.policy==a].sort_values("image_id").reset_index(drop=True)
            for b in policies[i+1:]:
                pb=frame[frame.policy==b].sort_values("image_id").reset_index(drop=True)
                idx_iter=stratified_group_bootstrap_indices(
                    pa, labels, int(settings["bootstrap_repeats"]),
                    int(settings["bootstrap_seed"])+int(seed)+i*19+len(b))
                a_sc=pa[score_cols].to_numpy(float);b_sc=pb[score_cols].to_numpy(float)
                m_a,pc_a,_=metrics(labels,a_sc,classes)
                m_b,pc_b,_=metrics(labels,b_sc,classes)
                all_deltas={"accuracy":[],"macro_f1":[],"balanced_accuracy":[],"macro_roc_auc_ovr":[]}
                for c in classes:
                    all_deltas["recall_"+c]=[]
                for idx in idx_iter:
                    ma,pca,_=metrics(labels[idx],a_sc[idx],classes)
                    mb,pcb,_=metrics(labels[idx],b_sc[idx],classes)
                    for key in ("accuracy","macro_f1","balanced_accuracy","macro_roc_auc_ovr"):
                        diff=ma[key]-mb[key]
                        if np.isfinite(diff):all_deltas[key].append(diff)
                    for c in classes:
                        a_r=float(pca.loc[pca.source_class==c,"recall"].iloc[0]);b_r=float(pcb.loc[pcb.source_class==c,"recall"].iloc[0])
                        if np.isfinite(a_r) and np.isfinite(b_r):all_deltas["recall_"+c].append(a_r-b_r)
                for key, samples in all_deltas.items():
                    if key.startswith("recall_"):
                        c=key.removeprefix("recall_")
                        point=float(pc_a.loc[pc_a.source_class==c,"recall"].iloc[0]-pc_b.loc[pc_b.source_class==c,"recall"].iloc[0])
                    else:
                        point=float(m_a[key]-m_b[key])
                    lo,hi=(np.quantile(samples,[0.025,0.975]) if len(samples)>1 else (float("nan"),float("nan")))
                    differences.append(dict(seed=seed,split=split,policy_a=a,policy_b=b,metric=key,
                                             n_images=len(base),n_filename_groups=base.group_id.nunique(),
                                             delta_a_minus_b=point,ci95_low=float(lo),ci95_high=float(hi)))
    return pd.DataFrame(result),pd.concat(per_class,ignore_index=True),pd.DataFrame(matrices),pd.DataFrame(differences)
