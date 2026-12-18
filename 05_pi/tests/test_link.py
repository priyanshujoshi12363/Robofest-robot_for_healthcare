import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from link.esp_link import EspLink, FakeEsp, LinkError
from link.protocol import (ACK_BAD_ARGS, ACK_DISABLED, ACK_ESTOP, ACK_OK, ACK_UNKNOWN, F_HB_TIMEOUT, F_MOTOR_EN,
                           ProtocolError, crc16, decode, encode, parse_tel)

FW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "firmware", "medibot_link")


def test_crc_known_value():
    assert crc16(b"123456789") == 0x29B1


def test_round_trip():
    f = encode("VEL", 7, 250, -500)
    assert f == b"$VEL,7,250,-500*%04X\n" % crc16(b"VEL,7,250,-500")
    assert decode(f) == ("VEL", 7, ["250", "-500"])


def test_corruption_rejected():
    f = bytearray(encode("VEL", 7, 250, -500))
    f[6] = ord("9")
    for bad in (bytes(f), b"VEL,7*0000\n", b"$VEL,7*ZZZZ\n", b"", b"$*0000"):
        try:
            decode(bad)
            assert False, bad
        except ProtocolError:
            pass


def test_parse_tel():
    fields = [str(x) for x in [1000, -5, 0, 0, 123456, 24, 900] + [100 * (i + 1) for i in range(8)] + [11800, 2, 41]]
    t = parse_tel(9, fields)
    assert t.enc == [-5, 0, 0, 123456] and t.heading_deg == 90.0 and t.battery_v == 11.8
    assert t.us_mm[7] == 800 and t.flag(F_MOTOR_EN) and t.last_hb == 41 and t.as_dict()["line"] == "00011000"


def make(**kw):
    return EspLink(FakeEsp(**kw), ack_timeout=0.1).start()


def test_ack_and_commands():
    link = make()
    try:
        time.sleep(0.15)
        assert link.send("VEL", 100, 0) == ACK_DISABLED
        link.motors(True)
        link.vel(200, 0.5)
        link.follow(150)
        link.turn(90)
        assert link.send("ARM", "L", 0, 0, 0, 0, 0, 500) == ACK_DISABLED
        link.servos(True)
        mark = link.event_mark()
        link.arm("L", 0, 75, -115, 40, 0, 300)
        assert link.wait_event("ARM_DONE", 2.0, since=mark)["arg"] == "L"
        assert link.send("NOPE") == ACK_UNKNOWN
        assert link.send("VEL", 1) == ACK_BAD_ARGS
        assert link.send("ARM", "X", 0, 0, 0, 0, 0, 1) == ACK_BAD_ARGS
        assert link.stop() == ACK_OK
    finally:
        link.close()


def test_telemetry_flows_and_ping():
    link = make()
    try:
        time.sleep(0.5)
        s = link.status()
        assert s["connected"] and s["stats"]["tel_frames"] >= 15
        assert s["telemetry_age_ms"] < 100
        assert link.ping() is not None and link.rtt_ms < 100
        assert link.tel.last_hb > 0
        assert s["stats"].get("crc_errors", 0) == 0 and s["stats"].get("esp_frames_lost", 0) == 0
    finally:
        link.close()


def test_retry_after_lost_ack_runs_once():
    esp = FakeEsp(drop_acks=1)
    link = EspLink(esp, ack_timeout=0.08).start()
    try:
        time.sleep(0.1)
        link.motors(True)
        assert link.stats["retries"] == 1
        assert esp.executed["MOTOR"] == 1
    finally:
        link.close()


def test_no_ack_raises():
    esp = FakeEsp(drop_acks=100)
    link = EspLink(esp, ack_timeout=0.03, retries=2).start()
    try:
        link.send("STOP")
        assert False
    except LinkError:
        assert link.stats["ack_timeouts"] == 1
    finally:
        link.close()


