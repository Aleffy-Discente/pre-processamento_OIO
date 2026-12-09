"""Métricas heurísticas e preparação geométrica de retinografias."""
import cv2
import numpy as np


def resize_long(rgb, size):
    h, w = rgb.shape[:2]
    scale = min(1.0, size / max(h, w))
    if scale == 1:
        return rgb.copy()
    return cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)


def fov_mask(rgb, cfg):
    small = resize_long(rgb, cfg['work_size'])
    h, w = small.shape[:2]
    f = cfg['fov']
    binary = (small.max(axis=2) > f['threshold']).astype(np.uint8)
    k = max(3, int(round(min(h, w) * .012)) | 1)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, 8)
    if count <= 1:
        return np.ones((h, w), np.uint8), False, (0, 0, w, h), 0.0
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = (labels == i).astype(np.uint8)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(mask, contours, -1, 1, cv2.FILLED)
    x, y, bw, bh = cv2.boundingRect(mask)
    fraction = float(mask.mean())
    retained = float((mask * (binary > 0)).sum() / max(1, binary.sum()))
    reliable = (fraction >= f['min_fraction'] and retained >= f['min_retained'] and bw >= .35*w and bh >= .35*h)
    margin = round(max(h, w) * f['margin'])
    box = (max(0, x-margin), max(0, y-margin), min(w, x+bw+margin), min(h, y+bh+margin))
    if not reliable:
        box = (0, 0, w, h)
    return mask, bool(reliable), box, fraction


def letterbox(rgb, mask, size):
    if rgb.ndim != 3 or rgb.shape[2] != 3 or mask.shape != rgb.shape[:2]:
        raise ValueError('Imagem RGB e máscara devem ter a mesma geometria.')
    h, w = rgb.shape[:2]
    scale = size / max(h, w)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    image = cv2.resize(rgb, (nw, nh), interpolation=interp)
    scaled_mask = cv2.resize(mask.astype(np.uint8), (nw, nh), interpolation=cv2.INTER_NEAREST)
    x, y = (size - nw)//2, (size - nh)//2
    canvas = np.zeros((size, size, 3), np.uint8)
    m = np.zeros((size, size), np.uint8)
    canvas[y:y+nh, x:x+nw] = image
    m[y:y+nh, x:x+nw] = scaled_mask
    return canvas, m


def prepare(rgb, cfg, crop=True):
    small = resize_long(rgb, cfg['work_size'])
    mask_small, reliable, box, fraction = fov_mask(small, cfg)
    sh, sw = small.shape[:2]
    oh, ow = rgb.shape[:2]
    # Reprojeta SEMPRE a máscara para a resolução original, inclusive sem recorte.
    full_mask = cv2.resize(mask_small, (ow, oh), interpolation=cv2.INTER_NEAREST)
    roi_left = roi_top = 0
    if crop and reliable:
        x0, y0, x1, y1 = box
        a, b = int(np.floor(x0 * ow / sw)), int(np.floor(y0 * oh / sh))
        c, d = int(np.ceil(x1 * ow / sw)), int(np.ceil(y1 * oh / sh))
        original_roi = rgb[b:d, a:c]
        roi_mask = full_mask[b:d, a:c]
        roi_left, roi_top = a, b
    else:
        original_roi, roi_mask = rgb, full_mask
    if roi_mask.sum() < 32:
        roi_mask = np.ones(original_roi.shape[:2], np.uint8)
        reliable = False
    image, m = letterbox(original_roi, roi_mask, cfg['work_size'])
    if m.sum() < 32:
        original_roi = rgb
        roi_left = roi_top = 0
        image, m = letterbox(rgb, np.ones(rgb.shape[:2], np.uint8), cfg['work_size'])
        reliable = False
    return image, m, dict(
        fov_reliable=reliable, fov_fraction=fraction,
        crop_applied=bool(crop and reliable and box != (0, 0, sw, sh)),
        input_width=ow, input_height=oh, roi_left=roi_left, roi_top=roi_top,
        roi_width=original_roi.shape[1], roi_height=original_roi.shape[0],
        upsampled=max(original_roi.shape[:2]) < cfg['work_size'])


def interior(mask):
    mask = (mask > 0).astype(np.uint8)
    k = max(3, int(round(min(mask.shape) * .015)) | 1)
    m = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    return m if m.sum() > 32 else mask > 0


