from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class Zone:
    x_near: float
    x_far: float
    y_min: float
    y_max: float
    area_px: int
    touches_bottom: bool
    pts: np.ndarray = field(default=None, repr=False)


def red_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (0, 110, 70), (10, 255, 255)) | cv2.inRange(hsv, (168, 110, 70), (180, 255, 255))
    k = np.ones((5, 5), np.uint8)
    return cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)


def detect(img, ground, cfg, mask=None):
    m = red_mask(img) if mask is None else mask
    hv = max(0, int(ground.horizon_v()) + 3)
    m[:hv] = 0
    out = []
    for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        area = int(cv2.contourArea(c))
        if area < cfg.min_area_px:
            continue
        pts = c.reshape(-1, 2).astype(float)
        x, y = ground.to_floor(pts[:, 0], pts[:, 1])
        ok = np.isfinite(x)
        if ok.sum() < 3:
            continue
        x, y = x[ok], y[ok]
        out.append(Zone(float(x.min()), float(x.max()), float(y.min()), float(y.max()), area,
                        bool(pts[:, 1].max() >= img.shape[0] - 3), np.stack([x, y], 1)))
    return merge(out), m


def merge(zs, gap=80.0):
    zs = list(zs)
    changed = True
    while changed:
        changed = False
        for i in range(len(zs)):
            for j in range(i + 1, len(zs)):
                a, b = zs[i], zs[j]
                if a.x_near <= b.x_far + gap and b.x_near <= a.x_far + gap and a.y_min <= b.y_max + gap and b.y_min <= a.y_max + gap:
                    pts = None if a.pts is None or b.pts is None else np.vstack([a.pts, b.pts])
                    zs[i] = Zone(min(a.x_near, b.x_near), max(a.x_far, b.x_far), min(a.y_min, b.y_min), max(a.y_max, b.y_max),
                                 a.area_px + b.area_px, a.touches_bottom or b.touches_bottom, pts)
                    del zs[j]
                    changed = True
                    break
            if changed:
                break
    return zs
