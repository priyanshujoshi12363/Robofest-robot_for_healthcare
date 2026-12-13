import math
from dataclasses import dataclass, field

CAD_CENTER_X = 150.0
CAD_CENTER_Y = 145.5
CAD_GROUND_Z = -5.0

YAW_X = 62.0
YAW_Y = 150.0
SHOULDER = (150.0, 108.1)
ELBOW = (272.1, 184.4)
WRIST = (107.0, 167.1)
CLAW_Z = 167.1
L1 = math.hypot(ELBOW[0] - SHOULDER[0], ELBOW[1] - SHOULDER[1])
L2 = math.hypot(WRIST[0] - ELBOW[0], WRIST[1] - ELBOW[1])

BOTTLE_SEAT = {30: (65.6, 54.8), 35: (67.2, 51.5), 40: (68.4, 48.8), 45: (72.2, 46.0), 50: (72.6, 43.5)}
FINGER_GRIP = {30: -22.25, 35: -13.25, 40: -7.0, 45: 4.75, 50: 7.25}
FINGER_OPEN = 14.0
FINGER_SQUEEZE = 3.0

_SH_PARK = math.degrees(math.atan2(ELBOW[1] - SHOULDER[1], -(ELBOW[0] - SHOULDER[0])))
_FA_PARK = math.degrees(math.atan2(WRIST[1] - ELBOW[1], -(WRIST[0] - ELBOW[0])))
PARK = {"yaw": 0.0, "sh": _SH_PARK, "el": _FA_PARK - _SH_PARK, "wr": -_FA_PARK}
READY = {"yaw": 0.0, "sh": 75.0, "el": -115.0, "wr": 40.0}
LIMITS = {"yaw": (-95.0, 95.0), "sh": (-5.0, 150.0), "el": (-160.0, 0.0), "wr": (-90.0, 95.0)}


class Unreachable(ValueError):
    pass


def _interp(table, dia):
    keys = sorted(table)
    if dia <= keys[0]:
        return table[keys[0]]
    if dia >= keys[-1]:
        return table[keys[-1]]
    for a, b in zip(keys, keys[1:]):
        if a <= dia <= b:
            t = (dia - a) / float(b - a)
            va, vb = table[a], table[b]
            if isinstance(va, tuple):
                return tuple(x + t * (y - x) for x, y in zip(va, vb))
            return va + t * (vb - va)


@dataclass
class Waypoint:
    name: str
    q: dict
    finger: float
    ms: int
    tcp: tuple = field(default=None)


