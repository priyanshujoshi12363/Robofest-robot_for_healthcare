import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import load
from vision.ground import Ground

CFG = load()
G = Ground(CFG.camera)


def test_ground_round_trip():
    us, vs = np.meshgrid(np.arange(0, 640, 37.0), np.arange(G.horizon_v() + 25, 480, 23.0))
    x, y = G.to_floor(us, vs)
    assert np.all(np.isfinite(x))
    u2, v2 = G.to_pixel(x, y)
    assert np.allclose(u2, us, atol=1e-6) and np.allclose(v2, vs, atol=1e-6)


def test_ground_centre_ray():
    x, y = G.to_floor(320.0, 240.0)
    expect = CFG.camera.x_mm + CFG.camera.z_mm / math.tan(math.radians(CFG.camera.tilt_deg))
    assert abs(x - expect) < 1e-6 and abs(y) < 1e-9


def test_above_horizon_is_nan():
    x, _ = G.to_floor(320.0, G.horizon_v() - 5)
    assert np.isnan(x)


def test_left_is_left():
    _, y_left = G.to_floor(100.0, 400.0)
    _, y_right = G.to_floor(540.0, 400.0)
    assert y_left > 0 > y_right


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
