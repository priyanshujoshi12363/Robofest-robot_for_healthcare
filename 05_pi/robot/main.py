import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robot import settings as S
from robot.hw import CameraSwitch, Esp32, FakeWorld, Gpio, Lidar, LineSensor, Ultrasonic
from robot.vision import InfectionZones, MedicineFinder, choose_arm, read_room, room_marker


class Robot:
    def __init__(self, fake=False):
        self.fake = fake
        g = Gpio()
        self.us = Ultrasonic(g, fake)
        self.line = LineSensor(g, fake)
        self.cam = CameraSwitch(fake)
        self.lidar = Lidar(fake)
        self.esp = Esp32(fake)
        self.meds = MedicineFinder(FakeWorld() if fake else None)
        self.zones = InfectionZones()
        self.state = "CRUISE"
        self.seen = 0
        self.carry = {"L": None, "R": None}
        self.why = ""

    def log(self, msg):
        print("%8.2f  %-8s %s" % (time.monotonic() % 1e5, self.state, msg), flush=True)

    def sense(self):
        return {"us": self.us.read(), "lidar": self.lidar.sectors(), "line": self.line.read(), "img": self.cam.read()}

    def path(self, s):
        us, ld, ln = s["us"], s["lidar"], s["line"]
        front = min(us["front"], ld["front"])
        left = min(us["left"], ld["left"])
        right = min(us["right"], ld["right"])
        if front < S.STOP_MM:
            t = S.MOTOR["turn"]
            if left > right:
                return -t, t, "obstacle %d mm ahead: turn left" % front
            return t, -t, "obstacle %d mm ahead: turn right" % front
        z = self.zones.ahead(s["img"])
        if z["blocked"]:
            t = S.MOTOR["turn"]
            if z["left"] > z["right"] and right > S.SIDE_CLEAR_MM:
                return t, -t * 0.3, "infection zone on the left: steer right"
            if left > S.SIDE_CLEAR_MM:
                return -t * 0.3, t, "infection zone ahead/right: steer left"
            return t, -t * 0.3, "infection zone: steer right"
        v = S.MOTOR["slow"] if front < S.SLOW_MM else S.MOTOR["cruise"]
        if ln["seen"]:
            c = S.MOTOR["line_kp"] * ln["offset"]
            return v + c, v - c, "following line (offset %+.2f)" % ln["offset"]
        if left < S.SIDE_CLEAR_MM:
            return v, v * 0.6, "wall close on the left: drift right"
        if right < S.SIDE_CLEAR_MM:
            return v * 0.6, v, "wall close on the right: drift left"
        return v, v, "no line: driving straight on LiDAR free space"

    def cruise(self):
        self.cam.use("main")
        s = self.sense()
        dets = self.meds.find(s["img"]) if None in self.carry.values() else []
        self.seen = self.seen + 1 if dets else 0
        if self.seen >= S.MEDICINE_SEEN_FRAMES:
            self.esp.stop()
            side, why = choose_arm(dets[0])
            if self.carry[side] is not None:
                side = "R" if side == "L" else "L"
            self.log("medicine seen at x=%.0f px -> %s arm (%s)" % (dets[0]["cx"], side, why))
            self.seen = 0
            self.state = "PICK"
            self.pick_side = side
            return
        l, r, why = self.path(s)
        if why != self.why:
            self.log(why)
            self.why = why
        self.esp.drive(l, r)

    def pick(self):
        side = self.pick_side
        lim = S.SERVO[side]
        self.cam.use(side)
        self.log("camera switched to %s arm" % side)
        for attempt in range(S.PICK_TRIES):
            self.esp.servo(side, base=lim["base"]["forward"], grip=lim["grip"]["open"])
            ok = self.reach(side)
            if ok == "too_far":
                self.log("bottle out of reach: nudging forward")
                self.esp.drive(S.MOTOR["slow"], S.MOTOR["slow"])
                time.sleep(S.NUDGE_FORWARD_S)
                self.esp.stop()
                continue
            if ok == "lost":
                self.log("arm camera lost the bottle")
                break
            self.esp.servo(side, grip=lim["grip"]["closed"])
            self.esp.servo(side, shoulder=lim["shoulder"]["home"], elbow=lim["elbow"]["home"])
            dets = self.meds.find(self.cam.read())
            if self.fake or (dets and dets[0]["h"] > S.GRIP_BOX_HEIGHT_PX * 0.7):
                room = read_room(self.cam.read()) or S.DELIVERY_ROOM or "unknown"
                self.carry[side] = room
                self.log("gripped with %s arm, label room = %s" % (side, room))
                self.esp.home(side)
                self.cam.use("main")
                self.state = "CARRY"
                return
            self.log("grip check failed, try %d" % (attempt + 1))
            self.esp.servo(side, grip=lim["grip"]["open"])
        self.esp.home(side)
        self.cam.use("main")
        self.state = "CRUISE"

    def reach(self, side):
        lim = S.SERVO[side]
        p = self.esp.pose[side]
        step = S.SERVO_STEP_DEG
        turn = step if side == "L" else -step
        sgn_down_sh = 1 if lim["shoulder"]["down"] > lim["shoulder"]["home"] else -1
        sgn_down_el = 1 if lim["elbow"]["down"] > lim["elbow"]["home"] else -1
        w = S.CAM_SIZE[0]
        for _ in range(200):
            dets = self.meds.find(self.cam.read())
            if not dets:
                if self.fake:
                    return "ok"
                return "lost"
            d = dets[0]
            err = d["cx"] - w / 2.0
            if abs(err) > S.ARM_CENTER_TOL_PX:
                self.esp.servo(side, ms=150, base=p["base"] + (turn if err > 0 else -turn))
                continue
            if d["h"] >= S.GRIP_BOX_HEIGHT_PX:
                return "ok"
            sh_left = (lim["shoulder"]["down"] - p["shoulder"]) * sgn_down_sh > 0
            el_left = (lim["elbow"]["down"] - p["elbow"]) * sgn_down_el > 0
            if not sh_left and not el_left:
                return "too_far"
            if sh_left:
                self.esp.servo(side, ms=150, shoulder=p["shoulder"] + sgn_down_sh * step)
            if el_left:
                self.esp.servo(side, ms=150, elbow=p["elbow"] + sgn_down_el * step)
            v = d["cy"] - S.CAM_SIZE[1] / 2.0
            if abs(v) > S.ARM_CENTER_TOL_PX:
                self.esp.servo(side, ms=150, wrist=p["wrist"] + (turn if v > 0 else -turn))
        return "too_far"

    def carry_step(self):
        self.cam.use("main")
        s = self.sense()
        side = next(k for k, v in self.carry.items() if v is not None)
        room = self.carry[side]
        mx = room_marker(s["img"], room)
        if mx is not None and abs(mx - S.CAM_SIZE[0] / 2) < 60 and min(s["us"]["front"], s["lidar"]["front"]) < S.SLOW_MM:
            self.esp.stop()
            self.log("at room %s: placing with %s arm" % (room, side))
            self.state = "PLACE"
            self.place_side = side
            return
        l, r, why = self.path(s)
        if mx is not None:
            c = (mx / S.CAM_SIZE[0] - 0.5) * S.MOTOR["line_kp"]
            l, r, why = S.MOTOR["slow"] + c, S.MOTOR["slow"] - c, "room %s marker seen: driving to it" % room
        if why != self.why:
            self.log("carrying to %s: %s" % (room, why))
            self.why = why
        self.esp.drive(l, r)
        if self.fake:
            self.state, self.place_side = "PLACE", side

    def place(self):
        side = self.place_side
        lim = S.SERVO[side]
        self.cam.use(side)
        self.esp.servo(side, base=lim["base"]["forward"])
        self.esp.servo(side, shoulder=lim["shoulder"]["down"], elbow=lim["elbow"]["down"])
        self.esp.servo(side, grip=lim["grip"]["open"])
        self.esp.home(side)
        self.log("delivered to room %s" % self.carry[side])
        self.carry[side] = None
        self.cam.use("main")
        self.state = "CRUISE"

    def run(self, seconds=None):
        t0 = time.monotonic()
        for s in "LR":
            self.esp.home(s)
        todo = [k for k in S.FILL_TOMORROW]
        self.log("settings still to fill: " + ", ".join(todo))
        try:
            while seconds is None or time.monotonic() - t0 < seconds:
                {"CRUISE": self.cruise, "PICK": self.pick, "CARRY": self.carry_step, "PLACE": self.place}[self.state]()
                time.sleep(0.05)
        except KeyboardInterrupt:
            pass
        finally:
            self.esp.stop()
            self.lidar.close()
            self.esp.close()


def check():
    g = Gpio()
    print("gpio", S.GPIO_CHIP, "ok" if g.ok else getattr(g, "error", "?"))
    us = Ultrasonic(g)
    for _ in range(5):
        print("ultrasonic mm", us.read())
    print("line", LineSensor(g, fake=True).read(), "(line sensor not wired yet)")
    ld = Lidar()
    time.sleep(3)
    print("lidar nearest mm per side", {k: round(v) for k, v in ld.sectors().items()},
          "points", 0 if ld.dev is None or ld.dev.scan is None else len(ld.dev.scan[0]), getattr(ld, "error", ""))
    ld.close()
    cs = CameraSwitch()
    for name in S.CAMERAS:
        cs.use(name)
        f = cs.read()
        print("camera", name, S.CAMERAS[name], "no image" if f is None else "image %dx%d" % (f.shape[1], f.shape[0]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--seconds", type=float)
    a = ap.parse_args()
    if a.check:
        check()
    else:
        Robot(a.fake).run(a.seconds)
