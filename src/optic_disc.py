"""Localizador e recorte do disco optico (ramo de glaucoma).

Reimplementacao do notebook ``recorte disco optico.ipynb`` (Aleffy e JP) sem os
modulos externos ``padronizacao``, ``camera`` e ``rd``:

- nota de cada pixel = z(brilho L suavizado) + 0,5 * z(densidade de vasos suavizada),
  dentro do campo retiniano erodido, ignorando reflexos;
- raio por Otsu no canal vermelho perto do centro (aceito entre 0,3 e 0,75 DD);
- confianca = nota no centro; ``reliable`` quando >= 2,5 e o campo e confiavel.

O recorte sai da imagem ORIGINAL (resolucao nativa). Nada aqui recebe rotulo.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from .quality import fov_mask

MIN_CONFIDENCE = 2.5


@dataclass
class Disc:
    cx: float
    cy: float
    radius: float
    confidence: float
    reliable: bool

    @property
    def dd(self) -> float:
        return 2 * self.radius


def _odd(v: float, minimum: int = 3) -> int:
    return max(minimum, int(round(v)) | 1)


def expected_disc_diameter(fov: np.ndarray, fov_degrees: float = 45.0) -> float:
    """Disco ~ 1/7 do diametro do campo para 45 graus (documento da equipe)."""
    ys, xs = np.nonzero(fov)
    if len(xs) == 0:
        diameter = max(fov.shape)
    else:
        diameter = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)
    return float(diameter) / 7.0 * (45.0 / float(fov_degrees))


def vessel_map(rgb: np.ndarray, kernel: int = 15) -> np.ndarray:
    """Vasos escuros no canal verde (black-hat)."""
    green = rgb[..., 1]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_odd(kernel),) * 2)
    return cv2.morphologyEx(green, cv2.MORPH_BLACKHAT, k).astype(np.float32)


def glare_mask(rgb: np.ndarray, fov: np.ndarray, dilation: int) -> np.ndarray:
    """Reflexos: luminancia muito alta e pouca saturacao."""
    inside = fov > 0
    if not inside.any():
        return np.zeros(fov.shape, np.uint8)
    L = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[..., 0]
    S = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)[..., 1]
    cut = max(240.0, float(np.percentile(L[inside], 99.5)))
    mask = ((L >= cut) & (S < 40) & inside).astype(np.uint8)
    if mask.any() and dilation > 0:
        mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_odd(dilation),) * 2))
    return mask


def locate_disc(rgb: np.ndarray, cfg: dict, work: int = 768, fov_degrees: float = 45.0,
                min_confidence: float = MIN_CONFIDENCE) -> Disc:
    """Localiza o disco; coordenadas e raio no sistema da imagem ORIGINAL."""
    h, w = rgb.shape[:2]
    scale = work / max(h, w)
    small = cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))),
                       interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    fov, fov_ok, _, _ = fov_mask(small, dict(cfg, work_size=work))
    dd = expected_disc_diameter(fov, fov_degrees)
    L = cv2.cvtColor(small, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32)
    inner = cv2.erode(fov, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_odd(dd * 0.3),) * 2)) > 0
    if not inner.any():
        inner = fov > 0

    def z(a):
        v = a[inner]
        return (a - v.mean()) / (v.std() + 1e-6)

    bright = cv2.GaussianBlur(L, (0, 0), max(2.0, dd / 4))
    vessels = cv2.GaussianBlur(vessel_map(small, max(7, dd / 4)), (0, 0), max(2.0, dd / 2))
    score = z(bright) + 0.5 * z(vessels)
    score[~inner] = -1e9
    glare = glare_mask(small, fov, max(3, int(dd / 3)))
    if 0 < glare.sum() < 0.5 * max(1, fov.sum()):
        score[glare > 0] = -1e9
    cy, cx = np.unravel_index(int(np.argmax(score)), score.shape)
    confidence = float(score[cy, cx]) if score[cy, cx] > -1e8 else 0.0

    radius = dd / 2
    j = int(round(2 * dd))
    y0, y1, x0, x1 = max(0, cy - j), min(small.shape[0], cy + j), max(0, cx - j), min(small.shape[1], cx + j)
    red = cv2.GaussianBlur(small[y0:y1, x0:x1, 0], (0, 0), max(1.0, dd / 10))
    if red.size > 100 and red.max() > red.min():
        _, binary = cv2.threshold(red, 0, 1, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        _, labels = cv2.connectedComponents(binary.astype(np.uint8))
        k = labels[cy - y0, cx - x0]
        if k > 0:
            r = math.sqrt((labels == k).sum() / math.pi)
            if 0.3 * dd <= r <= 0.75 * dd:
                radius = r
    reliable = bool(fov_ok and confidence >= min_confidence)
    return Disc(float(cx) / scale, float(cy) / scale, float(radius) / scale, confidence, reliable)


def square_crop(rgb: np.ndarray, cx: float, cy: float, side: float, out: int) -> np.ndarray:
    """Quadrado centrado em (cx, cy); borda refletida quando sai da imagem."""
    half = max(1, int(round(side / 2)))
    pad = half + 2
    padded = cv2.copyMakeBorder(rgb, pad, pad, pad, pad, cv2.BORDER_REFLECT_101)
    x, y = int(round(cx)) + pad, int(round(cy)) + pad
    roi = padded[y - half:y + half, x - half:x + half]
    interp = cv2.INTER_AREA if roi.shape[0] > out else cv2.INTER_LINEAR
    return np.ascontiguousarray(cv2.resize(roi, (out, out), interpolation=interp))


def disc_crop(rgb: np.ndarray, disc: Disc, dd_factor: float = 4.0, out: int = 224,
              clahe_clip: float | None = 1.5) -> np.ndarray:
    """Recorte de ``dd_factor`` diametros de disco, opcionalmente com CLAHE no canal L."""
    crop = square_crop(rgb, disc.cx, disc.cy, dd_factor * max(disc.dd, 1.0), out)
    if clahe_clip:
        lab = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)
        lab[..., 0] = cv2.createCLAHE(clipLimit=float(clahe_clip), tileGridSize=(8, 8)).apply(lab[..., 0])
        crop = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
    return crop.astype(np.uint8)
