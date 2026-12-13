import argparse
import json
import math
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from brain.mission import Mission
from common.config import load

def PAGE():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html"), "rb") as f:
        return f.read()


class App:
    def __init__(self, args):
        self.args = args
        self.lock = threading.Lock()
        self.jpg = None
        self.build()

    def build(self):
        cfg = load()
        self.cfg = cfg
        if self.args.real:
            from brain.perception import RealPerception
            from brain.robot_io import EspRobot
            from link.esp_link import open_link
            from vision.cams import Cam, Yolo, usb_cameras
            cams = usb_cameras()
            front = Cam(self.args.front or (cams[0] if cams else 0))
            arm_cams = {}
            if self.args.arm_l:
                arm_cams["L"] = Cam(self.args.arm_l)
            if self.args.arm_r:
                arm_cams["R"] = Cam(self.args.arm_r)
            lidar = None
            if not self.args.no_lidar:
                from lidar.rplidar import RPLidar
                lidar = RPLidar(self.args.lidar).start()
            self.robot = EspRobot(open_link(self.args.esp), cfg)
            self.per = RealPerception(cfg, front, lidar, arm_cams, Yolo())
            self.world = None
        else:
            from brain.perception import SimPerception
            from brain.robot_io import SimRobot
            from sim.world import World
            self.world = World()
            self.robot = SimRobot(self.world, cfg)
            self.per = SimPerception(cfg, self.robot)
        self.mission = Mission(self.robot, self.per, cfg, self.args.time_limit)

    def loop(self):
        period = 0.05 if self.args.real else self.robot.dt / self.args.speed
        while True:
            t0 = time.monotonic()
            with self.lock:
                self.mission.tick()
                if not self.args.real:
                    self.robot.step()
                img = self.annotate()
            if img is not None:
                ok, j = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 75])
                self.jpg = j.tobytes()
            if not self.args.real:
                time.sleep(max(0.0, period - (time.monotonic() - t0)))

    def annotate(self):
        p = self.mission.percept
        if p is None or p.image is None:
            return None
        v = p.image.copy()
        if p.red_mask is not None:
            m = p.red_mask > 0
            v[m] = (0.45 * v[m] + np.array([0, 0, 140])).astype(np.uint8)
        g = self.per.ground
        for u, row in p.lanes.get("draw", []):
            cv2.circle(v, (int(u), int(row)), 7, (0, 230, 255), -1)
        for b in p.bottles:
            if "box" in b:
                x, y, w, h = b["box"]
            else:
                ub, vb = g.to_pixel(np.array([b["x"]]), np.array([b["y"]]))
                ut, vt = g.to_pixel(np.array([b["x"]]), np.array([b["y"]]), np.array([124.0]))
                if not np.isfinite(ub[0]):
                    continue
                h = int(vb[0] - vt[0])
                w = max(10, int(h * 0.35))
                x, y = int(ub[0] - w / 2), int(vt[0])
            cv2.rectangle(v, (int(x), int(y)), (int(x + w), int(y + h)), (0, 255, 0), 2)
            cv2.putText(v, "MED %.0f,%.0f" % (b["x"], b["y"]), (int(x), max(14, int(y) - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1, cv2.LINE_AA)
        for z in p.zones:
            cv2.putText(v, "ZONE %.0f mm" % z.x_near, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (60, 60, 255), 2, cv2.LINE_AA)
        cv2.line(v, (v.shape[1] // 2, 0), (v.shape[1] // 2, v.shape[0]), (120, 120, 120), 1)
        cv2.putText(v, "%s | %s" % (self.mission.state, self.mission.nav.mode), (10, v.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        return v

    def state(self):
        with self.lock:
            s = self.mission.snapshot()
            p = self.mission.percept
            o = self.mission.odom
            if p is not None and len(p.lidar_pts):
                pts = p.lidar_pts[::3]
                c, si = math.cos(o.th), math.sin(o.th)
                s["lidar"] = [[round(o.x + c * x - si * y), round(o.y + si * x + c * y)] for x, y in pts]
            else:
                s["lidar"] = []
            s["tracks_odom"] = s["tracks"]
            s["mode"] = "REAL" if self.args.real else "SIM"
            s["tel"] = {k: v for k, v in self.robot.telemetry().items() if k != "arm_busy"}
            if self.world is not None:
                sx, sy, sth = self.world.arena["start"]
                c, si = math.cos(-sth), math.sin(-sth)
                tr = lambda wx, wy: [round(c * (wx - sx) - si * (wy - sy)), round(si * (wx - sx) + c * (wy - sy))]
                s["truth"] = {
                    "line": [tr(*q) for q in self.world.arena["line"]],
                    "zones": [[tr(*q) for q in z] for z in self.world.arena["zones"]],
                    "walls": [[tr(*a), tr(*b)] for a, b in self.world.arena["walls"]],
                    "bottles": [dict(xy=tr(*b["xy"]), room=b["room"], picked=b["picked"], dropped=bool(b.get("dropped_at"))) for b in self.world.bottles],
                    "markers": [dict(xy=tr(*m["xy"]), room=m["room"]) for m in self.world.arena["markers"]],
                }
            s["trail"] = [[round(c * (x - sx) - si * (y - sy)), round(si * (x - sx) + c * (y - sy))] for x, y in list(self.robot.trail)[::5]] if self.world is not None else []
            return s


def make_handler(app):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                return self.reply(200, PAGE(), "text/html; charset=utf-8")
            if self.path == "/api/state":
                return self.reply(200, app.state())
            if self.path == "/stream":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
                self.end_headers()
                try:
                    while True:
                        j = app.jpg
                        if j:
                            self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(j) + j + b"\r\n")
                        time.sleep(0.08)
                except (BrokenPipeError, ConnectionResetError):
                    return
            self.reply(404, {"error": "not found"})

        def do_POST(self):
            with app.lock:
                if self.path == "/api/start":
                    app.mission.start()
                elif self.path == "/api/stop":
                    app.mission.emergency_stop()
                elif self.path == "/api/reset":
                    app.robot.stop()
                    app.build()
                else:
                    return self.reply(404, {"error": "not found"})
            self.reply(200, {"ok": True, "state": app.mission.state})
    return H


def main():
    ap = argparse.ArgumentParser(description="MEDIBOT X1 mission dashboard")
    ap.add_argument("--real", action="store_true", help="real robot: cameras, ESP32, LiDAR")
    ap.add_argument("--http", type=int, default=8090)
    ap.add_argument("--speed", type=float, default=1.0, help="simulation speed factor")
    ap.add_argument("--time-limit", type=float, default=600.0)
    ap.add_argument("--esp", default=None)
    ap.add_argument("--lidar", default=None)
    ap.add_argument("--no-lidar", action="store_true")
    ap.add_argument("--front", default=None)
    ap.add_argument("--arm-l", default=None)
    ap.add_argument("--arm-r", default=None)
    ap.add_argument("--autostart", action="store_true")
    a = ap.parse_args()
    app = App(a)
    if a.autostart:
        app.mission.start()
    threading.Thread(target=app.loop, daemon=True).start()
    print("MEDIBOT dashboard (%s) on http://0.0.0.0:%d" % ("REAL" if a.real else "SIM", a.http))
    ThreadingHTTPServer(("0.0.0.0", a.http), make_handler(app)).serve_forever()


if __name__ == "__main__":
    main()
