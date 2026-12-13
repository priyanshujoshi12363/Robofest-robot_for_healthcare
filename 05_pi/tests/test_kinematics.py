import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arm.kinematics import (BOTTLE_SEAT, L1, L2, LIMITS, PARK, READY, WRIST, Arm, Unreachable, plan_pick,
                            plan_place)


def close(a, b, tol=1e-6):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def test_link_lengths_from_cad():
    assert abs(L1 - 143.98) < 0.01 and abs(L2 - 166.0) < 0.01


def test_park_matches_cad():
    arm = Arm("L")
    f = arm.fk(PARK)
    wx, wy, wz = arm.robot_to_cad(f["wrist"])
    assert abs(wy - WRIST[0]) < 1e-9 and abs(wz - WRIST[1]) < 1e-9
    tx, ty, tz = arm.robot_to_cad(f["tcp"])
    assert close((tx, ty, tz), (BOTTLE_SEAT[40][0], BOTTLE_SEAT[40][1], 167.1), 1e-9)
    assert abs(f["palm_deg"]) < 1e-9 and abs(arm.fk(READY)["palm_deg"]) < 1e-9


def test_right_arm_is_mirror():
    for q in (PARK, READY, {"yaw": 30.0, "sh": 60.0, "el": -100.0, "wr": 40.0}):
        tl = Arm.robot_to_cad(Arm("L").fk(q)["tcp"])
        tr = Arm.robot_to_cad(Arm("R").fk(q)["tcp"])
        assert close((tr[0], tr[1], tr[2]), (300.0 - tl[0], tl[1], tl[2]), 1e-6)
    assert Arm("L").base_xy()[1] == -Arm("R").base_xy()[1]


def test_ik_inverts_fk_everywhere():
    rnd = random.Random(1)
    n = 0
    for _ in range(4000):
        side = rnd.choice("LR")
        dia = rnd.choice([30.0, 35.0, 40.0, 42.5, 50.0])
        q = {k: rnd.uniform(*LIMITS[k]) for k in ("yaw", "sh", "el")}
        q["wr"] = -(q["sh"] + q["el"])
        if not LIMITS["wr"][0] <= q["wr"] <= LIMITS["wr"][1] or q["el"] > -5:
            continue
        arm = Arm(side)
        lat, fwd_tcp = arm.seat(dia)
        reach = L1 * math.cos(math.radians(q["sh"])) + L2 * math.cos(math.radians(q["sh"] + q["el"])) + fwd_tcp
        if reach <= abs(lat) + 1.0:
            continue
        p = arm.fk(q, dia)["tcp"]
        q2 = arm.ik(p, dia)
        assert close([q[k] for k in q], [q2[k] for k in q], 1e-6), (q, q2)
        assert close(arm.fk(q2, dia)["tcp"], p, 1e-6)
        n += 1
    assert n > 1500


def test_unreachable():
    arm = Arm("L")
    for p in ((900.0, 0.0, 0.0), arm.base_xy() + (100.0,)):
        try:
            arm.ik(p)
            assert False
        except Unreachable:
            pass


def test_pick_and_place_plans_hit_targets():
    for side in "LR":
        arm = Arm(side)
        bx, by = arm.base_xy()
        target = (bx + 230.0, by)
        for wp in plan_pick(arm, target) + plan_place(arm, (bx + 200.0, by + 40.0 * (1 if side == "L" else -1))):
            if wp.tcp is None:
                continue
            f = arm.fk(wp.q)
            assert close(f["tcp"], wp.tcp, 1e-6)
            assert abs(f["palm_deg"]) < 1e-9
            for k, (lo, hi) in LIMITS.items():
                assert lo - 1e-6 <= wp.q[k] <= hi + 1e-6
            assert wp.ms >= 150


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted((n, f) for n, f in globals().items() if n.startswith("test_")):
        try:
            fn()
            print("PASS", name)
        except Exception as e:
            failed += 1
            print("FAIL", name, repr(e))
    sys.exit(1 if failed else 0)
