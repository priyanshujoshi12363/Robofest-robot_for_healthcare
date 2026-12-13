import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lidar.rplidar import RPLidar, find_port


def sector(a, d, lo, hi):
    deg = np.degrees(a) % 360.0
    m = (deg >= lo) & (deg < hi) if lo < hi else (deg >= lo) | (deg < hi)
    return float(d[m].min()) if m.any() else float("nan")


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
    port = find_port()
    print("port:", port)
    lid = RPLidar(port)
    print("health:", lid.health())
    lid.start()
    t0 = time.monotonic()
    last = 0
    try:
        while time.monotonic() - t0 < seconds:
            time.sleep(1.0)
            a, d = lid.scan
            hz = lid.revs - last
            last = lid.revs
            if len(d) == 0:
                print("no scan yet, is the motor spinning?")
                continue
            print("%4.1f Hz  %3d pts  front %5.0f  left %5.0f  back %5.0f  right %5.0f  mm" % (
                hz, len(d), sector(a, d, 345, 15), sector(a, d, 75, 105),
                sector(a, d, 165, 195), sector(a, d, 255, 285)))
    finally:
        lid.stop()
    print("PASS" if lid.revs > seconds * 3 else "FAIL: too few revolutions (%d)" % lid.revs)


if __name__ == "__main__":
    main()
