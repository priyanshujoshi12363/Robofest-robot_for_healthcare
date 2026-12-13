import math

import numpy as np


class Ground:
    def __init__(self, cam):
        self.cam = cam
        t = math.radians(cam.tilt_deg)
        self.pos = np.array([cam.x_mm, cam.y_mm, cam.z_mm])
        self.zc = np.array([math.cos(t), 0.0, -math.sin(t)])
        self.xc = np.array([0.0, -1.0, 0.0])
        self.yc = np.array([-math.sin(t), 0.0, -math.cos(t)])
        self.cx = cam.width / 2.0
        self.cy = cam.height / 2.0

    def horizon_v(self):
        t = math.radians(self.cam.tilt_deg)
        return self.cy - self.cam.f_px * math.tan(t)

    def to_floor(self, u, v):
        a = (np.asarray(u, float) - self.cx) / self.cam.f_px
        b = (np.asarray(v, float) - self.cy) / self.cam.f_px
        d = a[..., None] * self.xc + b[..., None] * self.yc + self.zc
        dz = d[..., 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            s = np.where(dz < -1e-6, -self.pos[2] / dz, np.nan)
        p = self.pos + s[..., None] * d
        return p[..., 0], p[..., 1]

    def to_pixel(self, x, y, z=0.0):
        p = np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)), -1) - self.pos
        zc = p @ self.zc
        with np.errstate(divide="ignore", invalid="ignore"):
            u = self.cx + self.cam.f_px * (p @ self.xc) / zc
            v = self.cy + self.cam.f_px * (p @ self.yc) / zc
        u = np.where(zc > 1.0, u, np.nan)
        v = np.where(zc > 1.0, v, np.nan)
        return u, v

    def floor_homography(self, x0, x1, y0, y1, mm_per_px):
        import cv2
        corners = [(x1, y1), (x1, y0), (x0, y0), (x0, y1)]
        src = np.float32([[(y1 - y) / mm_per_px, (x1 - x) / mm_per_px] for x, y in corners])
        u, v = self.to_pixel(np.array([c[0] for c in corners]), np.array([c[1] for c in corners]))
        dst = np.float32(np.stack([u, v], 1))
        return cv2.getPerspectiveTransform(src, dst)
