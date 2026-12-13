import math
from dataclasses import dataclass, field

import numpy as np

from lidar import scan
from vision import lanes, mirage, zones
from vision.ground import Ground


@dataclass
class Percept:
    t: float = 0.0
    lanes: dict = field(default_factory=dict)
    zones: list = field(default_factory=list)
    lidar_pts: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))
    front_clear: float = math.inf
    walls: dict = field(default_factory=dict)
    obstacles: list = field(default_factory=list)
    bottles: list = field(default_factory=list)
    markers: list = field(default_factory=list)
    image: np.ndarray = None
    red_mask: np.ndarray = None


class BasePerception:
    def __init__(self, cfg):
        self.cfg = cfg
        self.ground = Ground(cfg.camera)

    def _common(self, img, angles, ranges, t):
        p = Percept(t=t, image=img)
        if img is not None:
            p.lanes = lanes.detect(img, self.ground, self.cfg.lanes)
            p.zones, p.red_mask = zones.detect(img, self.ground, self.cfg.zones)
        else:
            p.lanes = {"mode": "NONE", "offset_mm": None, "heading_rad": None, "draw": []}
        if ranges is not None and len(ranges):
            pts = scan.to_points(angles, ranges, self.cfg.lidar.x_mm)
            hw = self.cfg.robot.half_width_mm
            p.lidar_pts = pts
            p.front_clear = scan.front_clearance(pts, hw + 20.0, x_min=self.cfg.robot.front_mm - 40.0)
            p.walls = {"left": scan.wall(pts, 1), "right": scan.wall(pts, -1)}
            p.obstacles = scan.obstacles_ahead(pts, hw, 900.0)
        return p


class SimPerception(BasePerception):
    def __init__(self, cfg, robot):
        super().__init__(cfg)
        self.robot = robot
        self.rng = np.random.default_rng(7)

    def sense(self):
        r = self.robot
        img = r.camera(self.ground)
        a, d = r.lidar()
        p = self._common(img, a, d, r.now())
        W, H = self.cfg.camera.width, self.cfg.camera.height
        for b in r.world.bottles:
            if b["picked"] or b.get("dropped_at"):
                continue
            x, y = r.pose.to_robot(*b["xy"])
            u, v = self.ground.to_pixel(np.array([x]), np.array([y]))
            if np.isfinite(u[0]) and 0 <= u[0] < W and 0 <= v[0] < H and x < 1400:
                n = self.rng.normal(0, 1, 2) * (4.0 + 0.012 * x)
                p.bottles.append({"x": x + n[0], "y": y + n[1], "conf": 0.8})
        for m in r.world.arena["markers"]:
            x, y = r.pose.to_robot(*m["xy"])
            if 150 < x < 1500 and abs(math.atan2(y, x)) < math.radians(40):
                p.markers.append({"room": m["room"], "x": x, "y": y, "kind": "ARUCO"})
        return p

    def arm_measure(self, side, guess_xy):
        best = None
        for b in self.robot.world.bottles:
            if b["picked"] or b.get("dropped_at"):
                continue
            x, y = self.robot.pose.to_robot(*b["xy"])
            if math.hypot(x - guess_xy[0], y - guess_xy[1]) < 90 and (best is None or math.hypot(x - guess_xy[0], y - guess_xy[1]) < best[2]):
                best = (x, y, math.hypot(x - guess_xy[0], y - guess_xy[1]))
        return None if best is None else (best[0] + self.rng.normal(0, 1.5), best[1] + self.rng.normal(0, 1.5))

    def grip_ok(self, side):
        return self.robot.held[side] is not None

    def read_label(self, side):
        b = self.robot.held[side]
        return {"room": b["room"], "method": "ARUCO", "text": "sim"} if b else {"room": None, "method": None, "text": ""}


class RealPerception(BasePerception):
    def __init__(self, cfg, front_cam, lidar=None, arm_cams=None, detector=None):
        super().__init__(cfg)
        self.front_cam, self.lidar, self.arm_cams = front_cam, lidar, arm_cams or {}
        self.detector = detector
        self.t = 0.0

    def sense(self):
        import time
        img = self.front_cam.read()
        a, d = self.lidar.scan if self.lidar else (None, None)
        p = self._common(img, a, d, time.monotonic())
        if img is not None and self.detector is not None:
            for name, conf, (x, y, w, h) in self.detector(img):
                if name not in ("bottle", "cup"):
                    continue
                fx, fy = self.ground.to_floor(x + w / 2.0, float(y + h))
                if np.isfinite(fx):
                    p.bottles.append({"x": float(fx), "y": float(fy), "conf": conf, "box": (x, y, w, h)})
        if img is not None:
            for m in mirage.markers(img):
                c = m["px"].mean(0)
                size = float(np.linalg.norm(m["px"][0] - m["px"][1])) or 1.0
                dist = self.cfg.camera.f_px * 100.0 / size
                ang = -math.atan2(c[0] - self.cfg.camera.width / 2.0, self.cfg.camera.f_px)
                p.markers.append({"room": m["room"], "x": self.cfg.camera.x_mm + dist * math.cos(ang), "y": dist * math.sin(ang), "kind": m["kind"]})
        return p

    def _arm_frame(self, side):
        cam = self.arm_cams.get(side)
        return cam.read() if cam else None

    def arm_measure(self, side, guess_xy):
        return guess_xy

    def grip_ok(self, side):
        f = self._arm_frame(side)
        if f is None:
            return True
        h, w = f.shape[:2]
        roi = f[h // 4: 3 * h // 4, w // 4: 3 * w // 4]
        return float(np.std(roi)) > 18.0

    def read_label(self, side):
        return mirage.read_label(self._arm_frame(side))
