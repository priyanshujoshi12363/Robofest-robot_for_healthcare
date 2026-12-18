import collections
import glob
import threading
import time

from link.protocol import (ACK_BAD_ARGS, ACK_DISABLED, ACK_ESTOP, ACK_NAMES, ACK_OK, ACK_UNKNOWN, COMMANDS,
                           F_ARM_L_BUSY, F_ARM_R_BUSY, F_ESTOP, F_HB_TIMEOUT, F_JUNCTION, F_LINE_SEEN,
                           F_MOTOR_EN, F_SERVO_EN, F_TURNING, ProtocolError, Telemetry, decode, encode, parse_tel)

BAUD = 921600


class LinkError(RuntimeError):
    pass


def find_port():
    ids = sorted(glob.glob("/dev/serial/by-id/*"))
    for key in ("1a86", "CH34", "CP210", "Espressif", "Silicon", "USB_Single_Serial", "UART"):
        for p in ids:
            if key.lower() in p.lower():
                return p
    for p in ids + sorted(glob.glob("/dev/ttyACM*")) + sorted(glob.glob("/dev/ttyUSB*")):
        return p
    raise LinkError("No ESP32 serial port found. Check the USB cable to the ESP32 Type-C UART port.")


class SerialTransport:
    def __init__(self, port=None, baud=BAUD):
        import serial
        self.port = port or find_port()
        self.ser = serial.Serial(self.port, baud, timeout=0.05, write_timeout=0.2)
        self.ser.reset_input_buffer()

    def write(self, data):
        self.ser.write(data)

    def read(self):
        return self.ser.read(self.ser.in_waiting or 1)

    def close(self):
        self.ser.close()


