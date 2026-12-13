import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arm.approach import PICK_SPOT, bottle_after, in_zone, plan_approach
from arm.kinematics import Arm, plan_pick


def test_any_position_gets_a_plan_that_lands_in_a_zone():
    rnd = random.Random(3)
    for _ in range(3000):
        r = rnd.uniform(150.0, 3000.0)
        a = rnd.uniform(-math.pi, math.pi)
        b = (r * math.cos(a), r * math.sin(a))
        opts = plan_approach(b)
        assert opts, b
        best = opts[0]
        after = bottle_after(b, best.turn_deg, best.drive_mm)
        assert in_zone(best.arm, after), (b, best, after)
        plan_pick(Arm(best.arm), after)


def test_bottle_in_zone_needs_no_move():
    for side in "LR":
        o = plan_approach(PICK_SPOT[side], free_arms=(side,))[0]
        assert o.turn_deg == 0.0 and o.drive_mm == 0.0


def test_full_arm_is_skipped():
    b = (600.0, -300.0)
    assert {o.arm for o in plan_approach(b, free_arms=("R",))} == {"R"}


def test_side_choice_prefers_smaller_turn():
    left_side_bottle = (500.0, 400.0)
    right_side_bottle = (500.0, -400.0)
    assert plan_approach(left_side_bottle)[0].arm == "R"
    assert plan_approach(right_side_bottle)[0].arm == "L"


def test_bottle_behind_turns_around():
    o = plan_approach((-800.0, 0.0))[0]
    assert abs(o.turn_deg) > 150.0 and o.drive_mm > 0


def test_on_line_bottle_30cm_beside_the_line():
    from arm.approach import plan_on_line
    for y, arm in ((-300.0, "L"), (300.0, "R")):
        o = plan_on_line((700.0, y))[0]
        assert o.arm == arm and o.mode == "side" and not o.pivot_180
        assert o.bottle_after[1] == y
        plan_pick(Arm(o.arm), o.bottle_after)


def test_on_line_uses_pivot_when_that_arm_is_full():
    from arm.approach import plan_on_line
    o = plan_on_line((700.0, -300.0), free_arms=("R",))[0]
    assert o.pivot_180 and o.arm == "R"


def test_on_line_never_steers_off():
    from arm.approach import plan_on_line
    rnd = random.Random(5)
    for _ in range(2000):
        b = (rnd.uniform(-1500, 1500), rnd.uniform(-450, 450))
        for o in plan_on_line(b):
            xy = (-b[0], -b[1]) if o.pivot_180 else b
            assert abs(o.bottle_after[1] - xy[1]) <= 0.051
            plan_pick(Arm(o.arm), o.bottle_after)


def test_on_line_too_far_is_refused():
    from arm.approach import plan_on_line
    assert plan_on_line((500.0, 600.0)) == []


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