def test_heartbeat_loss_stops_motors():
    esp = FakeEsp()
    link = EspLink(esp, ack_timeout=0.1).start()
    try:
        time.sleep(0.1)
        link.motors(True)
        link.vel(300, 0)
        link.running = False
        time.sleep(0.6)
        assert esp.hb_timed_out and not esp.motor_en and esp.v == 0
        mark = link.event_mark()
        link.start()
        assert link.wait_event("HB_OK", 1.0, since=mark)
        time.sleep(0.1)
        assert not link.tel.flag(F_HB_TIMEOUT) and not link.tel.flag(F_MOTOR_EN)
    finally:
        link.close()


def test_estop_blocks_motion():
    esp = FakeEsp()
    link = EspLink(esp, ack_timeout=0.1).start()
    try:
        time.sleep(0.1)
        link.motors(True)
        mark = link.event_mark()
        esp.set_estop(True)
        assert link.wait_event("ESTOP", 1.0, since=mark)["arg"] == "1"
        assert link.send("VEL", 100, 0) == ACK_ESTOP
        assert link.stop() == ACK_OK
    finally:
        link.close()


def build_firmware_host():
    gpp = shutil.which("g++")
    if not gpp:
        return None
    exe = os.path.join(tempfile.mkdtemp(), "host_test")
    subprocess.run([gpp, "-std=c++11", "-Wall", "-Werror", "-O1", "-o", exe, os.path.join(FW, "..", "host_test", "host_test.cpp")], check=True)
    return exe


def run_fw(exe, lines):
    p = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True, timeout=10)
    frames, calls = [], []
    for ln in p.stdout.splitlines():
        if ln.startswith("$"):
            frames.append(decode(ln.encode()))
        elif ln:
            calls.append(ln)
    return frames, calls


def test_firmware_core_matches_python():
    exe = build_firmware_host()
    if exe is None:
        print("g++ not found, firmware cross-test skipped")
        return
    E = lambda *a: encode(*a).decode().strip()
    bad = E("STOP", 50)
    bad = bad[:-1] + ("0" if bad[-1] != "0" else "1")
    frames, calls = run_fw(exe, [
        "T 10", E("HB", 1), E("PING", 2, 123456),
        E("VEL", 3, 100, 0), E("MOTOR", 4, 1), E("VEL", 5, 250, -500), E("VEL", 5, 250, -500),
        E("ARM", 6, "L", 0, 750, -1150, 400, 0, 800), E("SERVO", 7, 1), E("ARM", 8, "R", 0, 750, -1150, 400, 0, 800),
        E("FOO", 9), E("TURN", 10, 900), E("ARM", 11, "Q", 1, 2, 3, 4, 5, 6),
        bad, "garbage", "E 1", E("FOLLOW", 12, 150), E("STOP", 13), "E 0", "TEL",
        "T 500", E("HB", 14), "STATS",
    ])
    acks = {s: int(f[0]) for k, s, f in frames if k == "ACK"}
    assert acks == {3: ACK_DISABLED, 4: ACK_OK, 5: ACK_OK, 6: ACK_DISABLED, 7: ACK_OK, 8: ACK_OK, 9: ACK_UNKNOWN,
                    10: ACK_BAD_ARGS, 11: ACK_BAD_ARGS, 12: ACK_ESTOP, 13: ACK_OK}
    assert sum(1 for k, s, f in frames if k == "ACK" and s == 5) == 2
    assert calls.count("CALL VEL 250 -500") == 1
    assert "CALL ARM R 0 750 -1150 400 0 800" in calls
    pong = [f for k, s, f in frames if k == "PONG"][0]
    assert pong[0] == "123456"
    tel = parse_tel(*[(s, f) for k, s, f in frames if k == "TEL"][0])
    assert tel.enc == [-5, 0, 0, 123456] and tel.heading_deg == 90.0 and tel.battery_v == 11.8 and tel.last_hb == 1
    evts = [f[0] for k, s, f in frames if k == "EVT"]
    assert evts == ["HB_TIMEOUT", "HB_OK"] and "CALL WATCHDOG" in calls
    assert calls[-1].split()[2:] == ["1", "1"]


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
