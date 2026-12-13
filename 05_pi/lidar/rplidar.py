import glob
import math
import struct
import threading
import time

import numpy as np

SYNC = b"\xa5"
CMD_STOP, CMD_RESET, CMD_SCAN, CMD_HEALTH = 0x25, 0x40, 0x20, 0x52


def find_port():
    for p in sorted(glob.glob("/dev/serial/by-id/*")):
        if "cp210" in p.lower() or "silicon" in p.lower():
            return p
    ports = sorted(glob.glob("/dev/ttyUSB*"))
    if ports:
        return ports[0]
    raise RuntimeError("RPLIDAR not found: plug the USB adapter into the Pi")


class RPLidar:
    def __init__(self, port=None, baud=115200):
        import serial
        self.ser = serial.Serial(port or find_port(), baud, timeout=1)
        self.scan = (np.zeros(0), np.zeros(0))
        self.scan_time = 0.0
        self.running = False
        self.revs = 0

    def _cmd(self, c):
        self.ser.write(SYNC + bytes([c]))

    def _descriptor(self):
        t0 = time.monotonic()
        prev = b""
        while time.monotonic() - t0 < 2.0:
            b = self.ser.read(1)
            if not b:
                continue
            if prev == b"\xa5" and b == b"\x5a":
                d = b"\xa5\x5a" + self.ser.read(5)
                if len(d) == 7:
                    return d[2] | (d[3] << 8) | ((d[5] & 0x3F) << 16)
            prev = b
        raise RuntimeError("RPLIDAR: no response descriptor")

    def _quiet(self):
        self.ser.dtr = False
        time.sleep(0.6)
        self._cmd(CMD_STOP)
        time.sleep(0.05)
        self.ser.reset_input_buffer()

    def health(self):
        self._quiet()
        self._cmd(CMD_HEALTH)
        n = self._descriptor()
        status, err = struct.unpack("<BH", self.ser.read(n))
        return {0: "good", 1: "warning", 2: "error"}.get(status, "?"), err

    def start(self):
        self._quiet()
        self._cmd(CMD_SCAN)
        self._descriptor()
        self.running = True
        threading.Thread(target=self._read, daemon=True).start()
        return self

    def _read(self):
        ang, rng = [], []
        while self.running:
            b = self.ser.read(5)
            if len(b) != 5:
                continue
            s, ns = b[0] & 1, (b[0] >> 1) & 1
            if s == ns or not (b[1] & 1):
                self.ser.reset_input_buffer()
                continue
            if s and ang:
                self.scan = (-np.radians(np.array(ang)), np.array(rng))
                self.scan_time = time.monotonic()
                self.revs += 1
                ang, rng = [], []
            a = ((b[1] >> 1) | (b[2] << 7)) / 64.0
            d = (b[3] | (b[4] << 8)) / 4.0
            if d > 0:
                ang.append(a)
                rng.append(d)

    def stop(self):
        self.running = False
        time.sleep(0.1)
        self._cmd(CMD_STOP)
        self.ser.dtr = True
        self.ser.close()