class Arm:
    def __init__(self, side):
        if side not in ("L", "R"):
            raise ValueError("side must be 'L' or 'R'")
        self.side = side

    @staticmethod
    def robot_to_cad(p):
        x, y, z = p
        return CAD_CENTER_X + y, CAD_CENTER_Y - x, CAD_GROUND_Z + z

    @staticmethod
    def cad_to_robot(c):
        cx, cy, cz = c
        return CAD_CENTER_Y - cy, cx - CAD_CENTER_X, cz - CAD_GROUND_Z

    def _to_canon(self, p_robot):
        cx, cy, cz = self.robot_to_cad(p_robot)
        return (2 * CAD_CENTER_X - cx if self.side == "R" else cx), cy, cz

    def _from_canon(self, c):
        cx, cy, cz = c
        return self.cad_to_robot(((2 * CAD_CENTER_X - cx) if self.side == "R" else cx, cy, cz))

    def base_xy(self):
        return self._from_canon((YAW_X, YAW_Y, 0.0))[:2]

    @staticmethod
    def seat(dia):
        sx, sy = _interp(BOTTLE_SEAT, dia)
        return sx - YAW_X, WRIST[0] - sy

    @staticmethod
    def finger_grip(dia):
        return _interp(FINGER_GRIP, dia) - FINGER_SQUEEZE

    def fk(self, q, dia=40.0):
        lat, fwd_tcp = self.seat(dia)
        a1 = math.radians(q["sh"])
        a2 = math.radians(q["sh"] + q["el"])
        p = math.radians(q["sh"] + q["el"] + q["wr"])
        u_el = L1 * math.cos(a1)
        v_el = L1 * math.sin(a1)
        u_wr = u_el + L2 * math.cos(a2)
        v_wr = v_el + L2 * math.sin(a2)
        dz = CLAW_Z - WRIST[1]
        u_t = u_wr + fwd_tcp * math.cos(p) - dz * math.sin(p)
        v_t = v_wr + fwd_tcp * math.sin(p) + dz * math.cos(p)
        phi = math.radians(q["yaw"])

        def cad(u, v, e):
            return (YAW_X + e * math.cos(phi) + u * math.sin(phi), YAW_Y + e * math.sin(phi) - u * math.cos(phi), SHOULDER[1] + v)

        return {
            "tcp": self._from_canon(cad(u_t, v_t, lat)),
            "wrist": self._from_canon(cad(u_wr, v_wr, 0.0)),
            "elbow": self._from_canon(cad(u_el, v_el, 0.0)),
            "palm_deg": q["sh"] + q["el"] + q["wr"],
        }

    def ik(self, p_robot, dia=40.0, palm_deg=0.0, check_limits=True):
        lat, fwd_tcp = self.seat(dia)
        cx, cy, cz = self._to_canon(p_robot)
        dx, dy = cx - YAW_X, cy - YAW_Y
        d2 = dx * dx + dy * dy
        if d2 <= lat * lat:
            raise Unreachable("target too close to the base axis")
        r = math.sqrt(d2 - lat * lat)
        phi = math.atan2(dy, dx) - math.atan2(-r, lat)
        phi = math.atan2(math.sin(phi), math.cos(phi))
        p = math.radians(palm_deg)
        dz = CLAW_Z - WRIST[1]
        u = r - (fwd_tcp * math.cos(p) - dz * math.sin(p))
        v = (cz - SHOULDER[1]) - (fwd_tcp * math.sin(p) + dz * math.cos(p))
        c = (u * u + v * v - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        if c > 1.0 or c < -1.0:
            raise Unreachable("target out of reach (%.0f mm from shoulder, max %.0f)" % (math.hypot(u, v), L1 + L2))
        el = -math.acos(c)
        sh = math.atan2(v, u) - math.atan2(L2 * math.sin(el), L1 + L2 * math.cos(el))
        q = {"yaw": math.degrees(phi), "sh": math.degrees(sh), "el": math.degrees(el)}
        q["wr"] = palm_deg - q["sh"] - q["el"]
        if q["sh"] > 180:
            q["sh"] -= 360
        if q["sh"] < -180:
            q["sh"] += 360
        if check_limits:
            for k, (lo, hi) in LIMITS.items():
                if not lo - 1e-6 <= q[k] <= hi + 1e-6:
                    raise Unreachable("%s %.1f deg outside %.0f..%.0f" % (k, q[k], lo, hi))
        return q


def move_ms(a, b, deg_per_s=90.0, min_ms=250):
    worst = max(abs(a[k] - b[k]) for k in ("yaw", "sh", "el", "wr"))
    return int(max(min_ms, 1000.0 * worst / deg_per_s))


def grip_height(height):
    return max(25.0, min(60.0, 0.4 * height))


def plan_pick(arm, bottle_xy, dia=40.0, height=114.0, start=None, clearance=20.0, step=15.0):
    x, y = bottle_xy
    z_grip = grip_height(height)
    z_above = height + clearance
    opn, grp = FINGER_OPEN, arm.finger_grip(dia)
    start = dict(start or PARK)
    plan = [Waypoint("ready", dict(READY), 0.0, move_ms(start, READY))]
    q_above = arm.ik((x, y, z_above), dia)
    plan.append(Waypoint("above", q_above, opn, move_ms(READY, q_above), (x, y, z_above)))
    z, prev = z_above, q_above
    while z - step > z_grip:
        z -= step
        q = arm.ik((x, y, z), dia)
        plan.append(Waypoint("descend", q, opn, move_ms(prev, q, 40.0, 150), (x, y, z)))
        prev = q
    q_grip = arm.ik((x, y, z_grip), dia)
    plan.append(Waypoint("at_bottle", q_grip, opn, move_ms(prev, q_grip, 40.0, 150), (x, y, z_grip)))
    plan.append(Waypoint("grip", q_grip, grp, 500, (x, y, z_grip)))
    z_lift = z_grip + 40.0
    q_lift = arm.ik((x, y, z_lift), dia)
    plan.append(Waypoint("lift", q_lift, grp, move_ms(q_grip, q_lift, 40.0), (x, y, z_lift)))
    return plan


def plan_place(arm, target_xy, dia=40.0, height=114.0, surface_z=0.0, start=None, clearance=20.0, step=15.0):
    x, y = target_xy
    z_grip = surface_z + grip_height(height)
    z_above = z_grip + 40.0
    opn, grp = FINGER_OPEN, arm.finger_grip(dia)
    start = dict(start or READY)
    q_above = arm.ik((x, y, z_above), dia)
    plan = [Waypoint("over_drop", q_above, grp, move_ms(start, q_above, 60.0), (x, y, z_above))]
    z, prev = z_above, q_above
    while z - step > z_grip:
        z -= step
        q = arm.ik((x, y, z), dia)
        plan.append(Waypoint("lower", q, grp, move_ms(prev, q, 40.0, 150), (x, y, z)))
        prev = q
    q_down = arm.ik((x, y, z_grip), dia)
    plan.append(Waypoint("set_down", q_down, grp, move_ms(prev, q_down, 40.0, 150), (x, y, z_grip)))
    plan.append(Waypoint("release", q_down, opn, 400, (x, y, z_grip)))
    z_up = surface_z + height + clearance
    q_up = arm.ik((x, y, z_up), dia)
    plan.append(Waypoint("clear", q_up, opn, move_ms(q_down, q_up, 40.0), (x, y, z_up)))
    plan.append(Waypoint("ready", dict(READY), 0.0, move_ms(q_up, READY)))
    return plan
