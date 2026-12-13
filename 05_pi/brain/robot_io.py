import collections
import math
import time

import numpy as np

from arm.kinematics import FINGER_OPEN, Arm


class Odom:
    def __init__(self):
        self.x = self.y = self.th = 0.0
        self.last = None

    def update(self, dist_mm, heading_rad):
        if self.last is None:
            self.last = (dist_mm, heading_rad)
            self.th = heading_rad
            return
        dd = dist_mm - self.last[0]
        mid = heading_rad - 0.5 * math.atan2(math.sin(heading_rad - self.last[1]), math.cos(heading_rad - self.last[1]))
        self.x += dd * math.cos(mid)
        self.y += dd * math.sin(mid)
        self.th = heading_rad
        self.last = (dist_mm, heading_rad)

    def to_robot(self, ox, oy):
        c, s = math.cos(self.th), math.sin(self.th)
        dx, dy = ox - self.x, oy - self.y
        return c * dx + s * dy, -s * dx + c * dy

    def to_odom(self, rx, ry):
        c, s = math.cos(self.th), math.sin(self.th)
        return self.x + c * rx - s * ry, self.y + s * rx + c * ry


class SimRobot:
    RLS = np.linspace(-52.5, 52.5, 8)

    def __init__(self, world, cfg, dt=0.05):
        from sim.world import Pose
        self.world, self.cfg, self.dt = world, cfg, dt
        sx, sy, sth = world.arena["start"]
        self.pose = Pose(sx, sy, sth)
        self.t = 0.0
        self.mode, self.v, self.w, self.speed = "stop", 0.0, 0.0, 0.0
        self.turn_left = 0.0
        self.dist = 0.0
        self.line_bits = 0
        self.arm_until = {"L": 0.0, "R": 0.0}
        self.arm_q = {"L": None, "R": None}
        self.finger = {"L": 0.0, "R": 0.0}
        self.held = {"L": None, "R": None}
        self.events = collections.deque(maxlen=100)
        self.trail = collections.deque(maxlen=4000)
        self.estop = False

    def now(self):
        return self.t

    def follow(self, speed):
        self.mode, self.speed = "follow", float(speed)

    def vel(self, v, w):
        self.mode, self.v, self.w = "vel", float(v), float(w)

    def stop(self):
        self.mode, self.v, self.w = "stop", 0.0, 0.0

    def turn(self, deg):
        self.mode, self.turn_left = "turn", math.radians(deg)

    def turning(self):
        return self.mode == "turn"

    def arm(self, side, q, finger, ms):
        self.arm_q[side] = dict(q)
        self.arm_until[side] = self.t + ms / 1000.0
        closing = finger < self.finger[side] - 1.0
        opening = finger > self.finger[side] + 1.0
        self.finger[side] = finger
        tx, ty, tz = Arm(side).fk(q)["tcp"]
        wx, wy = self.pose.to_world(tx, ty)
        if closing and self.held[side] is None:
            for b in self.world.bottles:
                if not b["picked"] and math.hypot(b["xy"][0] - wx, b["xy"][1] - wy) < 15.0 and tz < 90:
                    b["picked"] = True
                    self.held[side] = b
                    self.events.append(("GRABBED", side))
        if opening and self.held[side] is not None:
            b = self.held[side]
            b["xy"] = (wx, wy)
            b["dropped_at"] = (wx, wy)
            self.held[side] = None
            self.events.append(("RELEASED", side))

    def arm_busy(self, side):
        return self.t < self.arm_until[side]

    def _rls(self):
        bits, ys = 0, []
        for i, y in enumerate(self.RLS):
            p = self.pose.to_world(110.0, y)
            if self.world.line_dist(p) <= self.world.arena["line_width"] / 2 + 2:
                bits |= 1 << (7 - i)
                ys.append(y)
        return bits, ys

    def step(self):
        dt = self.dt
        self.line_bits, ys = self._rls()
        v, w = 0.0, 0.0
        if self.mode == "follow":
            v = self.speed
            w = 0.035 * float(np.mean(ys)) if ys else 0.0
        elif self.mode == "vel":
            v, w = self.v, self.w
        elif self.mode == "turn":
            step = math.copysign(min(abs(self.turn_left), 1.6 * dt), self.turn_left)
            self.pose.th += step
            self.turn_left -= step
            if abs(self.turn_left) < 1e-6:
                self.mode = "stop"
                self.events.append(("TURN_DONE", ""))
        if self.mode != "turn":
            w = max(-2.0, min(2.0, w))
            self.pose.th += w * dt
            self.pose.x += v * dt * math.cos(self.pose.th)
            self.pose.y += v * dt * math.sin(self.pose.th)
            self.dist += v * dt
        for s in "LR":
            if self.held[s] is not None and self.arm_q[s] is not None:
                tx, ty, _ = Arm(s).fk(self.arm_q[s])["tcp"]
                self.held[s]["xy"] = self.pose.to_world(tx, ty)
        self.trail.append((self.pose.x, self.pose.y))
        self.t += dt

    def telemetry(self):
        return {"line_seen": self.line_bits != 0, "line_bits": self.line_bits,
                "junction": bin(self.line_bits).count("1") >= 6, "dist_mm": self.dist,
                "heading_rad": self.pose.th, "estop": self.estop, "battery_v": 11.8,
                "arm_busy": {s: self.arm_busy(s) for s in "LR"}}

    def camera(self, ground):
        return self.world.camera_image(self.pose, ground)

    def lidar(self):
        return self.world.lidar(self.pose, self.cfg.lidar.x_mm)

    def pop_events(self):
        out = list(self.events)
        self.events.clear()
        return out


class EspRobot:
    def __init__(self, link, cfg):
        self.link, self.cfg = link, cfg
        self.t0 = time.monotonic()
        self.seen = 0

    def now(self):
        return time.monotonic() - self.t0

    def follow(self, speed):
        self.link.follow(speed)

    def vel(self, v, w):
        self.link.vel(v, w)

    def stop(self):
        self.link.stop()

    def turn(self, deg):
        self.link.turn(deg)

    def turning(self):
        t = self.link.tel
        return bool(t and t.flag(1 << 7))

    def arm(self, side, q, finger, ms):
        self.link.arm(side, q["yaw"], q["sh"], q["el"], q["wr"], finger, ms)

    def arm_busy(self, side):
        t = self.link.tel
        return bool(t and t.flag(1 << (5 if side == "L" else 6)))

    def step(self):
        time.sleep(0.05)

    def telemetry(self):
        t = self.link.tel
        if t is None:
            return {"line_seen": False, "line_bits": 0, "junction": False, "dist_mm": 0.0, "heading_rad": 0.0,
                    "estop": False, "battery_v": 0.0, "arm_busy": {"L": False, "R": False}}
        return {"line_seen": t.flag(1 << 3), "line_bits": t.line_bits, "junction": t.flag(1 << 4),
                "dist_mm": sum(t.enc) / 4.0 / self.cfg.robot.enc_ticks_per_mm, "heading_rad": math.radians(t.heading_deg),
                "estop": t.flag(1), "battery_v": t.battery_v, "arm_busy": {s: self.arm_busy(s) for s in "LR"}}

    def pop_events(self):
        evs = list(self.link.events)
        new = [(e["name"], e["arg"]) for e in evs if e["n"] > self.seen]
        if evs:
            self.seen = evs[-1]["n"]
        return new
