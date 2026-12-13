import json
import math
import os
import sys
import time

import FreeCAD as App
import Mesh
import Part

ROOT = os.environ.get("MEDIBOT_PI", "D:/robo_fest/05_pi")
sys.path.insert(0, ROOT)

from arm.kinematics import (BOTTLE_SEAT, CLAW_Z, ELBOW, FINGER_OPEN, PARK, READY, SHOULDER, WRIST, Arm, Unreachable,
                            plan_pick)

CAD = os.environ.get("MEDIBOT_CAD", "D:/robo_fest/cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd")
OUT = os.environ.get("MEDIBOT_OUT", "D:/robo_fest/05_pi/logs/cad_pick_check.json")
MODE = os.environ.get("MEDIBOT_MODE", "grid")
BOTTLE_DIA = float(os.environ.get("MEDIBOT_DIA", "40"))
BOTTLE_H = 124.0
GROUND = -5.0
V = App.Vector

GROUPS = {"yaw": ["YawShoulder", "ShoulderMG996R"],
          "sh": ["UpperHorn", "UpperIdler", "UpperSpacer1", "UpperSpacer2", "ElbowMG996R"],
          "el": ["Forearm", "WristMG90S", "GripperMG90S", "CableDrum"],
          "wr": ["VThumbPalm", "Camera"], "fi": ["CableFinger"]}
SIDE = {"L": dict(prefix="Left", x=62.0, finger=(75.0, 75.0), sgn=1),
        "R": dict(prefix="Right", x=238.0, finger=(225.0, 75.0), sgn=-1)}


def solid_of(o):
    if o.TypeId.startswith("Mesh"):
        bb = o.Mesh.BoundBox
        if o.Label.startswith("Tyre"):
            r = max(bb.YLength, bb.ZLength) / 2.0
            return Part.makeCylinder(r, bb.XLength, V(bb.XMin, bb.Center.y, bb.Center.z), V(1, 0, 0))
        if o.Label.startswith("Rim"):
            return None
        return Part.makeBox(bb.XLength, bb.YLength, bb.ZLength, V(bb.XMin, bb.YMin, bb.ZMin))
    return o.Shape.copy()


def pitch(axis_yz, deg):
    return App.Placement(V(0, axis_yz[0], axis_yz[1]), App.Rotation(V(-1, 0, 0), deg)).multiply(
        App.Placement(V(0, -axis_yz[0], -axis_yz[1]), App.Rotation()))


def chain(side, q, finger):
    s = SIDE[side]
    x = s["x"]
    yaw = App.Placement(V(x, 150.0, 0), App.Rotation(V(0, 0, 1), s["sgn"] * q["yaw"])).multiply(
        App.Placement(V(-x, -150.0, 0), App.Rotation()))
    tsh = yaw.multiply(pitch(SHOULDER, q["sh"] - PARK["sh"]))
    tel = tsh.multiply(pitch(ELBOW, q["el"] - PARK["el"]))
    twr = tel.multiply(pitch(WRIST, q["wr"] - PARK["wr"]))
    fx, fy = s["finger"]
    tfi = twr.multiply(App.Placement(V(fx, fy, 0), App.Rotation(V(0, 0, 1), s["sgn"] * finger)).multiply(
        App.Placement(V(-fx, -fy, 0), App.Rotation())))
    return {"yaw": yaw, "sh": tsh, "el": tel, "wr": twr, "fi": tfi}


