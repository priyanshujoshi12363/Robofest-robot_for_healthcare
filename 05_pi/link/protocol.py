from dataclasses import dataclass, field

MAX_LINE = 240

ACK_OK = 0
ACK_BAD_ARGS = 1
ACK_UNKNOWN = 2
ACK_BUSY = 3
ACK_ESTOP = 4
ACK_DISABLED = 5
ACK_NAMES = {0: "OK", 1: "BAD_ARGS", 2: "UNKNOWN", 3: "BUSY", 4: "ESTOP", 5: "DISABLED"}

F_ESTOP = 1 << 0
F_MOTOR_EN = 1 << 1
F_SERVO_EN = 1 << 2
F_LINE_SEEN = 1 << 3
F_JUNCTION = 1 << 4
F_ARM_L_BUSY = 1 << 5
F_ARM_R_BUSY = 1 << 6
F_TURNING = 1 << 7
F_HB_TIMEOUT = 1 << 8
FLAG_NAMES = ["estop", "motor_en", "servo_en", "line_seen", "junction", "arm_l_busy", "arm_r_busy", "turning", "hb_timeout"]

COMMANDS = {
    "STOP": 0, "VEL": 2, "FOLLOW": 1, "TURN": 2, "ARM": 7,
    "SERVO": 1, "MOTOR": 1, "ZERO": 0, "PING": 1, "HB": 0, "DRIVE": 2,
}
TEL_FIELDS = 18


class ProtocolError(ValueError):
    pass


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def encode(kind: str, seq: int, *fields) -> bytes:
    body = ",".join([kind, str(seq & 0xFFFF)] + [str(f) for f in fields]).encode("ascii")
    frame = b"$" + body + b"*" + ("%04X" % crc16(body)).encode("ascii") + b"\n"
    if len(frame) > MAX_LINE:
        raise ProtocolError("frame too long")
    return frame


def decode(line: bytes):
    line = line.strip()
    if len(line) < 8 or line[:1] != b"$" or line[-5:-4] != b"*":
        raise ProtocolError("bad framing")
    body, crc_txt = line[1:-5], line[-4:]
    try:
        crc = int(crc_txt, 16)
    except ValueError:
        raise ProtocolError("bad crc text")
    if crc != crc16(body):
        raise ProtocolError("crc mismatch")
    parts = body.decode("ascii", "replace").split(",")
    if len(parts) < 2 or not parts[0]:
        raise ProtocolError("missing type or seq")
    try:
        seq = int(parts[1])
    except ValueError:
        raise ProtocolError("bad seq")
    return parts[0], seq, parts[2:]


@dataclass
class Telemetry:
    seq: int = 0
    t_ms: int = 0
    enc: list = field(default_factory=lambda: [0, 0, 0, 0])
    line_bits: int = 0
    heading_deg: float = 0.0
    us_mm: list = field(default_factory=lambda: [0] * 8)
    battery_v: float = 0.0
    flags: int = 0
    last_hb: int = 0

    def flag(self, bit: int) -> bool:
        return bool(self.flags & bit)

    def flag_dict(self):
        return {n: bool(self.flags & (1 << i)) for i, n in enumerate(FLAG_NAMES)}

    def as_dict(self):
        return {
            "seq": self.seq, "t_ms": self.t_ms, "enc": {"FL": self.enc[0], "RL": self.enc[1], "FR": self.enc[2], "RR": self.enc[3]},
            "line": format(self.line_bits, "08b"), "heading_deg": self.heading_deg, "ultrasonic_mm": self.us_mm,
            "battery_v": self.battery_v, "flags": self.flag_dict(), "last_hb": self.last_hb,
        }


def parse_tel(seq: int, f: list) -> Telemetry:
    if len(f) != TEL_FIELDS:
        raise ProtocolError("TEL needs %d fields, got %d" % (TEL_FIELDS, len(f)))
    try:
        v = [int(x) for x in f]
    except ValueError:
        raise ProtocolError("TEL field not an integer")
    return Telemetry(seq=seq, t_ms=v[0], enc=v[1:5], line_bits=v[5], heading_deg=v[6] / 10.0,
                     us_mm=v[7:15], battery_v=v[15] / 1000.0, flags=v[16], last_hb=v[17])
