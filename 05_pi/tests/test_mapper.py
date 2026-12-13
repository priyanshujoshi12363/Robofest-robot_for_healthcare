import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lidar.mapper import Mapper

WALLS = [((-2000, -1500), (2500, -1500)), ((2500, -1500), (2500, 1500)), ((2500, 1500), (-2000, 1500)),
         ((-2000, 1500), (-2000, -1500)), ((600, -300), (1000, -300)), ((1000, -300), (1000, 200)),
         ((1000, 200), (600, 200)), ((600, 200), (600, -300)), ((-900, 700), (-500, 1100))]


def cast(pose, rng):
    angles = np.radians(np.arange(0, 360, 1.0))
    out = []
    for a in angles:
        th = pose[2] + a
        dx, dy = math.cos(th), math.sin(th)
        best = 12000.0
        for (x1, y1), (x2, y2) in WALLS:
            ex, ey = x2 - x1, y2 - y1
            den = dx * ey - dy * ex
            if abs(den) < 1e-9:
                continue
            t = ((x1 - pose[0]) * ey - (y1 - pose[1]) * ex) / den
            u = ((x1 - pose[0]) * dy - (y1 - pose[1]) * dx) / den
            if t > 0 and 0 <= u <= 1:
                best = min(best, t)
        out.append(best + rng.normal(0, 8))
    return angles, np.array(out)


def trajectory():
    poses = []
    for i in range(60):
        poses.append((-1200 + i * 25.0, -800 + i * 5.0, math.radians(i * 0.8)))
    for i in range(50):
        poses.append((300 - i * 20.0, -500 + i * 30.0, math.radians(48 + i * 2.0)))
    return poses


def main():
    rng = np.random.default_rng(1)
    m = Mapper(size_m=10.0)
    worst, t = 0.0, 0.0
    for p in trajectory():
        a, d = cast(p, rng)
        t0 = time.perf_counter()
        m.update(a, d)
        t += time.perf_counter() - t0
        est = m.pose
        start = trajectory()[0]
        c, s = math.cos(-start[2]), math.sin(-start[2])
        rx, ry = p[0] - start[0], p[1] - start[1]
        truth = (c * rx - s * ry, s * rx + c * ry)
        worst = max(worst, math.hypot(est[0] - truth[0], est[1] - truth[1]))
    heading_err = abs(math.degrees(m.pose[2] - (trajectory()[-1][2] - trajectory()[0][2])))
    print("scans %d  worst position error %.0f mm  final heading error %.1f deg  %.0f ms/scan" % (
        m.scans, worst, heading_err, 1000 * t / len(trajectory())))
    ok = m.scans == len(trajectory()) and worst < 80 and heading_err < 2.0
    print("PASS" if ok else "FAIL")
    return ok and person_test()


def person_test():
    rng = np.random.default_rng(2)
    m = Mapper(size_m=10.0)
    pose = (-1200.0, -800.0, 0.0)
    for _ in range(15):
        m.update(*cast(pose, rng))
    spot = np.array([[800.0, 0.0]])
    cell = m.to_cell(spot).round().astype(int)[0]
    win = lambda: m.L[cell[1] - 1:cell[1] + 2, cell[0] - 1:cell[0] + 2]
    before = win().max()
    person = [((-420, -820), (-380, -780)), ((-420, -780), (-380, -820))]
    WALLS.extend(person)
    m.update(*cast(pose, rng))
    seen = win().max()
    for _ in person:
        WALLS.pop()
    cleared = None
    for k in range(1, 20):
        m.update(*cast(pose, rng))
        if win().max() < -0.5:
            cleared = k
            break
    ok = before < -0.5 and seen > 0.5 and cleared is not None and cleared <= 10
    print("person test: clear %.1f -> person %.1f after 1 scan -> clear again after %s scans  %s" % (
        before, seen, cleared, "PASS" if ok else "FAIL"))
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