class FakeEsp:
    def __init__(self, hb_timeout=0.3, tel_hz=50, drop_acks=0):
        self.port = "fake"
        self.hb_timeout = hb_timeout
        self.tel_period = 1.0 / tel_hz
        self.drop_acks = drop_acks
        self.out = collections.deque()
        self.cv = threading.Condition()
        self.buf = b""
        self.t0 = time.monotonic()
        self.seq = 0
        self.motor_en = False
        self.servo_en = False
        self.estop = False
        self.hb_last = time.monotonic()
        self.hb_timed_out = False
        self.last_hb = 0
        self.last_cmd = None
        self.v = 0.0
        self.w = 0.0
        self.follow = 0
        self.enc = [0.0] * 4
        self.heading = 0.0
        self.turn_until = 0.0
        self.arm_until = {"L": 0.0, "R": 0.0}
        self.executed = collections.Counter()
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _ms(self):
        return int((time.monotonic() - self.t0) * 1000)

    def _send(self, kind, *fields):
        self.seq = (self.seq + 1) & 0xFFFF
        with self.cv:
            self.out.append(encode(kind, self.seq, *fields))
            self.cv.notify()

    def _ack(self, seq, code):
        self.last_cmd = (seq, code)
        self._emit_ack(seq, code)

    def _emit_ack(self, seq, code):
        if self.drop_acks > 0:
            self.drop_acks -= 1
            return
        self._raw("ACK", seq, code)

    def _raw(self, kind, seq, *fields):
        with self.cv:
            self.out.append(encode(kind, seq, *fields))
            self.cv.notify()

    def write(self, data):
        self.buf += data
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            try:
                kind, seq, f = decode(line)
            except ProtocolError:
                continue
            self._handle(kind, seq, f)

    def _handle(self, kind, seq, f):
        now = time.monotonic()
        self.hb_last = now
        if self.hb_timed_out:
            self.hb_timed_out = False
            self._send("EVT", "HB_OK", 0)
        if kind == "HB":
            self.last_hb = seq
            return
        if kind == "PING":
            self._raw("PONG", seq, f[0] if f else 0, self._ms())
            return
        if self.last_cmd and self.last_cmd[0] == seq:
            self._emit_ack(seq, self.last_cmd[1])
            return
        if kind not in COMMANDS:
            return self._ack(seq, ACK_UNKNOWN)
        if len(f) != COMMANDS[kind]:
            return self._ack(seq, ACK_BAD_ARGS)
        try:
            nums = [int(x) for x in f if x not in ("L", "R")]
        except ValueError:
            return self._ack(seq, ACK_BAD_ARGS)
        if self.estop and kind in ("VEL", "FOLLOW", "TURN", "ARM", "DRIVE"):
            return self._ack(seq, ACK_ESTOP)
        if kind in ("VEL", "FOLLOW", "TURN", "DRIVE") and not self.motor_en:
            return self._ack(seq, ACK_DISABLED)
        if kind == "ARM" and (not self.servo_en or f[0] not in ("L", "R")):
            return self._ack(seq, ACK_DISABLED if f[0] in ("L", "R") else ACK_BAD_ARGS)
        self.executed[kind] += 1
        if kind == "STOP":
            self.v = self.w = 0.0
            self.follow = 0
        elif kind == "VEL":
            self.v, self.w, self.follow = nums[0], nums[1] / 1000.0, 0
        elif kind == "FOLLOW":
            self.follow, self.v, self.w = nums[0], float(nums[0]), 0.0
        elif kind == "DRIVE":
            self.v, self.w, self.follow = (nums[0] + nums[1]) * 2.0, (nums[1] - nums[0]) / 50.0, 0
        elif kind == "TURN":
            self.turn_until = now + abs(nums[0]) / 900.0
            self.heading = (self.heading + nums[0] / 10.0) % 360
        elif kind == "ARM":
            self.arm_until[f[0]] = now + nums[5] / 1000.0
        elif kind == "SERVO":
            self.servo_en = bool(nums[0])
        elif kind == "MOTOR":
            self.motor_en = bool(nums[0])
            if not self.motor_en:
                self.v = self.w = 0.0
        elif kind == "ZERO":
            self.enc = [0.0] * 4
            self.heading = 0.0
        self._ack(seq, ACK_OK)

    def set_estop(self, on):
        self.estop = on
        if on:
            self.v = self.w = 0.0
            self.follow = 0
        self._send("EVT", "ESTOP", int(on))

    def _flags(self, now):
        f = 0
        f |= F_ESTOP if self.estop else 0
        f |= F_MOTOR_EN if self.motor_en else 0
        f |= F_SERVO_EN if self.servo_en else 0
        f |= F_LINE_SEEN if self.follow else 0
        f |= F_ARM_L_BUSY if now < self.arm_until["L"] else 0
        f |= F_ARM_R_BUSY if now < self.arm_until["R"] else 0
        f |= F_TURNING if now < self.turn_until else 0
        f |= F_HB_TIMEOUT if self.hb_timed_out else 0
        return f

    def _loop(self):
        last = time.monotonic()
        was_busy = {"L": False, "R": False, "T": False}
        self._send("EVT", "BOOT", 0)
        while self.running:
            time.sleep(self.tel_period)
            now = time.monotonic()
            dt, last = now - last, now
            if not self.hb_timed_out and now - self.hb_last > self.hb_timeout:
                self.hb_timed_out = True
                self.motor_en = False
                self.v = self.w = 0.0
                self.follow = 0
                self._send("EVT", "HB_TIMEOUT", 0)
            for i in range(4):
                self.enc[i] += self.v * dt * 2.0
            for k, busy in (("L", now < self.arm_until["L"]), ("R", now < self.arm_until["R"]), ("T", now < self.turn_until)):
                if was_busy[k] and not busy:
                    self._send("EVT", "TURN_DONE" if k == "T" else "ARM_DONE", 0 if k == "T" else k)
                was_busy[k] = busy
            self._send("TEL", self._ms(), *[int(e) for e in self.enc], 0b00011000 if self.follow else 0,
                       int(self.heading * 10), *([1500] * 8), 11800, self._flags(now), self.last_hb)

    def read(self):
        with self.cv:
            if not self.out:
                self.cv.wait(0.05)
            data = b"".join(self.out)
            self.out.clear()
        return data

    def close(self):
        self.running = False


