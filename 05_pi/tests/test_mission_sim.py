import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import load
from lidar import scan
from sim.run import run_headless
from sim.world import Pose, World, demo_arena
from vision import lanes, mirage, zones
from vision.ground import Ground

CFG = load()
G = Ground(CFG.camera)
W = World()


def test_lanes_line_offset_and_heading():
    r = lanes.detect(W.camera_image(Pose(800, 560, 0.0), G), G, CFG.lanes)
    assert r["mode"] == "LINE" and abs(r["offset_mm"] + 60) < 4
    r = lanes.detect(W.camera_image(Pose(800, 500, 0.15), G), G, CFG.lanes)
    assert abs(np.degrees(r["heading_rad"]) + 8.6) < 1.0


def test_two_strips_is_road():
    a = demo_arena()
    a["line"] = [(500, 300), (3500, 300)]
    a["strips"] = [[(500, 700), (3500, 700)]]
    a["zones"] = []
    w = World(a)
    r = lanes.detect(w.camera_image(Pose(800, 560, 0.0), G), G, CFG.lanes)
    assert r["mode"] == "ROAD" and abs(r["offset_mm"] - (-60)) < 6


def test_zone_measured_on_the_floor():
    zs, _ = zones.detect(W.camera_image(Pose(1300, 500, 0.0), G), G, CFG.zones)
    assert len(zs) == 1
    z = zs[0]
    assert abs(z.x_near - 400) < 10 and abs(z.x_far - 900) < 10 and abs(z.y_min + 80) < 10 and abs(z.y_max - 140) < 10


def test_lidar_walls_and_clearance():
    a, r = W.lidar(Pose(2000, 700, 0.0))
    pts = scan.to_points(a, r)
    wl = scan.wall(pts, 1)
    wr = scan.wall(pts, -1)
    assert wl is not None and abs(wl["dist_mm"] - 300) < 15
    assert wr is not None and abs(wr["dist_mm"] - 700) < 15
    a, r = W.lidar(Pose(3700, 500, 0.0))
    assert abs(scan.front_clearance(scan.to_points(a, r), 160.0) - 300.0) < 5


def test_mirage_reads_qr_aruco_and_colour():
    import cv2
    q = cv2.QRCodeEncoder.create().encode("ROOM 104")
    q = cv2.resize(q, (200, 200), interpolation=cv2.INTER_NEAREST)
    q = cv2.copyMakeBorder(cv2.cvtColor(q, cv2.COLOR_GRAY2BGR), 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    assert mirage.read_label(q)["room"] == "104"
    m = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), 3, 160)
    m = cv2.copyMakeBorder(cv2.cvtColor(m, cv2.COLOR_GRAY2BGR), 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    assert mirage.read_label(m) == {"room": "103", "method": "ARUCO", "text": "id 3"}
    g = np.zeros((80, 60, 3), np.uint8)
    g[:] = (40, 200, 40)
    assert mirage.read_label(g)["room"] == "102"


def test_full_mission_delivers_everything_and_avoids_the_zone():
    world, robot, m = run_headless(420.0, verbose=False)
    assert sorted(d["room"] for d in m.delivered) == ["101", "101", "102"]
    assert m.nav.detours_done >= 1
    assert not any(world.in_zone(p) for p in robot.trail)
    for b in world.bottles:
        assert b.get("dropped_at")
    rooms = {mk["room"]: mk["xy"] for mk in world.arena["markers"]}
    for b in world.bottles:
        mx, my = rooms[b["room"]]
        assert np.hypot(b["dropped_at"][0] - mx, b["dropped_at"][1] - my) < 200


def test_line_robot_never_drifts_far_from_line():
    world, robot, m = run_headless(420.0, verbose=False)
    far = [p for p in robot.trail if world.line_dist(p) > 450]
    assert len(far) < 0.03 * len(robot.trail)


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
