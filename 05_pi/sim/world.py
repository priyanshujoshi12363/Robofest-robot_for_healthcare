import math
from dataclasses import dataclass, field

import cv2
import numpy as np

MM_PER_PX = 4.0
SIZE_MM = 4000.0


def demo_arena():
    loop = [(500, 500), (3500, 500), (3500, 3500), (500, 3500), (500, 500)]
    return {
        "line": loop,
        "line_width": 25.0,
        "strips": [],
        "zones": [[(1700, 420), (2200, 420), (2200, 640), (1700, 640)]],
        "walls": [((0, 0), (4000, 0)), ((4000, 0), (4000, 4000)), ((4000, 4000), (0, 4000)), ((0, 4000), (0, 0)),
                  ((1000, 1000), (3000, 1000)), ((3000, 1000), (3000, 3000)), ((3000, 3000), (1000, 3000)), ((1000, 3000), (1000, 1000))],
        "bottles": [{"xy": (1200, 800), "room": "101", "dia": 40.0}, {"xy": (3500 - 300, 1500), "room": "102", "dia": 40.0},
                    {"xy": (2800, 3500 + 280), "room": "101", "dia": 40.0}],
        "markers": [{"xy": (3500 + 350, 2600), "room": "101"}, {"xy": (1800, 3500 - 350), "room": "102"}],
        "start": (550, 500, 0.0),
    }


def seg_dist(p, a, b):
    p, a, b = np.asarray(p, float), np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1)
    return float(np.linalg.norm(p - (a + t * ab)))


@dataclass
class Pose:
    x: float
    y: float
    th: float

    def to_world(self, px, py):
        c, s = math.cos(self.th), math.sin(self.th)
        return self.x + c * px - s * py, self.y + s * px + c * py

    def to_robot(self, wx, wy):
        c, s = math.cos(self.th), math.sin(self.th)
        dx, dy = wx - self.x, wy - self.y
        return c * dx + s * dy, -s * dx + c * dy


@dataclass
class World:
    arena: dict = field(default_factory=demo_arena)

    def __post_init__(self):
        a = self.arena
        n = int(SIZE_MM / MM_PER_PX)
        img = np.full((n, n, 3), 236, np.uint8)
        for z in a["zones"]:
            cv2.fillPoly(img, [self._px(z)], (40, 40, 215))
        lw = max(1, int(round(a["line_width"] / MM_PER_PX)))
        cv2.polylines(img, [self._px(a["line"])], False, (25, 25, 25), lw)
        for s in a["strips"]:
            cv2.polylines(img, [self._px(s)], False, (25, 25, 25), lw)
        self.texture = img
        self.bottles = [dict(b, picked=False, delivered=None) for b in a["bottles"]]

    def _px(self, pts):
        return np.int32([[x / MM_PER_PX, (SIZE_MM - y) / MM_PER_PX] for x, y in pts])

    def line_dist(self, p):
        pts = self.arena["line"]
        best = min(seg_dist(p, a, b) for a, b in zip(pts, pts[1:]))
        for s in self.arena["strips"]:
            best = min(best, min(seg_dist(p, a, b) for a, b in zip(s, s[1:])))
        return best

    def in_zone(self, p):
        return any(cv2.pointPolygonTest(np.float32(z), (float(p[0]), float(p[1])), False) >= 0 for z in self.arena["zones"])

    def camera_image(self, pose, ground, robot_bottles=()):
        cam = ground.cam
        x0, x1, y0, y1 = 150.0, 2600.0, -1600.0, 1600.0
        rc = [(x1, y1), (x1, y0), (x0, y0), (x0, y1)]
        src = np.float32([[pose.to_world(x, y)[0] / MM_PER_PX, (SIZE_MM - pose.to_world(x, y)[1]) / MM_PER_PX] for x, y in rc])
        u, v = ground.to_pixel(np.array([p[0] for p in rc]), np.array([p[1] for p in rc]))
        H = cv2.getPerspectiveTransform(src, np.float32(np.stack([u, v], 1)))
        img = cv2.warpPerspective(self.texture, H, (cam.width, cam.height), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_CONSTANT, borderValue=(205, 205, 205))
        hv = int(max(0, min(cam.height, ground.horizon_v())))
        if hv > 0:
            img[:hv] = (180, 170, 160)
        order = []
        for b in self.bottles:
            if b["picked"]:
                continue
            rx, ry = pose.to_robot(*b["xy"])
            if rx > 120:
                order.append((rx, ry, b))
        for rx, ry, b in sorted(order, key=lambda t: -t[0]):
            r = b["dia"] / 2
            ub, vb = ground.to_pixel(np.array([rx, rx]), np.array([ry + r, ry - r]))
            ut, vt = ground.to_pixel(np.array([rx]), np.array([ry]), np.array([124.0]))
            if np.any(np.isnan(ub)) or np.isnan(vt[0]):
                continue
            cv2.rectangle(img, (int(ub[0]), int(vt[0])), (int(ub[1]), int(vb.mean())), (30, 140, 245), -1)
            cv2.rectangle(img, (int(ub[0]), int(vt[0])), (int(ub[1]), int(vt[0] + (vb.mean() - vt[0]) * 0.15)), (250, 250, 250), -1)
        return img

    def lidar(self, pose, x_off=-80.0, n=360, max_mm=6000.0):
        ox, oy = pose.to_world(x_off, 0.0)
        angles = np.radians(np.arange(n) * 360.0 / n)
        dx = np.cos(pose.th + angles)[:, None]
        dy = np.sin(pose.th + angles)[:, None]
        W = np.array([[ax, ay, bx, by] for (ax, ay), (bx, by) in self.arena["walls"]], float)
        ax, ay, ex, ey = W[:, 0], W[:, 1], W[:, 2] - W[:, 0], W[:, 3] - W[:, 1]
        den = dx * ey - dy * ex
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((ax - ox) * ey - (ay - oy) * ex) / den
            s = ((ax - ox) * dy - (ay - oy) * dx) / den
        ok = (np.abs(den) > 1e-9) & (t > 0) & (s >= 0) & (s <= 1)
        t = np.where(ok, t, max_mm)
        return angles, np.minimum(t.min(1), max_mm)