class Scene:
    def __init__(self):
        self.doc = App.openDocument(CAD)
        self.base = {}
        for o in self.doc.Objects:
            if (o.TypeId.startswith("Mesh") or (hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Volume > 0)):
                s = solid_of(o)
                if s is not None:
                    self.base[o.Label] = s
        self.floor = Part.makeBox(2000, 2000, 50, V(-850, -850, GROUND - 50))
        self.designed = {}
        for side in "LR":
            self.designed[side] = set(self.hits(side, PARK, 0.0, None, use_designed=False))

    def moving(self, side):
        p = SIDE[side]["prefix"]
        return {p + n: g for g, names in GROUPS.items() for n in names if p + n in self.base}

    def posed(self, side, q, finger):
        T = chain(side, q, finger)
        out = {}
        for lab, g in self.moving(side).items():
            s = self.base[lab].copy()
            s.transformShape(T[g].toMatrix())
            out[lab] = s
        return out, T

    def bottle(self, center_cad):
        r = BOTTLE_DIA / 2.0
        b = Part.makeCylinder(r, 100.0, V(center_cad[0], center_cad[1], GROUND))
        b = b.fuse(Part.makeCylinder(12.0, 24.0, V(center_cad[0], center_cad[1], GROUND + 100.0)))
        return b

    def seat_world(self, side, T, dia):
        sx, sy = BOTTLE_SEAT[min(BOTTLE_SEAT, key=lambda k: abs(k - dia))]
        if side == "R":
            sx = 300.0 - sx
        return T["wr"].multVec(V(sx, sy, CLAW_Z))

    def hits(self, side, q, finger, bottle, use_designed=True, bottle_free=(), held=None):
        parts, T = self.posed(side, q, finger)
        mov = set(parts)
        found = []
        static = {k: v for k, v in self.base.items() if k not in mov}
        for a, sa in parts.items():
            ba = sa.BoundBox
            if ba.ZMin < GROUND + 0.5 and sa.common(self.floor).Volume > 0.5:
                found.append((a, "FLOOR"))
            for b, sb in static.items():
                if not ba.intersect(sb.BoundBox):
                    continue
                if use_designed and (a, b) in self.designed[side]:
                    continue
                try:
                    if sa.common(sb).Volume > 0.5:
                        found.append((a, b))
                except Exception:
                    found.append((a, b + "?"))
            if bottle is not None and a not in bottle_free and ba.intersect(bottle.BoundBox):
                if sa.common(bottle).Volume > 0.5:
                    found.append((a, "BOTTLE"))
        if held is not None:
            hb = held.copy()
            hb.transformShape(T["wr"].toMatrix())
            for b, sb in list(static.items()) + [("FLOOR", self.floor)]:
                if hb.BoundBox.intersect(sb.BoundBox) and hb.common(sb).Volume > 0.5:
                    found.append(("HELD_BOTTLE", b))
        return found


def lerp(a, b, t):
    return {k: a[k] + t * (b[k] - a[k]) for k in a}


def check_pick(scene, side, xy, steps=3):
    arm = Arm(side)
    try:
        plan = plan_pick(arm, xy, BOTTLE_DIA, BOTTLE_H)
    except Unreachable as e:
        return {"ok": False, "reason": "IK: " + str(e)}
    target = arm.robot_to_cad((xy[0], xy[1], 0.0))
    bottle = scene.bottle(target)
    pre = PARK
    pre_f = 0.0
    problems = []
    worst_err = 0.0
    held = None
    p = SIDE[side]["prefix"]
    grip_free = (p + "VThumbPalm", p + "CableFinger")
    for wp in plan:
        for i in range(1, steps + 1):
            t = i / float(steps)
            q = lerp(pre, wp.q, t)
            f = pre_f + t * (wp.finger - pre_f)
            if held is None:
                free = grip_free if wp.name in ("grip", "lift") else ()
                hs = scene.hits(side, q, f, bottle, bottle_free=free)
            else:
                hs = scene.hits(side, q, f, None, held=held)
            for h in hs:
                problems.append({"wp": wp.name, "t": round(t, 2), "hit": list(h)})
        if wp.tcp is not None:
            _, T = scene.posed(side, wp.q, wp.finger)
            s = scene.seat_world(side, T, BOTTLE_DIA)
            want = arm.robot_to_cad(wp.tcp)
            worst_err = max(worst_err, math.dist((s.x, s.y, s.z), want))
        if wp.name == "grip":
            _, T = scene.posed(side, wp.q, wp.finger)
            held = bottle.copy()
            held.transformShape(T["wr"].inverse().toMatrix())
        pre, pre_f = wp.q, wp.finger
    return {"ok": not problems, "tcp_err_mm": round(worst_err, 4), "problems": problems[:12], "n_problems": len(problems),
            "waypoints": [{"name": w.name, "q": {k: round(v, 2) for k, v in w.q.items()}, "finger": w.finger, "ms": w.ms} for w in plan]}


