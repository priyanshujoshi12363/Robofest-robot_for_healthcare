import math

import cv2
import numpy as np

from lidar import scan


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class ZoneMemory:
    def __init__(self):
        self.zones = []

    def add(self, odom, z, pad=0.0):
        if getattr(z, "pts", None) is not None and len(z.pts) >= 3:
            rp = z.pts
        else:
            rp = np.array([(z.x_near, z.y_min), (z.x_near, z.y_max), (z.x_far, z.y_min), (z.x_far, z.y_max)], float)
        c, s = math.cos(odom.th), math.sin(odom.th)
        op = np.stack([odom.x + c * rp[:, 0] - s * rp[:, 1], odom.y + s * rp[:, 0] + c * rp[:, 1]], 1)
        lo, hi = op.min(0), op.max(0)
        for i, h in enumerate(self.zones):
            hlo, hhi = h.min(0), h.max(0)
            if np.all(lo <= hhi + 60) and np.all(hlo <= hi + 60):
                self.zones[i] = cv2.convexHull(np.vstack([h, op]).astype(np.float32)).reshape(-1, 2).astype(float)
                return
        self.zones.append(cv2.convexHull(op.astype(np.float32)).reshape(-1, 2).astype(float))

    def boxes(self):
        return [[float(h[:, 0].min()), float(h[:, 0].max()), float(h[:, 1].min()), float(h[:, 1].max())] for h in self.zones]

    def in_frame(self, ox, oy, th):
        c, s = math.cos(th), math.sin(th)
        out = []
        for h in self.zones:
            dx, dy = h[:, 0] - ox, h[:, 1] - oy
            x, y = dx * c + dy * s, -dx * s + dy * c
            out.append((float(x.min()), float(x.max()), float(y.min()), float(y.max())))
        return out


