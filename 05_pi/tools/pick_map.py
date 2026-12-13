import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

LOGS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(LOGS, "pick_map.png")


def rect(ax, x0, x1, y0, y1, **kw):
    ax.add_patch(Rectangle((y0, x0), y1 - y0, x1 - x0, **kw))


fig, ax = plt.subplots(figsize=(11, 12))
rect(ax, -127.5, 122.5, -124, 124, fc="#30363d", ec="k", label="base plate")
rect(ax, -142, -13.5, -60, 60, fc="#d0d7de", ec="k", label="tower")
for x0, x1 in ((43.5, 113.5), (-113.5, -43.5)):
    for y0, y1 in ((-113, -93), (93, 113)):
        rect(ax, x0, x1, y0, y1, fc="#111", ec="k")
stats = {}
for side, col in (("L", "#cf222e"), ("R", "#1f6feb")):
    path = os.path.join(LOGS, "cad_grid_%s.json" % side)
    if not os.path.exists(path):
        continue
    r = json.load(open(path))
    ok = [p for p in r["picks"] if p["ok"]]
    bad = [p for p in r["picks"] if not p["ok"] and "reason" not in p]
    far = [p for p in r["picks"] if "reason" in p]
    stats[side] = (len(ok), len(bad), len(far), max((p.get("tcp_err_mm", 0) for p in ok), default=0))
    ax.scatter([p["y"] for p in ok], [p["x"] for p in ok], s=190, c="#2da44e", marker="o", edgecolors=col, linewidths=2)
    ax.scatter([p["y"] for p in bad], [p["x"] for p in bad], s=150, c="#fb8f44", marker="X", edgecolors=col)
    ax.scatter([p["y"] for p in far], [p["x"] for p in far], s=40, c="#bbb", marker=".")
    by = -88.0 if side == "L" else 88.0
    ax.plot(by, 4.5 - 9.0, marker="^", ms=16, color=col)
    ax.text(by, -30, "CAD %s arm" % ("Left" if side == "L" else "Right"), ha="center", color=col, weight="bold")
ax.scatter([], [], s=150, c="#2da44e", label="pick OK, no collision")
ax.scatter([], [], s=150, c="#fb8f44", marker="X", label="reachable but collides")
ax.scatter([], [], s=40, c="#bbb", marker=".", label="out of reach")
ax.axhline(122.5, color="k", lw=1, ls="--")
ax.text(150, 126, "front edge", fontsize=9)
ax.set_xlabel("y  (mm, robot left is +)")
ax.set_ylabel("x  (mm, forward)")
ax.invert_xaxis()
ax.set_aspect("equal")
ax.grid(alpha=.3)
ax.legend(loc="lower left", fontsize=9)
title = "MEDIBOT X1 pick map: 40 mm bottle on the floor, checked in CAD"
for s, (a, b, c, e) in stats.items():
    title += "\n%s arm: %d OK, %d collide, %d out of reach, worst claw error %.3f mm" % ("Left" if s == "L" else "Right", a, b, c, e)
ax.set_title(title, fontsize=11)
fig.savefig(OUT, dpi=70, bbox_inches="tight")
print(OUT)
