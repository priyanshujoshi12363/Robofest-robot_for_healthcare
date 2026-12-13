import json
import math
import os
from dataclasses import dataclass

from arm.kinematics import Arm, Unreachable, plan_pick

PICK_SPOT = {"L": (265.5, -88.0), "R": (265.5, 88.0)}
ZONE_DX = (210.0, 330.0)
ZONE_DY = (-150.0, 150.0)
TURN_COST_MM_PER_DEG = 3.0
MIN_TURN_DEG = 2.0
MIN_DRIVE_MM = 10.0


@dataclass
class Approach:
    arm: str
    turn_deg: float
    drive_mm: float
    bottle_after: tuple
    cost: float


def in_zone(side, xy):
    bx, by = Arm(side).base_xy()
    dx, dy = xy[0] - bx, xy[1] - by
    return ZONE_DX[0] <= dx <= ZONE_DX[1] and ZONE_DY[0] <= dy <= ZONE_DY[1]


def bottle_after(xy, turn_deg, drive_mm):
    t = math.radians(turn_deg)
    x, y = xy
    xr = math.cos(t) * x + math.sin(t) * y
    yr = -math.sin(t) * x + math.cos(t) * y
    return xr - drive_mm, yr


def solve_move(xy, target):
    rho = math.hypot(*xy)
    tx, ty = target
    if rho < abs(ty) + 1e-9:
        return None
    phi = math.atan2(xy[1], xy[0])
    theta = phi - math.asin(ty / rho)
    theta = math.atan2(math.sin(theta), math.cos(theta))
    xr, _ = bottle_after(xy, math.degrees(theta), 0.0)
    return math.degrees(theta), xr - tx


def plan_approach(bottle_xy, free_arms=("L", "R"), dia=40.0, height=124.0):
    options = []
    for side in free_arms:
        if in_zone(side, bottle_xy):
            try:
                plan_pick(Arm(side), bottle_xy, dia, height)
                options.append(Approach(side, 0.0, 0.0, tuple(bottle_xy), 0.0))
                continue
            except Unreachable:
                pass
        mv = solve_move(bottle_xy, PICK_SPOT[side])
        if mv is None:
            continue
        turn, drive = mv
        if abs(turn) < MIN_TURN_DEG and in_zone(side, bottle_after(bottle_xy, 0.0, bottle_xy[0] - PICK_SPOT[side][0])):
            turn = 0.0
            drive = bottle_xy[0] - PICK_SPOT[side][0]
        if abs(drive) < MIN_DRIVE_MM:
            drive = 0.0
        after = bottle_after(bottle_xy, turn, drive)
        cost = abs(turn) * TURN_COST_MM_PER_DEG + abs(drive) + (200.0 if drive < 0 else 0.0)
        options.append(Approach(side, round(turn, 2), round(drive, 1), (round(after[0], 1), round(after[1], 1)), round(cost, 1)))
    options.sort(key=lambda o: o.cost)
    return options


MAP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pick_map.json")
SIDE_MAX_DX = 149.0


@dataclass
class LineApproach:
    arm: str
    pivot_180: bool
    drive_mm: float
    bottle_after: tuple
    mode: str
    cost: float


def _load_map():
    data = json.load(open(MAP_FILE))
    out = {}
    for side in "LR":
        by_dx = {}
        for dx, dy in data["ok"][side]:
            by_dx.setdefault(dx, []).append(dy)
        bad = {(dx, dy) for dx, dy in data["bad"][side]}
        runs = {}
        for dx, dys in by_dx.items():
            dys = sorted(dys)
            iv = [[dys[0], dys[0]]]
            for d in dys[1:]:
                if d - iv[-1][1] <= 31.0 and not any(b[0] == dx and iv[-1][1] < b[1] < d for b in bad):
                    iv[-1][1] = d
                else:
                    iv.append([d, d])
            runs[dx] = iv
        out[side] = runs
    return out


PICK_MAP = _load_map()


def allowed_dx(side, dy, tol=5.0):
    res = []
    for dx, iv in PICK_MAP[side].items():
        for a, b in iv:
            if a - tol <= dy <= b + tol:
                inner = a + 10.0 <= dy <= b - 10.0 or a == b
                res.append((dx, inner))
                break
    return sorted(res)


def plan_on_line(bottle_xy, free_arms=("L", "R")):
    opts = []
    for pivot in (False, True):
        xy = (-bottle_xy[0], -bottle_xy[1]) if pivot else tuple(bottle_xy)
        for side in free_arms:
            bx, by = Arm(side).base_xy()
            dy = xy[1] - by
            cand = allowed_dx(side, dy)
            dxs = {d for d, _ in cand}
            for dx, inner in cand:
                edge = (dx - 30.0) not in dxs or (dx + 30.0) not in dxs
                drive = xy[0] - (bx + dx)
                after = (bx + dx, xy[1])
                try:
                    plan_pick(Arm(side), after)
                except Unreachable:
                    continue
                cost = abs(drive) + (400.0 if pivot else 0.0) + (150.0 if drive < 0 else 0.0) + (60.0 if edge else 0.0) + (0.0 if inner else 40.0)
                opts.append(LineApproach(side, pivot, round(drive, 1), (round(after[0], 1), round(after[1], 1)),
                                         "side" if dx <= SIDE_MAX_DX else "front", round(cost, 1)))
    opts.sort(key=lambda o: o.cost)
    return opts
