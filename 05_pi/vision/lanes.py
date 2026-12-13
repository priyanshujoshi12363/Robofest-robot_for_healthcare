import math

import cv2
import numpy as np


def _runs(row):
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))


def detect(img, ground, cfg):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mask = gray < cfg.dark_threshold if cfg.line_dark else gray > 255 - cfg.dark_threshold
    rows = []
    for xl in cfg.look_mm:
        _, v = ground.to_pixel(np.array([xl]), np.array([0.0]))
        v = v[0]
        if not np.isfinite(v) or v < 2 or v > img.shape[0] - 3:
            continue
        vi = int(round(v))
        band = mask[vi - 2:vi + 3].mean(0) > 0.5
        stripes = []
        for a, b in _runs(band):
            _, ya = ground.to_floor(float(a), float(vi))
            _, yb = ground.to_floor(float(b - 1), float(vi))
            w = abs(float(ya) - float(yb))
            if cfg.line_width_mm[0] <= w <= cfg.line_width_mm[1]:
                xc, yc = ground.to_floor((a + b - 1) / 2.0, float(vi))
                stripes.append((float(xc), float(yc), w, (a + b - 1) / 2.0, vi))
        rows.append((xl, stripes))
    centres, kinds, draw = [], [], []
    for xl, st in rows:
        if not st:
            continue
        pair = None
        for i in range(len(st)):
            for j in range(i + 1, len(st)):
                sep = abs(st[i][1] - st[j][1])
                if cfg.road_width_mm[0] <= sep <= cfg.road_width_mm[1]:
                    mid = (st[i][1] + st[j][1]) / 2.0
                    if pair is None or abs(mid) < abs(pair[0]):
                        pair = (mid, st[i], st[j], sep)
        if pair:
            centres.append((pair[1][0], pair[0]))
            kinds.append("ROAD")
            draw += [(pair[1][3], pair[1][4]), (pair[2][3], pair[2][4])]
        else:
            best = min(st, key=lambda s: abs(s[1]))
            centres.append((best[0], best[1]))
            kinds.append("LINE")
            draw.append((best[3], best[4]))
    if not centres:
        return {"mode": "NONE", "offset_mm": None, "heading_rad": None, "rows": 0, "draw": []}
    mode = "ROAD" if "ROAD" in kinds else "LINE"
    pts = [c for c, k in zip(centres, kinds) if k == mode]
    if len(pts) >= 2:
        xs = np.array([p[0] for p in pts])
        ys = np.array([p[1] for p in pts])
        a, b = np.polyfit(xs, ys, 1)
        heading = math.atan(a)
        offset = float(a * pts[0][0] + b)
    else:
        heading = 0.0
        offset = pts[0][1]
    return {"mode": mode, "offset_mm": offset, "heading_rad": heading, "rows": len(pts), "draw": draw,
            "at_mm": pts[0][0]}
