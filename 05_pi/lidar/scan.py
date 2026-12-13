import math

import numpy as np


def to_points(angles, ranges, x_off=-80.0, min_mm=60.0, max_mm=5900.0):
    a = np.asarray(angles, float)
    r = np.asarray(ranges, float)
    ok = (r > min_mm) & (r < max_mm)
    return np.stack([x_off + r[ok] * np.cos(a[ok]), r[ok] * np.sin(a[ok])], 1)


def front_clearance(pts, half_width, x_min=0.0):
    if len(pts) == 0:
        return math.inf
    sel = (np.abs(pts[:, 1]) <= half_width) & (pts[:, 0] > x_min)
    return float(pts[sel, 0].min()) if sel.any() else math.inf


def side_free(pts, side, x_from, x_to, max_mm=3000.0):
    if len(pts) == 0:
        return max_mm
    sel = (pts[:, 0] >= x_from) & (pts[:, 0] <= x_to) & ((pts[:, 1] > 0) if side > 0 else (pts[:, 1] < 0))
    return float(np.abs(pts[sel, 1]).min()) if sel.any() else max_mm


def wall(pts, side, x_from=-250.0, x_to=700.0, near=1500.0, min_pts=8):
    if len(pts) == 0:
        return None
    sel = (pts[:, 0] >= x_from) & (pts[:, 0] <= x_to) & ((pts[:, 1] > 60) if side > 0 else (pts[:, 1] < -60)) & (np.abs(pts[:, 1]) < near)
    p = pts[sel]
    if len(p) < min_pts:
        return None
    for _ in range(3):
        a, b = np.polyfit(p[:, 0], p[:, 1], 1)
        res = np.abs(p[:, 1] - (a * p[:, 0] + b))
        keep = res < max(25.0, 2.5 * np.median(res))
        if keep.sum() < min_pts:
            return None
        p = p[keep]
    a, b = np.polyfit(p[:, 0], p[:, 1], 1)
    return {"dist_mm": abs(b) * math.cos(math.atan(a)), "y0": float(b), "angle_rad": math.atan(a), "n": int(len(p))}


def obstacles_ahead(pts, half_width, look_mm, cluster_gap=120.0):
    if len(pts) == 0:
        return []
    sel = (pts[:, 0] > 0) & (pts[:, 0] < look_mm) & (np.abs(pts[:, 1]) < half_width + 600.0)
    p = pts[sel]
    if len(p) == 0:
        return []
    p = p[np.argsort(np.arctan2(p[:, 1], p[:, 0]))]
    groups, cur = [], [p[0]]
    for q in p[1:]:
        if np.linalg.norm(q - cur[-1]) < cluster_gap:
            cur.append(q)
        else:
            groups.append(np.array(cur))
            cur = [q]
    groups.append(np.array(cur))
    out = []
    for g in groups:
        if len(g) < 3:
            continue
        ymin, ymax = float(g[:, 1].min()), float(g[:, 1].max())
        if ymax < -half_width - 300 or ymin > half_width + 300:
            continue
        out.append({"x_near": float(g[:, 0].min()), "x_far": float(g[:, 0].max()), "y_min": ymin, "y_max": ymax, "n": len(g)})
    return out
