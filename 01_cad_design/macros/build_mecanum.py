"""build_mecanum.py - replace the all-terrain wheels with 60 mm mecanum wheels.

Target part: 60 mm mecanum wheel with clamp hub, medium omnidirectional.

Geometry consequence, handled here rather than ignored:
    the wheel radius drops 60 -> 30 mm, so the axle centre drops 30 mm. The
    motors are coaxial with the wheels (clamp hub straight onto the shaft), so
    every part rigidly attached to the chassis has to come down 30 mm with it.
    Ground level stays Z = 0.

Roller handedness alternates, which is what makes a mecanum drive work:
    FL and RR  =  right hand  (rollers at +45 deg)
    FR and RL  =  left  hand  (rollers at -45 deg)
Getting this wrong gives a robot that cannot strafe.
"""
import math
import Part
import FreeCAD as App

WHEEL_D = 60.0          # outside diameter over the rollers
WHEEL_W = 26.0          # overall width
N_ROLL = 9
ROLL_LEN = 25.0
ROLL_R = 6.2            # roller max radius
HUB_D = 26.0
HUB_W = 22.0
SHAFT_D = 6.0
DROP = 30.0             # how far the rest of the robot comes down

TYRE = (0.13, 0.13, 0.15)
ROLLER = (0.28, 0.30, 0.34)
HUBC = (0.80, 0.55, 0.10)
SHAFTC = (0.60, 0.62, 0.66)

# wheel centres after the change. X is the axle direction.
# left wheels sit just outboard of the motors at X 60; right of those at X 240.
WHEELS = {
    "Wheel_WFL": (30.0, 56.0, 70.0, +1),
    "Wheel_WRL": (30.0, 56.0, 220.0, -1),
    "Wheel_WFR": (244.0, 270.0, 70.0, -1),
    "Wheel_WRR": (244.0, 270.0, 220.0, +1),
}
ZC = WHEEL_D / 2.0      # axle height = 30


def get(label):
    o = doc.getObject(label)
    if o is None:
        o = next((k for k in doc.Objects if k.Label == label), None)
    return o


def put(label, shape, color):
    o = get(label)
    if o is None:
        o = doc.addObject("Part::Feature", label.replace(" ", "_"))
    o.Placement = App.Placement()
    o.Shape = shape
    o.Placement = App.Placement()
    o.Label = label
    if o.ViewObject:
        o.ViewObject.ShapeColor = color
    return o


def barrel(centre, axis, length, rmax, n=6):
    """Mecanum roller: a barrel, fat in the middle, tapering at both ends."""
    ax = App.Vector(*axis)
    ax.normalize()
    ref = App.Vector(0, 0, 1)
    if abs(ax.dot(ref)) > 0.9:
        ref = App.Vector(0, 1, 0)
    u = ax.cross(ref)
    u.normalize()
    wires = []
    for i in range(n + 1):
        t = -0.5 + float(i) / n                    # -0.5 .. +0.5
        r = rmax * (1.0 - 0.62 * (2.0 * t) ** 2)
        r = max(r, 1.2)
        c = App.Vector(*centre) + ax * (t * length)
        wires.append(Part.Wire([Part.Circle(c, ax, r).toShape()]))
    return Part.makeLoft(wires, True, False)


def mecanum(x0, x1, yc, hand):
    """One wheel. hand = +1 right-hand rollers, -1 left-hand."""
    w = x1 - x0
    xc = (x0 + x1) / 2.0
    axis_x = App.Vector(1, 0, 0)
    parts = []

    # clamp hub with a split-collar slot and two clamp screws
    hub = Part.makeCylinder(HUB_D / 2.0, HUB_W,
                            App.Vector(xc - HUB_W / 2.0, yc, ZC), axis_x)
    hub = hub.cut(Part.makeCylinder(SHAFT_D / 2.0, HUB_W + 4,
                                    App.Vector(xc - HUB_W / 2.0 - 2, yc, ZC),
                                    axis_x))
    hub = hub.cut(Part.makeBox(HUB_W + 4, 1.8, HUB_D,
                               App.Vector(xc - HUB_W / 2.0 - 2, yc - 0.9, ZC)))
    parts.append(("hub", hub))
    for s in (-1, 1):
        parts.append(("screw", Part.makeCylinder(
            1.6, 14, App.Vector(xc + s * 6, yc - 7, ZC + 8),
            App.Vector(0, 1, 0))))

    # two side plates carrying the roller pins
    for sx in (x0, x1 - 3.0):
        pl = Part.makeCylinder(WHEEL_D / 2.0 - ROLL_R * 0.55, 3.0,
                               App.Vector(sx, yc, ZC), axis_x)
        pl = pl.cut(Part.makeCylinder(HUB_D / 2.0 - 3, 5.0,
                                      App.Vector(sx - 1, yc, ZC), axis_x))
        parts.append(("plate", pl))

    # rollers on 45 degree axes
    rmount = WHEEL_D / 2.0 - ROLL_R
    c45 = math.cos(math.radians(45.0))
    s45 = math.sin(math.radians(45.0))
    for k in range(N_ROLL):
        th = 2.0 * math.pi * k / N_ROLL
        py = yc + rmount * math.cos(th)
        pz = ZC + rmount * math.sin(th)
        # tangent in the wheel plane at this angular position
        ty, tz = -math.sin(th), math.cos(th)
        ax = (c45, hand * s45 * ty, hand * s45 * tz)
        try:
            parts.append(("roller", barrel((xc, py, pz), ax, ROLL_LEN, ROLL_R)))
        except Exception:
            d = App.Vector(*ax)
            d.normalize()
            parts.append(("roller", Part.makeCylinder(
                ROLL_R * 0.8, ROLL_LEN,
                App.Vector(xc, py, pz) - d * (ROLL_LEN / 2.0), d)))
    return parts


