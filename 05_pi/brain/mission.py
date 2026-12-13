import collections
import math

from arm.approach import plan_on_line
from arm.kinematics import PARK, READY, Arm, Unreachable, Waypoint, move_ms, plan_pick, plan_place
from brain.nav import Nav
from brain.robot_io import Odom

DROP_LATERAL = 290.0


class Mission:
    def __init__(self, robot, perception, cfg, time_limit_s=600.0):
        self.robot, self.per, self.cfg = robot, perception, cfg
        self.nav = Nav(cfg)
        self.odom = Odom()
        self.state = "IDLE"
        self.why = "Waiting for START"
        self.carry = {"L": None, "R": None}
        self.delivered = []
        self.tracks = []
        self.done_spots = []
        self.log = collections.deque(maxlen=60)
        self.queue = []
        self.task = None
        self.last_cmd = None
        self.time_limit = time_limit_s
        self.t_start = None
        self.percept = None
        self.retries = 0
        self.flip = False
        self.arm_q = {"L": dict(PARK), "R": dict(PARK)}

    def say(self, msg):
        self.log.append((round(self.robot.now(), 1), self.state, msg))

    def start(self):
        if self.state == "IDLE":
            self.t_start = self.robot.now()
            self.state = "RUN"
            self.say("Mission started")

    def emergency_stop(self):
        self.robot.stop()
        self.state = "STOPPED"
        self.say("STOP pressed")

    def _send(self, cmd):
        if cmd == self.last_cmd and cmd[0] in ("FOLLOW", "STOP"):
            return
        self.last_cmd = cmd
        if cmd[0] == "FOLLOW":
            self.robot.follow(cmd[1])
        elif cmd[0] == "VEL":
            self.robot.vel(cmd[1], cmd[2])
        elif cmd[0] == "STOP":
            self.robot.stop()
        elif cmd[0] == "TURN":
            self.robot.turn(cmd[1])

    def free_arms(self):
        return tuple(s for s in "LR" if self.carry[s] is None)

    def _track(self, p):
        for t in self.tracks:
            t["seen"] = False
        for b in p.bottles:
            ox, oy = self.odom.to_odom(b["x"], b["y"])
            if any(math.hypot(ox - x, oy - y) < 250 for x, y in self.done_spots):
                continue
            best = min(self.tracks, key=lambda t: math.hypot(t["x"] - ox, t["y"] - oy), default=None)
            if best and math.hypot(best["x"] - ox, best["y"] - oy) < 150:
                k = 0.3
                best["x"] += k * (ox - best["x"])
                best["y"] += k * (oy - best["y"])
                best["hits"] += 1
                best["seen"] = True
            else:
                self.tracks.append({"x": ox, "y": oy, "hits": 1, "seen": True})
        self.tracks = [t for t in self.tracks if t["hits"] >= 2 or t["seen"]]

    def _waypoints_task(self, side, wps, then):
        self.queue = [("ARM", side, wp) for wp in wps]
        self.task = then

    def _run_queue(self):
        if not self.queue:
            return True
        kind, side, wp = self.queue[0]
        if self.robot.arm_busy(side):
            return False
        if isinstance(wp, Waypoint) and getattr(wp, "_sent", False):
            self.queue.pop(0)
            return not self.queue
        self.robot.arm(side, wp.q, wp.finger, wp.ms)
        self.arm_q[side] = dict(wp.q)
        wp._sent = True
        return False

    def tick(self):
        r = self.robot
        tel = r.telemetry()
        self.odom.update(tel["dist_mm"], tel["heading_rad"])
        p = self.per.sense()
        self.percept = p
        events = r.pop_events()
        if self.state in ("IDLE", "STOPPED", "DONE"):
            return
        if tel.get("estop"):
            self.state, self.why = "STOPPED", "E-stop pressed"
            return
        if self.t_start is not None and r.now() - self.t_start > self.time_limit:
            r.stop()
            self.state, self.why = "DONE", "Time limit reached"
            self.say(self.why)
            return
        self._track(p)
        getattr(self, "_s_" + self.state.lower())(p, tel, events)

    def _s_run(self, p, tel, events):
        if self.robot.turning():
            self.why = "Turning on the spot"
            return
        if self.task and self.task.get("turn_back"):
            self.task["turn_back"] = False
            self.robot.turn(180.0)
            self.last_cmd = None
            self.say("Turning back 180 to continue the route in the original direction")
            return
        cmd = self.nav.update(p, self.odom, tel)
        self.why = self.nav.why
        if self.nav.mode in ("LINE", "ROAD", "LINE_CAM") and not self.nav.detour:
            for side in "LR":
                room = self.carry[side]
                if room is None:
                    continue
                for m in p.markers:
                    if m["room"] == room and 0 < m["x"] < 900:
                        self._begin_delivery(side, m)
                        return
            if self.free_arms():
                for t in sorted(self.tracks, key=lambda t: math.hypot(*self.odom.to_robot(t["x"], t["y"]))):
                    if t["hits"] < 3:
                        continue
                    rx, ry = self.odom.to_robot(t["x"], t["y"])
                    if rx < 0:
                        continue
                    plans = plan_on_line((rx, ry), self.free_arms())
                    if plans:
                        self._begin_approach(t, plans[0])
                        return
        self._send(cmd)

    def _begin_approach(self, track, plan):
        self.task = {"track": track, "plan": plan, "d0": None}
        self.state = "APPROACH"
        self.say("Bottle at %.0f mm, %.0f mm sideways: %s arm, %s, drive %.0f mm along the line" % (
            *self.odom.to_robot(track["x"], track["y"]), plan.arm, "pivot 180 first" if plan.pivot_180 else "no pivot", plan.drive_mm))
        if plan.pivot_180:
            self.robot.turn(180.0)
            self.task["pivoting"] = True

    def _s_approach(self, p, tel, events):
        t = self.task
        if t.get("pivoting"):
            if self.robot.turning():
                self.why = "Turning 180 on the spot (staying on the line)"
                return
            t["pivoting"] = False
            rx, ry = self.odom.to_robot(t["track"]["x"], t["track"]["y"])
            plans = [o for o in plan_on_line((rx, ry), (t["plan"].arm,))]
            if not plans:
                self.say("After pivot the bottle is out of reach: skipping")
                self.done_spots.append((t["track"]["x"], t["track"]["y"]))
                self.state = "RUN"
                return
            t["plan"] = plans[0]
        rx, ry = self.odom.to_robot(t["track"]["x"], t["track"]["y"])
        want_x = t["plan"].bottle_after[0]
        err = rx - want_x
        if abs(err) < 6.0:
            self.robot.stop()
            self.last_cmd = ("STOP",)
            self._begin_pick(t)
            return
        v = math.copysign(min(self.cfg.robot.slow_mm_s, max(25.0, abs(err) * 1.5)), err)
        if v > 0 and tel["line_seen"]:
            self.robot.follow(v)
        else:
            self.robot.vel(v, 0.0)
        self.last_cmd = None
        self.why = "Driving along the line: bottle %.0f mm ahead of the pick spot" % err

    def _begin_pick(self, t):
        side = t["plan"].arm
        rx, ry = self.odom.to_robot(t["track"]["x"], t["track"]["y"])
        m = self.per.arm_measure(side, (rx, ry))
        if m is None:
            self.say("Arm camera does not see the bottle: skipping")
            self.done_spots.append((t["track"]["x"], t["track"]["y"]))
            self.tracks.remove(t["track"])
            self.state = "RUN"
            return
        try:
            wps = plan_pick(Arm(side), m, start=self.arm_q[side])
        except Unreachable as e:
            self.say("Pick refused by IK: %s" % e)
            self.done_spots.append((t["track"]["x"], t["track"]["y"]))
            self.tracks.remove(t["track"])
            self.state = "RUN"
            return
        a = Arm(side)
        bx, by = a.base_xy()
        carry_q = a.ik((bx + 175.0, by, 170.0))
        wps.append(Waypoint("carry", carry_q, wps[-1].finger, move_ms(wps[-1].q, carry_q, 60.0)))
        t["side"], t["measured"] = side, m
        self._waypoints_task(side, wps, t)
        self.state = "PICK"
        self.say("Arm camera: bottle at (%.0f, %.0f) - picking with %s arm, %d moves" % (m[0], m[1], side, len(wps)))

    def _s_pick(self, p, tel, events):
        self.why = "Arm %s: %s" % (self.task["side"], self.queue[0][2].name if self.queue else "done")
        if not self._run_queue():
            return
        side = self.task["side"]
        if not self.per.grip_ok(side):
            self.retries += 1
            self.say("Grip check failed (try %d)" % self.retries)
            if self.retries <= 2:
                self._begin_pick(self.task)
                return
            self.retries = 0
            self.done_spots.append((self.task["track"]["x"], self.task["track"]["y"]))
            self.state = "RUN"
            return
        self.retries = 0
        lab = self.per.read_label(side)
        room = lab["room"] or "unknown"
        self.carry[side] = room
        tr = self.task["track"]
        self.done_spots.append((tr["x"], tr["y"]))
        if tr in self.tracks:
            self.tracks.remove(tr)
        self.say("Mirage read the label: room %s (%s). %s arm is carrying it" % (room, lab["method"], side))
        self.task = {"turn_back": bool(self.task["plan"].pivot_180)}
        self.state = "RUN"
        self.last_cmd = None

    def _begin_delivery(self, side, marker):
        self.task = {"side": side, "marker": marker, "room": self.carry[side], "mx": None}
        self.state = "TO_DOOR"
        self.say("Room %s marker seen: delivering with %s arm" % (self.carry[side], side))

    def _s_to_door(self, p, tel, events):
        t = self.task
        seen = [m for m in p.markers if m["room"] == t["room"]]
        if seen:
            ox, oy = self.odom.to_odom(seen[0]["x"], seen[0]["y"])
            t["mx"] = (ox, oy)
        if t["mx"] is None:
            self.state = "RUN"
            return
        rx, ry = self.odom.to_robot(*t["mx"])
        a = Arm(t["side"])
        bx, by = a.base_xy()
        if t.get("pivoting"):
            if self.robot.turning():
                self.why = "Turning 180 so the %s arm faces room %s" % (t["side"], t["room"])
                return
            t["pivoting"] = False
            t["turned"] = True
            rx, ry = self.odom.to_robot(*t["mx"])
        if t.get("turned") or abs(rx - bx) < 15.0:
            self.robot.stop()
            self.last_cmd = ("STOP",)
            side_sign = -1.0 if t["side"] == "L" else 1.0
            if ry * side_sign < 0 and not t.get("turned"):
                self.robot.turn(180.0)
                self.flip = not self.flip
                t["pivoting"] = True
                self.say("Room %s is on the other side: turning 180 on the spot" % t["room"])
                return
            drop = (bx, by + side_sign * DROP_LATERAL)
            try:
                wps = plan_place(a, drop, start=self.arm_q[t["side"]])
            except Unreachable as e:
                self.say("Drop spot unreachable: %s" % e)
                self.state = "RUN"
                return
            wps.append(Waypoint("park", dict(PARK), 0.0, move_ms(READY, PARK)))
            self._waypoints_task(t["side"], wps, t)
            self.state = "PLACE"
            self.say("At room %s: placing the bottle %.0f mm beside the robot" % (t["room"], DROP_LATERAL))
            return
        nav_cmd = self.nav.update(p, self.odom, tel)
        if nav_cmd[0] == "FOLLOW":
            self.robot.follow(self.cfg.robot.slow_mm_s)
        else:
            self._send(nav_cmd)
        self.last_cmd = None
        self.why = "Driving to room %s door: %.0f mm to go" % (t["room"], rx - bx)

    def _s_place(self, p, tel, events):
        self.why = "Arm %s placing: %s" % (self.task["side"], self.queue[0][2].name if self.queue else "done")
        if not self._run_queue():
            return
        side = self.task["side"]
        self.delivered.append({"room": self.task["room"], "side": side, "t": round(self.robot.now(), 1)})
        self.say("Delivered to room %s" % self.task["room"])
        self.carry[side] = None
        room, mx = self.task["room"], self.task["mx"]
        more = [o for o in "LR" if self.carry[o] == room]
        if more:
            self.task = {"side": more[0], "marker": self.task["marker"], "room": room, "mx": mx}
            self.state = "TO_DOOR"
            self.say("The %s arm also carries room %s: delivering it here too" % (more[0], room))
            return
        self.task = {"turn_back": self.flip}
        self.flip = False
        self.state = "RUN"
        self.last_cmd = None

    def snapshot(self):
        p = self.percept
        return {
            "t": round(self.robot.now(), 1), "state": self.state, "why": self.why, "nav_mode": self.nav.mode,
            "carry": self.carry, "delivered": self.delivered, "detours": self.nav.detours_done,
            "pose": {"x": round(self.odom.x), "y": round(self.odom.y), "th_deg": round(math.degrees(self.odom.th), 1)},
            "zones": [[[round(x), round(y)] for x, y in h] for h in self.nav.memory.zones],
            "detour": None if not self.nav.detour else {k: (round(v, 3) if isinstance(v, float) else v) for k, v in self.nav.detour.items() if k != "zone"},
            "tracks": [{"x": round(t["x"]), "y": round(t["y"]), "hits": t["hits"]} for t in self.tracks],
            "log": list(self.log)[-15:],
            "lanes": None if p is None else {k: v for k, v in p.lanes.items() if k != "draw"},
            "front_clear": None if p is None or math.isinf(p.front_clear) else round(p.front_clear),
            "bottles_seen": 0 if p is None else len(p.bottles), "markers": [] if p is None else [m["room"] for m in p.markers],
        }