class Nav:
    def __init__(self, cfg):
        self.cfg = cfg
        self.memory = ZoneMemory()
        self.detour = None
        self.mode = "START"
        self.why = ""
        self.blocked_since = None
        self.lost_since = None
        self.detours_done = 0

    def _lane_cmd(self, offset, heading, v):
        w = 0.0045 * offset + 1.6 * heading
        return ("VEL", v, clamp(w, -1.2, 1.2))

    def _blocking(self, odom):
        hw = self.cfg.robot.half_width_mm + self.cfg.zones.margin_mm
        best = None
        for z in self.memory.in_frame(odom.x, odom.y, odom.th):
            x0, x1, y0, y1 = z
            if x1 > -self.cfg.robot.rear_mm and x0 < self.cfg.zones.look_ahead_mm and y0 < hw and y1 > -hw:
                if best is None or x0 < best[0]:
                    best = z
        return best

    def _start_detour(self, odom, z, p):
        hw, m = self.cfg.robot.half_width_mm, self.cfg.zones.margin_mm
        x0, x1, y0, y1 = z
        th0 = odom.th + (p.lanes.get("heading_rad") or 0.0 if p.lanes.get("mode") in ("LINE", "ROAD") else 0.0)
        c, s = math.cos(th0 - odom.th), math.sin(th0 - odom.th)
        options = []
        for side, target in ((1, y1 + hw + m), (-1, y0 - hw - m)):
            free = scan.side_free(p.lidar_pts, side, -100.0, x1 + 300.0) if len(p.lidar_pts) else 3000.0
            if free > abs(target) + hw + 40.0:
                options.append((abs(target), side, target, free))
        if not options:
            return False
        _, side, target, free = min(options)
        self.detour = {"origin": (odom.x, odom.y), "th": th0, "target": target, "side": side, "x_end": x1 + self.cfg.robot.rear_mm + 120.0,
                       "zone": z, "phase": "SHIFT", "free": free}
        return True

    def _path_coords(self, odom):
        d = self.detour
        dx, dy = odom.x - d["origin"][0], odom.y - d["origin"][1]
        c, s = math.cos(d["th"]), math.sin(d["th"])
        return dx * c + dy * s, -dx * s + dy * c, math.atan2(math.sin(odom.th - d["th"]), math.cos(odom.th - d["th"]))

    def _detour_cmd(self, odom, tel, p):
        d = self.detour
        s, y, h = self._path_coords(odom)
        if d["phase"] == "SHIFT" and abs(y - d["target"]) < 30.0:
            d["phase"] = "PASS"
        if d["phase"] == "PASS" and s > d["x_end"]:
            d["phase"] = "RETURN"
        if d["phase"] == "RETURN" and abs(y) < 40.0 and (tel["line_seen"] or abs(y) < 12.0):
            self.detour = None
            self.detours_done += 1
            self.mode, self.why = "LINE", "Back on the same line after the detour"
            return ("FOLLOW", self.cfg.robot.cruise_mm_s)
        y_ref = 0.0 if d["phase"] == "RETURN" else d["target"]
        want = math.atan2(clamp(y_ref - y, -220.0, 220.0), 260.0)
        w = clamp(2.4 * (want - h), -1.3, 1.3)
        self.mode = "DETOUR"
        self.why = "%s: going %s of the infection zone (path offset %+.0f mm, target %+.0f)" % (
            d["phase"], "left" if d["side"] > 0 else "right", y, y_ref)
        return ("VEL", self.cfg.robot.slow_mm_s, w)

    def update(self, p, odom, tel):
        for z in p.zones:
            if z.x_far - z.x_near > 40 and z.y_max - z.y_min > 40:
                self.memory.add(odom, z)
        if tel.get("estop"):
            self.mode, self.why = "ESTOP", "E-stop pressed"
            return ("STOP",)
        if p.front_clear < self.cfg.lidar.stop_mm and not (self.detour and self.detour["phase"] != "SHIFT"):
            self.blocked_since = self.blocked_since or p.t
            if p.t - self.blocked_since > 2.0:
                for ob in p.obstacles:
                    class Z:
                        pass
                    zz = Z()
                    zz.x_near, zz.x_far, zz.y_min, zz.y_max = ob["x_near"], ob["x_far"] + 80.0, ob["y_min"], ob["y_max"]
                    self.memory.add(odom, zz)
                self.blocked_since = None
            self.mode, self.why = "WAIT", "Obstacle %.0f mm ahead (LiDAR): waiting, then going around" % p.front_clear
            return ("STOP",)
        self.blocked_since = None
        if self.detour:
            return self._detour_cmd(odom, tel, p)
        z = self._blocking(odom)
        if z is not None:
            if z[0] < self.cfg.robot.front_mm + 250.0:
                if self._start_detour(odom, z, p):
                    return self._detour_cmd(odom, tel, p)
                self.mode, self.why = "BLOCKED", "Infection zone fills the corridor: turning back"
                return ("TURN", 180.0)
            v = self.cfg.robot.slow_mm_s
        else:
            v = self.cfg.robot.cruise_mm_s
        lm = p.lanes.get("mode", "NONE")
        if tel.get("line_seen"):
            self.lost_since = None
            self.mode = "LINE"
            self.why = "Following the line (RLS-08)" + (" - zone ahead, slowing" if z else "")
            return ("FOLLOW", v)
        if lm in ("LINE", "ROAD"):
            self.lost_since = None
            self.mode = "ROAD" if lm == "ROAD" else "LINE_CAM"
            self.why = ("Driving between the two strips" if lm == "ROAD" else "Line seen by camera, steering onto it") + " (offset %+.0f mm)" % p.lanes["offset_mm"]
            return self._lane_cmd(p.lanes["offset_mm"], p.lanes["heading_rad"], v)
        wl, wr = p.walls.get("left"), p.walls.get("right")
        if wl or wr:
            self.lost_since = None
            if wl and wr:
                off, hd = (wl["y0"] + wr["y0"]) / 2.0, (wl["angle_rad"] + wr["angle_rad"]) / 2.0
                txt = "between both walls"
            elif wl:
                off, hd, txt = wl["y0"] - self.cfg.lidar.wall_target_mm, wl["angle_rad"], "along the left wall"
            else:
                off, hd, txt = wr["y0"] + self.cfg.lidar.wall_target_mm, wr["angle_rad"], "along the right wall"
            self.mode, self.why = "WALL", "No line: LiDAR wall following " + txt
            return self._lane_cmd(off, hd, self.cfg.robot.slow_mm_s)
        self.lost_since = self.lost_since or p.t
        self.mode, self.why = "SEARCH", "Nothing to follow: slow search turn"
        return ("VEL", 60.0, 0.5)