print("=" * 66)
print("  MECANUM WHEEL CONVERSION")
print("=" * 66)
print("  target: 60 mm mecanum, clamp hub, %d rollers at 45 deg" % N_ROLL)

# ------------------------------------------- 1. drop everything but the wheels
moved = 0
for o in doc.Objects:
    if not (hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()):
        continue
    if o.Label in WHEELS:
        continue
    o.Placement.Base = o.Placement.Base + App.Vector(0, 0, -DROP)
    moved += 1
doc.recompute()
print("  lowered %d parts by %.0f mm to match the smaller axle height"
      % (moved, DROP))

# ------------------------------------------------------ 2. build the wheels
for name, (x0, x1, yc, hand) in WHEELS.items():
    grp = mecanum(x0, x1, yc, hand)
    put(name, Part.makeCompound([s for _, s in grp if _ == "hub"]
                                + [s for _, s in grp if _ == "plate"]), HUBC)
    put(name + "_Rollers",
        Part.makeCompound([s for t, s in grp if t == "roller"]), ROLLER)
    put(name + "_Clamp",
        Part.makeCompound([s for t, s in grp if t == "screw"]), SHAFTC)
    b = get(name).Shape.BoundBox
    print("  %-12s %s hand   X[%.0f,%.0f]  Y %.0f  axle Z %.0f"
          % (name, "right" if hand > 0 else "left ", b.XMin, b.XMax, yc, ZC))

doc.recompute()

# --------------------------------------------------------- 3. verification
sol = [o for o in doc.Objects
       if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()]
bb = [o.Shape.BoundBox for o in sol]
X = (min(b.XMin for b in bb), max(b.XMax for b in bb))
Y = (min(b.YMin for b in bb), max(b.YMax for b in bb))
Z = (min(b.ZMin for b in bb), max(b.ZMax for b in bb))
print()
print("  envelope  %.1f x %.1f x %.1f mm" % (X[1] - X[0], Y[1] - Y[0], Z[1] - Z[0]))
for ax, lo, hi in (("X", X[0], X[1]), ("Y", Y[0], Y[1]), ("Z", Z[0], Z[1])):
    print("    %s  %7.1f .. %7.1f   margin to 300: %6.1f"
          % (ax, lo, hi, 300.0 - (hi - lo)))

wheel_names = set(WHEELS) | {n + "_Rollers" for n in WHEELS} | \
              {n + "_Clamp" for n in WHEELS}
gnd = min(o.Shape.BoundBox.ZMin for o in sol if o.Label not in wheel_names)
print()
print("  ground clearance  %.1f mm   (was 48.0)" % gnd)
low = sorted((o for o in sol if o.Label not in wheel_names),
             key=lambda o: o.Shape.BoundBox.ZMin)[:4]
for o in low:
    print("     lowest: %-18s Z %.1f" % (o.Label, o.Shape.BoundBox.ZMin))

wf = get("Wheel_WFL").Shape.BoundBox
wr = get("Wheel_WRL").Shape.BoundBox
tr = get("Wheel_WFR").Shape.BoundBox.XMax - wf.XMin
print()
print("  wheel diameter    %.1f mm" % max(wf.ZLength, wf.YLength))
print("  wheel width       %.1f mm" % wf.XLength)
print("  track (outer)     %.1f mm   (was 282)" % tr)
print("  wheelbase         %.1f mm" % (wr.Center.y - wf.Center.y))
print("  track : wheelbase %.2f" % (tr / (wr.Center.y - wf.Center.y)))

inv = [o.Label for o in sol if not o.Shape.isValid()]
print()
print("  invalid shapes: %s" % (", ".join(inv) if inv else "none"))
print("  total solids  : %d" % len(sol))
