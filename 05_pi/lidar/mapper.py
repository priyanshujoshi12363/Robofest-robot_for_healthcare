import math

import cv2
import numpy as np

L_OCC, L_FREE, L_MAX = 1.2, 0.45, 3.5


class Mapper:
    def __init__(self, size_m=20.0, res_mm=25.0, min_mm=150.0, max_mm=8000.0):
        self.res = res_mm
        self.n = int(size_m * 1000.0 / res_mm)
        self.L = np.zeros((self.n, self.n), np.float32)
        self.field = np.zeros((self.n, self.n), np.float32)
        self.pose = np.zeros(3)
        self.path = []
        self.min_mm, self.max_mm = min_mm, max_mm
        self.scans = 0
        self.score = 0.0
        self.live = np.zeros((0, 2))

    def to_cell(self, xy):
        c = self.n // 2
        return np.stack([c + xy[:, 0] / self.res, c - xy[:, 1] / self.res], axis=1)

    def points(self, angles, ranges):
        m = (ranges > self.min_mm) & (ranges < self.max_mm)
        a, r = angles[m], ranges[m]
        o = np.argsort(a)
        return np.stack([r[o] * np.cos(a[o]), r[o] * np.sin(a[o])], axis=1)

    def transform(self, pts, pose):
        c, s = math.cos(pose[2]), math.sin(pose[2])
        return np.stack([pose[0] + c * pts[:, 0] - s * pts[:, 1],
                         pose[1] + s * pts[:, 0] + c * pts[:, 1]], axis=1)

    def _refresh_field(self):
        occ = (self.L > 0.5).astype(np.uint8)
        if not occ.any():
            self.field[:] = 0
            return
        dist = cv2.distanceTransform(1 - occ, cv2.DIST_L2, 5) * self.res
        self.field = np.exp(-(dist ** 2) / (2 * 60.0 ** 2)).astype(np.float32)

    def _score(self, pts, base, dxs, dys, dths):
        best = (-1.0, base)
        gx, gy = np.meshgrid(dxs, dys, indexing="ij")
        off = np.stack([gx.ravel(), -gy.ravel()], axis=1) / self.res
        for dth in dths:
            th = base[2] + dth
            cells = self.to_cell(self.transform(pts, (base[0], base[1], th)))
            idx = (cells[None, :, :] + off[:, None, :] + 0.5).astype(np.int32)
            np.clip(idx, 0, self.n - 1, out=idx)
            s = self.field[idx[..., 1], idx[..., 0]].sum(axis=1) / max(len(pts), 1)
            k = int(np.argmax(s))
            if s[k] > best[0]:
                best = (float(s[k]), np.array([base[0] + gx.ravel()[k], base[1] + gy.ravel()[k], th]))
        return best

    def match(self, pts):
        sub = pts[:: max(1, len(pts) // 180)]
        s, p = self._score(sub, self.pose, np.arange(-150, 151, 50.0), np.arange(-150, 151, 50.0),
                           np.radians(np.arange(-12, 13, 2.0)))
        s, p = self._score(sub, p, np.arange(-40, 41, 10.0), np.arange(-40, 41, 10.0),
                           np.radians(np.arange(-1.5, 1.6, 0.5)))
        s, p = self._score(pts, p, np.arange(-9, 10, 3.0), np.arange(-9, 10, 3.0),
                           np.radians(np.arange(-0.4, 0.41, 0.2)))
        return s, p

    def integrate(self, pts):
        world = self.transform(pts, self.pose)
        cells = self.to_cell(world)
        robot = tuple(int(v) for v in self.to_cell(self.pose[None, :2])[0].round())
        free = np.zeros(self.L.shape, np.uint8)
        ci = cells.round().astype(np.int32)
        ang = np.arctan2(pts[:, 1], pts[:, 0])
        gap = np.diff(np.append(ang, ang[0] + 2 * np.pi))
        nxt = np.roll(ci, -1, axis=0)
        rob = np.array(robot, np.int32)
        r = np.hypot(pts[:, 0], pts[:, 1])
        close = (gap < np.radians(3.5)) & (np.abs(np.roll(r, -1) - r) < 0.12 * r + 60.0)
        tris = [np.array([rob, ci[i], nxt[i]]) for i in np.nonzero(close)[0]]
        if tris:
            cv2.fillPoly(free, tris, 1)
        for x, y in ci:
            cv2.line(free, robot, (int(x), int(y)), 1, 1)
        hit = np.zeros(self.L.shape, np.uint8)
        ok = (ci[:, 0] >= 0) & (ci[:, 0] < self.n) & (ci[:, 1] >= 0) & (ci[:, 1] < self.n)
        hit[ci[ok, 1], ci[ok, 0]] = 1
        hit = hit.astype(bool)
        self.L[free.astype(bool) & ~hit] -= L_FREE
        self.L[hit] = np.maximum(self.L[hit], 0.0) + L_OCC
        np.clip(self.L, -L_MAX, L_MAX, out=self.L)
        self.live = world

    def update(self, angles, ranges):
        pts = self.points(np.asarray(angles), np.asarray(ranges))
        if len(pts) < 60:
            return False
        if self.scans > 0:
            self.score, new = self.match(pts)
            if self.score < 0.25:
                return False
            self.pose = new
        self.integrate(pts)
        self.scans += 1
        if self.scans % 3 == 1:
            self._refresh_field()
        self.path.append(self.pose.copy())
        return True

    def image(self, scale=1):
        img = cv2.cvtColor(self.wall_view(), cv2.COLOR_GRAY2BGR)
        if len(self.path) > 1:
            pc = self.to_cell(np.array(self.path)[:, :2]).round().astype(np.int32)
            cv2.polylines(img, [pc], False, (255, 140, 0), 1)
        r = self.to_cell(self.pose[None, :2])[0].round().astype(int)
        tip = r + np.array([12 * math.cos(self.pose[2]), -12 * math.sin(self.pose[2])]).round().astype(int)
        for x, y in self.to_cell(self.live).round().astype(int):
            cv2.circle(img, (int(x), int(y)), 1, (40, 40, 230), -1)
        cv2.circle(img, tuple(int(v) for v in r), 5, (0, 160, 0), -1)
        cv2.line(img, tuple(int(v) for v in r), tuple(int(v) for v in tip), (0, 160, 0), 2)
        known = np.argwhere(np.abs(self.L) > 0.3)
        if len(known):
            (y0, x0), (y1, x1) = known.min(0) - 40, known.max(0) + 40
            y0, x0 = max(y0, 0), max(x0, 0)
            img = img[y0:y1, x0:x1]
        if scale != 1:
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
        return img

    def wall_view(self):
        img = np.full(self.L.shape, 128, np.uint8)
        img[self.L < -0.5] = 255
        occ = (self.L > 0.5).astype(np.uint8)
        img[cv2.dilate(occ, np.ones((2, 2), np.uint8)) > 0] = 0
        return img

    def save(self, stem):
        cv2.imwrite(str(stem) + ".png", self.image())
        np.savez_compressed(str(stem) + ".npz", L=self.L, res=self.res, pose=self.pose, path=np.array(self.path))