def self_test(scene):
    arm = Arm("L")
    bx, by = arm.base_xy()
    floor_q = {"yaw": 0.0, "sh": -5.0, "el": -40.0, "wr": 45.0}
    floor_hits = [h for h in scene.hits("L", floor_q, 0.0, None) if h[1] == "FLOOR"]
    q = arm.ik((bx + 230.0, by, 40.0), BOTTLE_DIA)
    off = scene.bottle(arm.robot_to_cad((bx + 230.0 - 15.0, by, 0.0)))
    bottle_hits = [h for h in scene.hits("L", q, FINGER_OPEN, off) if h[1] == "BOTTLE"]
    centred = scene.bottle(arm.robot_to_cad((bx + 230.0, by, 0.0)))
    clean = [h for h in scene.hits("L", q, FINGER_OPEN, centred) if h[1] == "BOTTLE"]
    tower_q = {"yaw": 95.0, "sh": 60.0, "el": -60.0, "wr": 0.0}
    tower_hits = scene.hits("L", tower_q, 0.0, None)
    return {"floor_detected": bool(floor_hits), "offset_bottle_detected": bool(bottle_hits),
            "centred_bottle_clear": not clean, "inward_swing_hits": sorted(set(h[1] for h in tower_hits))}


def main():
    t0 = time.time()
    scene = Scene()
    if MODE == "selftest":
        r = self_test(scene)
        r["seconds"] = round(time.time() - t0, 1)
        json.dump(r, open(OUT, "w"), indent=1)
        return
    res = {"designed_contacts": {k: sorted(map(list, v)) for k, v in scene.designed.items()}, "bottle_dia": BOTTLE_DIA, "picks": []}
    sides = os.environ.get("MEDIBOT_SIDES", "LR")
    for side in sides:
        arm = Arm(side)
        bx, by = arm.base_xy()
        if MODE == "one":
            pts = [(bx + 230.0, by)]
        elif MODE == "gap":
            out = -1.0 if side == "L" else 1.0
            pts = [(bx + dx, by + out * 150.0) for dx in (210.0, 240.0, 270.0, 300.0)]
            pts += [(bx + dx, by + out * lat) for dx in (0.0, 30.0, 60.0, 90.0, 120.0) for lat in (135.0,)]
            pts += [(bx + dx, by + out * 150.0) for dx in (90.0, 120.0)]
        elif MODE == "side":
            out = -1.0 if side == "L" else 1.0
            pts = [(bx + dx, by + out * lat) for dx in (-60.0, -30.0, 0.0, 30.0, 60.0) for lat in [120.0 + 30.0 * i for i in range(9)]]
        else:
            step = float(os.environ.get("MEDIBOT_STEP", "30"))
            pts = [(bx + dx, by + dy) for dx in [150.0 + step * i for i in range(int(round(240 / step)) + 1)]
                   for dy in [-120.0 + step * j for j in range(int(round(240 / step)) + 1)]]
        for xy in pts:
            r = check_pick(scene, side, xy)
            r.update({"side": side, "x": round(xy[0], 1), "y": round(xy[1], 1), "dx": round(xy[0] - bx, 1), "dy": round(xy[1] - by, 1)})
            res["picks"].append(r)
            with open(OUT + ".progress", "a") as f:
                f.write("%s %6.1f %6.1f %s %s\n" % (side, r["dx"], r["dy"], "OK" if r["ok"] else "--", r.get("reason", r.get("n_problems", ""))))
    res["seconds"] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)


main()
