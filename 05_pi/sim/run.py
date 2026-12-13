import sys
import time

from brain.mission import Mission
from brain.perception import SimPerception
from brain.robot_io import SimRobot
from common.config import load
from sim.world import World


def build(arena=None, time_limit_s=600.0):
    cfg = load()
    world = World(arena) if arena else World()
    robot = SimRobot(world, cfg)
    per = SimPerception(cfg, robot)
    return world, robot, Mission(robot, per, cfg, time_limit_s)


def run_headless(seconds=300.0, arena=None, verbose=True):
    world, robot, m = build(arena)
    m.start()
    last_state = None
    while robot.now() < seconds and m.state not in ("DONE", "STOPPED"):
        m.tick()
        robot.step()
        if verbose and (m.state, m.nav.mode) != last_state:
            last_state = (m.state, m.nav.mode)
            print("%6.1fs  %-9s %-9s %s" % (robot.now(), m.state, m.nav.mode, m.why))
        if all(b["picked"] or b.get("dropped_at") for b in world.bottles) and not any(m.carry.values()):
            break
    return world, robot, m


if __name__ == "__main__":
    t = time.time()
    world, robot, m = run_headless(float(sys.argv[1]) if len(sys.argv) > 1 else 300.0)
    print("--- log")
    for e in m.log:
        print(e)
    print("delivered:", m.delivered, "detours:", m.nav.detours_done, "in zone ever:", any(world.in_zone(p) for p in robot.trail), "wall time %.1fs" % (time.time() - t))