def background(gray, mask, cfg):
    h, w = gray.shape
    scale = min(1.0, 128/max(h, w))
    dims = (max(1, round(w*scale)), max(1, round(h*scale)))
    m = (mask > 0).astype(np.float32)
    num = cv2.resize(gray.astype(np.float32)*m, dims, interpolation=cv2.INTER_AREA)
    den = cv2.resize(m, dims, interpolation=cv2.INTER_AREA)
    sigma = max(1.0, cfg['filters']['shade_sigma_fraction'] * min(dims))
    num = cv2.GaussianBlur(num, (0, 0), sigma)
    den = cv2.GaussianBlur(den, (0, 0), sigma)
    return cv2.resize(num/np.maximum(den, 1e-4), (w, h), interpolation=cv2.INTER_LINEAR)


def quality(rgb, mask, cfg):
    m = interior(mask)
    if m.sum() < 32:
        raise ValueError('Máscara sem área suficiente para avaliar qualidade.')
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    values = gray[m].astype(float)
    p05, p50, p95 = np.percentile(values, [5, 50, 95])
    lap = cv2.Laplacian(gray, cv2.CV_32F)
    smooth = background(gray, mask, cfg)
    lo, hi = np.percentile(smooth[m], [10, 90])
    pix = rgb[m].astype(float)
    rgb_mean = pix.mean(axis=0)/255.0
    target = np.array(cfg['filters']['amd_rgb_target'])
    return dict(laplacian=float(lap[m].var()), p05=float(p05), p50=float(p50), p95=float(p95),
                contrast=float(p95-p05), shade=float(hi-lo),
                white_fraction=float((pix.min(axis=1) >= 245).mean()),
                clipped_fraction=float((pix.max(axis=1) >= 250).mean()),
                dark_fraction=float((pix.max(axis=1) <= 8).mean()),
                rgb_r=float(rgb_mean[0]), rgb_g=float(rgb_mean[1]), rgb_b=float(rgb_mean[2]),
                rgb_deviation=float(np.max(np.abs(rgb_mean-target))))


def flags(q, info, cfg):
    t = cfg['quality']
    return dict(blur=q['laplacian'] < t['blur_min'],
                dark=q['p50'] < t['dark_p50'], bright=q['p50'] > t['bright_p50'],
                low_contrast=q['contrast'] < t['contrast_min'], uneven=q['shade'] > t['shade_min'],
                glare_candidate=q['white_fraction'] > t['glare_fraction'],
                clipped=q['clipped_fraction'] > t['clip_fraction'],
                color_candidate=q['rgb_deviation'] > t['rgb_deviation'],
                fov_uncertain=not info['fov_reliable'])


def review_reasons(f):
    return [k for k in ('blur', 'glare_candidate', 'clipped', 'fov_uncertain') if f[k]]


def degrade(rgb, mask, kind, level, seed=42):
    """Perturbações controladas, NÃO simulação óptica validada. Níveis 1 a 3."""
    if level not in (1, 2, 3):
        raise ValueError('level deve ser 1, 2 ou 3')
    if mask.shape != rgb.shape[:2]:
        raise ValueError('Máscara e imagem desalinhadas')
    m = mask > 0
    x = rgb.astype(np.float32)
    h, w = m.shape
    yy, xx = np.mgrid[:h, :w]
    rng = np.random.default_rng(seed)
    if kind == 'blur':
        y = cv2.GaussianBlur(x, (0, 0), (1.5, 3.0, 4.5)[level-1])
    elif kind == 'dark':
        y = x * (0.7, 0.4, 0.25)[level-1]
    elif kind == 'contrast':
        center = x[m].mean(axis=0) if m.any() else x.mean(axis=(0, 1))
        y = center + (x-center) * (0.65, 0.35, 0.2)[level-1]
    elif kind == 'shade':
        gain = 1-(0.35, 0.7, 0.85)[level-1]*xx/max(w-1, 1)
        y = x*gain[..., None]
    elif kind == 'glare':
        spot = ((xx-w*.52)**2 + (yy-h*.48)**2) < (min(h, w)*(0.055, 0.10, 0.15)[level-1])**2
        y = x.copy()
        y[spot] = 255
    elif kind == 'noise':
        y = x+rng.normal(0, (5, 12, 20)[level-1], x.shape)
    else:
        raise ValueError(kind)
    result = rgb.copy()
    result[m] = np.clip(y, 0, 255).astype(np.uint8)[m]
    return result
