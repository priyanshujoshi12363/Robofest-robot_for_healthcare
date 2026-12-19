import math
import os
import random
import struct
import time

try:
    import fcntl
except ImportError:
    fcntl = None

from robot import settings as S


class Gpio:
    FLAG_INPUT, FLAG_OUTPUT, FLAG_PULL_DOWN = 1 << 2, 1 << 3, 1 << 9
    REQ = (3 << 30) | (592 << 16) | (0xB4 << 8) | 0x07
    GET = (3 << 30) | (16 << 16) | (0xB4 << 8) | 0x0E
    SET = (3 << 30) | (16 << 16) | (0xB4 << 8) | 0x0F

    def __init__(self):
        self.fd = {}
        try:
            self.chip = os.open(S.GPIO_CHIP, os.O_RDWR | os.O_CLOEXEC)
        except Exception as e:
            self.chip, self.error = None, str(e)

    @property
    def ok(self):
        return self.chip is not None

    def _req(self, pin, flags):
        buf = bytearray(592)
        struct.pack_into("<I", buf, 0, pin)
        buf[256:262] = b"medbot"
        struct.pack_into("<Q", buf, 288, flags)
        struct.pack_into("<I", buf, 560, 1)
        fcntl.ioctl(self.chip, self.REQ, buf, True)
        self.fd[pin] = struct.unpack_from("<i", buf, 588)[0]

    def out(self, pin):
        self._req(pin, self.FLAG_OUTPUT)

    def inp(self, pin, pull_down=True):
        self._req(pin, self.FLAG_INPUT | (self.FLAG_PULL_DOWN if pull_down else 0))

    def write(self, pin, v):
        fcntl.ioctl(self.fd[pin], self.SET, struct.pack("<QQ", v & 1, 1))

    def read(self, pin):
        b = bytearray(struct.pack("<QQ", 0, 1))
        fcntl.ioctl(self.fd[pin], self.GET, b, True)
        return struct.unpack_from("<Q", b, 0)[0] & 1


class Ultrasonic:
    def __init__(self, gpio, fake=False):
        self.g, self.fake = gpio, fake or not gpio.ok
        if not self.fake:
            for p in S.ULTRASONIC.values():
                self.g.out(p["trig"])
                self.g.inp(p["echo"])

    def _one(self, trig, echo):
        g = self.g
        g.write(trig, 1)
        time.sleep(10e-6)
        g.write(trig, 0)
        t0 = time.perf_counter()
        while g.read(echo) == 0:
            if time.perf_counter() - t0 > 0.03:
                return S.ULTRASONIC_MAX_MM
        a = time.perf_counter()
        while g.read(echo) == 1:
            if time.perf_counter() - a > 0.03:
                return S.ULTRASONIC_MAX_MM
        return min(S.ULTRASONIC_MAX_MM, (time.perf_counter() - a) * 343000 / 2)

    def read(self):
        if self.fake:
            return {k: S.ULTRASONIC_MAX_MM for k in S.ULTRASONIC}
        out = {}
        for k, p in S.ULTRASONIC.items():
            out[k] = round(self._one(p["trig"], p["echo"]))
            time.sleep(0.06)
        return out


class LineSensor:
    def __init__(self, gpio, fake=False):
        self.g, self.fake = gpio, fake or not gpio.ok
        if not self.fake:
            for p in S.LINE_SENSOR_PINS:
                self.g.inp(p)

    def read(self):
        if self.fake:
            return {"bits": [0] * 8, "seen": False, "offset": 0.0, "junction": False}
        bits = [self.g.read(p) for p in S.LINE_SENSOR_PINS]
        if not S.LINE_DARK_IS_1:
            bits = [1 - b for b in bits]
        n = sum(bits)
        if n == 0:
            return {"bits": bits, "seen": False, "offset": 0.0, "junction": False}
        pos = sum(i * b for i, b in enumerate(bits)) / n
        return {"bits": bits, "seen": True, "offset": (pos - 3.5) / 3.5, "junction": n >= 6}


class CameraSwitch:
    def __init__(self, fake=False):
        self.fake, self.name, self.cap = fake, None, None

    def use(self, name):
        if name == self.name:
            return
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.name = name
        if self.fake:
            return
        import cv2
        cap = cv2.VideoCapture(S.CAMERAS[name], cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, S.CAM_SIZE[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, S.CAM_SIZE[1])
        for _ in range(3):
            cap.read()
        self.cap = cap

    def read(self):
        if self.fake or self.cap is None:
            return None
        ok, f = self.cap.read()
        return S.fix_frame(self.name, f) if ok else None


class Lidar:
    def __init__(self, fake=False):
        self.dev = None
        if fake:
            return
        try:
            from lidar.rplidar import RPLidar
            self.dev = RPLidar(S.LIDAR_PORT).start()
        except Exception as e:
            self.error = str(e)

    def sectors(self):
        free = {"front": 9999.0, "left": 9999.0, "right": 9999.0, "back": 9999.0}
        if self.dev is None or self.dev.scan is None:
            return free
        ang, rng = self.dev.scan
        for a, r in zip(ang, rng):
            if r < 60:
                continue
            x, y = r * math.cos(a) + S.LIDAR_X_MM, r * math.sin(a)
            d = math.degrees(math.atan2(y, x))
            k = "front" if -35 <= d <= 35 else "left" if 35 < d < 145 else "right" if -145 < d < -35 else "back"
            free[k] = min(free[k], math.hypot(x, y))
        return free

    def close(self):
        if self.dev:
            self.dev.stop()


class Esp32:
    def __init__(self, fake=False):
        from link.esp_link import open_link
        self.link = open_link("fake" if fake else S.ESP32_PORT)
        self.link.motors(True)
        self.link.servos(True)
        self.pose = {s: {j: S.SERVO[s][j]["home"] for j in ("base", "shoulder", "elbow", "wrist")} for s in "LR"}
        self.grip = {s: S.SERVO[s]["grip"]["open"] for s in "LR"}

    def drive(self, left, right):
        left = max(-100, min(100, int(left))) * (-1 if S.MOTOR["invert_left"] else 1)
        right = max(-100, min(100, int(right))) * (-1 if S.MOTOR["invert_right"] else 1)
        m = {S.MOTOR["left"]: left, S.MOTOR["right"]: right}
        self.link.require("DRIVE", m["M1"], m["M2"])

    def stop(self):
        self.link.stop()

    def servo(self, side, ms=None, grip=None, **joints):
        lim = S.SERVO[side]
        for j, v in joints.items():
            self.pose[side][j] = max(lim[j]["min"], min(lim[j]["max"], v))
        if grip is not None:
            self.grip[side] = max(lim["grip"]["min"], min(lim["grip"]["max"], grip))
        p = self.pose[side]
        ms = S.SERVO_MOVE_MS if ms is None else ms
        mark = self.link.event_mark()
        self.link.arm(side, p["base"], p["shoulder"], p["elbow"], p["wrist"], self.grip[side], ms)
        self.link.wait_event("ARM_DONE", ms / 1000.0 + 1.0, since=mark)

    def home(self, side):
        self.servo(side, **{j: S.SERVO[side][j]["home"] for j in ("base", "shoulder", "elbow", "wrist")})

    def close(self):
        self.link.close()


class FakeWorld:
    def __init__(self):
        self.t = 0

    def medicine(self):
        self.t += 1
        if self.t % 40 < 8:
            return [("bottle", 0.8, (random.choice([100, 300, 500]), 200, 60, 140))]
        return []