class EspLink:
    def __init__(self, transport, hb_period=0.1, ack_timeout=0.15, retries=3):
        self.t = transport
        self.hb_period = hb_period
        self.ack_timeout = ack_timeout
        self.retries = retries
        self.seq = 0
        self.seq_lock = threading.Lock()
        self.write_lock = threading.Lock()
        self.pending = {}
        self.tel = None
        self.tel_time = 0.0
        self.last_rx = 0.0
        self.events = collections.deque(maxlen=200)
        self.on_event = None
        self.rtt_ms = None
        self.stats = collections.Counter()
        self.running = False

    def start(self):
        self.running = True
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._heartbeat, daemon=True).start()
        return self

    def close(self):
        self.running = False
        try:
            self.send("STOP", wait=False)
        except Exception:
            pass
        self.t.close()

    def _next_seq(self):
        with self.seq_lock:
            self.seq = (self.seq + 1) & 0xFFFF
            return self.seq

    def _write(self, frame):
        with self.write_lock:
            self.t.write(frame)
        self.stats["tx_frames"] += 1

    def _heartbeat(self):
        while self.running:
            try:
                self._write(encode("HB", self._next_seq()))
            except Exception:
                self.stats["tx_errors"] += 1
            time.sleep(self.hb_period)

    def _reader(self):
        buf = b""
        while self.running:
            try:
                data = self.t.read()
            except Exception:
                self.stats["rx_errors"] += 1
                time.sleep(0.05)
                continue
            if not data:
                continue
            buf += data
            if len(buf) > 4096 and b"\n" not in buf:
                buf = b""
                self.stats["rx_overflow"] += 1
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if line.strip():
                    self._handle(line)

    def _handle(self, line):
        try:
            kind, seq, f = decode(line)
        except ProtocolError as e:
            self.stats["crc_errors" if "crc" in str(e) else "frame_errors"] += 1
            return
        self.last_rx = time.monotonic()
        self.stats["rx_frames"] += 1
        if kind == "TEL":
            try:
                tel = parse_tel(seq, f)
            except ProtocolError:
                self.stats["frame_errors"] += 1
                return
            if self.tel is not None:
                gap = (seq - self.tel.seq - 1) & 0xFFFF
                if 0 < gap < 1000:
                    self.stats["esp_frames_lost"] += gap
            self.tel, self.tel_time = tel, self.last_rx
            self.stats["tel_frames"] += 1
        elif kind == "ACK":
            p = self.pending.get(seq)
            if p:
                p[1] = int(f[0]) if f else -1
                p[0].set()
        elif kind == "PONG":
            try:
                self.rtt_ms = (time.perf_counter_ns() // 1000 - int(f[0])) / 1000.0
            except (ValueError, IndexError):
                pass
            p = self.pending.get(seq)
            if p:
                p[1] = ACK_OK
                p[0].set()
        elif kind == "EVT":
            self.stats["events"] += 1
            ev = {"n": self.stats["events"], "time": time.time(), "name": f[0] if f else "?", "arg": f[1] if len(f) > 1 else ""}
            self.events.append(ev)
            if self.on_event:
                self.on_event(ev)
        else:
            self.stats["unknown_frames"] += 1

    def send(self, kind, *fields, wait=True):
        seq = self._next_seq()
        frame = encode(kind, seq, *fields)
        if not wait:
            self._write(frame)
            return None
        p = [threading.Event(), None]
        self.pending[seq] = p
        try:
            for attempt in range(self.retries + 1):
                if attempt:
                    self.stats["retries"] += 1
                self._write(frame)
                if p[0].wait(self.ack_timeout):
                    if p[1] != ACK_OK:
                        self.stats["nacks"] += 1
                    return p[1]
            self.stats["ack_timeouts"] += 1
            raise LinkError("%s seq %d: no ACK from ESP32" % (kind, seq))
        finally:
            self.pending.pop(seq, None)

    def require(self, kind, *fields):
        code = self.send(kind, *fields)
        if code != ACK_OK:
            raise LinkError("%s refused: %s" % (kind, ACK_NAMES.get(code, code)))

    def ping(self):
        self.send("PING", time.perf_counter_ns() // 1000)
        return self.rtt_ms

    def stop(self):
        return self.send("STOP")

    def motors(self, on):
        self.require("MOTOR", int(bool(on)))

    def servos(self, on):
        self.require("SERVO", int(bool(on)))

    def vel(self, v_mm_s, w_rad_s):
        self.require("VEL", int(v_mm_s), int(w_rad_s * 1000))

    def follow(self, speed_mm_s):
        self.require("FOLLOW", int(speed_mm_s))

    def turn(self, deg, speed=0):
        self.require("TURN", int(round(deg * 10)), int(speed))

    def arm(self, side, yaw, shoulder, elbow, wrist, grip, ms):
        self.require("ARM", side, *[int(round(a * 10)) for a in (yaw, shoulder, elbow, wrist, grip)], int(ms))

    def zero(self):
        self.require("ZERO")

    def connected(self):
        return self.last_rx and time.monotonic() - self.last_rx < 0.5

    def event_mark(self):
        return self.stats["events"]

    def wait_event(self, name, timeout, since=None):
        start = self.event_mark() if since is None else since
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            for ev in list(self.events):
                if ev["n"] > start and ev["name"] == name:
                    return ev
            time.sleep(0.01)
        return None

    def status(self):
        age = time.monotonic() - self.tel_time if self.tel else None
        return {
            "port": getattr(self.t, "port", "?"), "connected": bool(self.connected()),
            "telemetry_age_ms": round(age * 1000) if age is not None else None,
            "rtt_ms": round(self.rtt_ms, 2) if self.rtt_ms is not None else None,
            "stats": dict(self.stats),
        }


def open_link(port=None, **kw):
    transport = FakeEsp() if port == "fake" else SerialTransport(port)
    return EspLink(transport, **kw).start()
