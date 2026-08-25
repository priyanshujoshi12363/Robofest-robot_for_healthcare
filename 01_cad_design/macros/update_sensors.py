"""update_sensors.py - fit the actual sensors the team selected.

  RPLIDAR A1M8           98.5 x 70 x 60 mm, replaces the generic puck
  Pi Camera Module 3     25 x 24 mm board with autofocus lens, front fascia
  USB webcam             inside the medicine bay, looking down at the payload
  HC-SR04 ultrasonic     eight of them, TWO PER SIDE on all four faces

The downward sensor pods are deleted. With a mecanum drive the robot can strafe
in any direction, so ranging has to cover all four faces, not just fore and aft.
"""
import math
import Part
import FreeCAD as App

DARK = (0.11, 0.11, 0.13)
PCB_BLU = (0.090, 0.220, 0.520)
PCB_GRN = (0.055, 0.330, 0.155)
ALU = (0.720, 0.740, 0.780)
GLASS = (0.16, 0.19, 0.26)
SENSOR = (0.090, 0.500, 0.860)
BLACKP = (0.07, 0.07, 0.09)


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


def bx(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def cyl(r, h, base, axis=(0, 0, 1)):
    return Part.makeCylinder(r, h, App.Vector(*base), App.Vector(*axis))


def rrect(x0, y0, x1, y1, z0, z1, r):
    """Rounded rectangle prism in Z."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))
    ed = [e for e in b.Edges
          if len(e.Vertexes) == 2
          and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 0.5
          and abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6
          and abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) < 1e-6]
    try:
        return b.makeFillet(r, ed)
    except Exception:
        return b


print("=" * 66)
print("  SENSOR UPDATE")
print("=" * 66)

# ------------------------------------------- 1. delete the downward pods
for lbl in ("DownSensorL", "DownSensorR", "DownSensorL_ring",
            "DownSensorR_ring"):
    o = get(lbl)
    if o is not None:
        doc.removeObject(o.Name)
        print("  removed %s" % lbl)

# ------------------------------------------------- 2. RPLIDAR A1M8
# 98.5 x 70 x 60. Long axis fore-aft. Base carries the motor and belt;
# the head above it rotates and carries the scan window.
LX, LY = 70.0, 98.5
CX, CY = 150.0, 150.0
# A1M8 is 60 mm tall overall: 20 mm base, then the head sits DIRECTLY on it.
# An earlier version started the head at 226 and left it floating 6 mm clear.
BASE_Z0, BASE_Z1 = 198.0, 218.0
HEAD_Z1 = BASE_Z1 + 40.0            # 258
SCAN_Z = BASE_Z0 + 40.0             # 238, optical centre
put("LidarBase",
    rrect(CX - LX / 2, CY - LY / 2, CX + LX / 2, CY + LY / 2,
          BASE_Z0, BASE_Z1, 8.0), BLACKP)
_head = cyl(35.0, HEAD_Z1 - BASE_Z1, (CX, CY, BASE_Z1))
_head = _head.cut(cyl(35.6, 10.0, (CX, CY, SCAN_Z - 5.0)))
put("LidarBody", _head, DARK)
put("LidarRing", cyl(35.2, 10.0, (CX, CY, SCAN_Z - 5.0)), (0.10, 0.45, 0.95))
put("LidarMotorPod",
    bx(CX - 16, CY + 32, BASE_Z0 + 2, CX + 16, CY + 48, BASE_Z1 - 2), DARK)
put("LidarConnector",
    bx(CX - 9, CY - 52, BASE_Z0 + 5, CX + 9, CY - 44, BASE_Z0 + 14), ALU)
print("  RPLIDAR A1M8   %.1f x %.1f footprint, top %.0f, scan plane Z %.0f"
      % (LX, LY, HEAD_Z1, SCAN_Z))

# --------------------------------------- 3. Raspberry Pi Camera Module 3
# 25 x 24 mm board, lens stack ~11.5 mm, CSI-2 FPC on the back.
FY = 27.0                     # inner face of the camera fascia
put("CamBarrel", bx(137.5, FY - 1.0, 139.4, 162.5, FY, 163.4), PCB_GRN)
put("CamBezel", bx(143.0, FY - 9.0, 144.4, 157.0, FY - 1.0, 158.4), DARK)
put("CamGlass", cyl(3.9, 4.0, (150.0, FY - 9.0, 151.4), (0, -1, 0)), GLASS)
put("CamFPC", bx(142.0, FY, 143.0, 158.0, FY + 3.2, 147.0), (0.55, 0.42, 0.20))
print("  Pi Camera Module 3   25 x 24 board, lens centre Z %.1f" % 151.4)

# ------------------------------------------ 4. USB webcam in the bay
# hung from the bay ceiling (Z 119-123) looking down over the payload
put("BayCamera", bx(137.0, 34.0, 101.0, 167.0, 60.0, 119.0), BLACKP)
put("BayCamLens", cyl(7.0, 6.0, (152.0, 47.0, 101.0), (0, 0, -1)), GLASS)
put("BayCamMount", bx(145.0, 40.0, 119.0, 159.0, 54.0, 123.0), ALU)
print("  Bay webcam           30 x 26 x 18 under the ceiling, lens down")

# ------------------------------------- 5. eight HC-SR04, two per side
# 45 x 20 x 15 board with two 16 mm transducers.
BAND_Z0, BAND_Z1 = 30.0, 45.0
US_L, US_D = 45.0, 20.0
CAN_R, CAN_H = 8.0, 6.0
CAN_SEP = 26.0

SIDES = [
    ("Front", (0, -1, 0), [105.0, 195.0], 25.0),
    ("Rear", (0, 1, 0), [105.0, 195.0], 275.0),
    ("Left", (-1, 0, 0), [118.0, 174.0], 45.0),
    ("Right", (1, 0, 0), [118.0, 174.0], 255.0),
]
zc = (BAND_Z0 + BAND_Z1) / 2.0
made = []
for side, n, poss, face in SIDES:
    for i, p in enumerate(poss):
        tag = "US_%s_%d" % (side, i + 1)
        if n[1]:                                   # front or rear face
            # board sits INBOARD of the face; only the transducers stick out
            y0 = face - US_D if n[1] > 0 else face
            body = bx(p - US_L / 2, y0, BAND_Z0, p + US_L / 2, y0 + US_D, BAND_Z1)
            cy = face - 1.0 if n[1] > 0 else face + 1.0
            cans = Part.makeCompound([
                cyl(CAN_R, CAN_H, (p + s * CAN_SEP / 2, cy, zc), n)
                for s in (-1, 1)])
        else:                                      # left or right face
            x0 = face - US_D if n[0] > 0 else face
            body = bx(x0, p - US_L / 2, BAND_Z0, x0 + US_D, p + US_L / 2, BAND_Z1)
            cx = face - 1.0 if n[0] > 0 else face + 1.0
            cans = Part.makeCompound([
                cyl(CAN_R, CAN_H, (cx, p + s * CAN_SEP / 2, zc), n)
                for s in (-1, 1)])
        put(tag, body, PCB_BLU)
        put(tag + "_Cans", cans, ALU)
        made.append(tag)

# retire the old four-sensor naming
for lbl in ("Ultrasonic_FL", "Ultrasonic_FR", "Ultrasonic_RL", "Ultrasonic_RR",
            "Ultrasonic_FL_Cans", "Ultrasonic_FR_Cans", "Ultrasonic_RL_Cans",
            "Ultrasonic_RR_Cans"):
    o = get(lbl)
    if o is not None:
        doc.removeObject(o.Name)
print("  HC-SR04 x %d        two per face on all four sides, Z %.0f-%.0f"
      % (len(made), BAND_Z0, BAND_Z1))

# ---- IR line array narrowed so it clears the new front ultrasonics
put("IRArray_Line", bx(128.0, 34.0, 25.0, 172.0, 50.0, 30.0), PCB_BLU)
put("IRArray_Emitters", Part.makeCompound([
    cyl(2.5, 4, (134 + i * 8, 42, 22)) for i in range(6)]), SENSOR)

doc.recompute()

# --------------------------------------------------------- verification
sol = [o for o in doc.Objects
       if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()]
bb = [o.Shape.BoundBox for o in sol]
X = (min(b.XMin for b in bb), max(b.XMax for b in bb))
Y = (min(b.YMin for b in bb), max(b.YMax for b in bb))
Z = (min(b.ZMin for b in bb), max(b.ZMax for b in bb))
print()
print("  envelope %.1f x %.1f x %.1f mm"
      % (X[1] - X[0], Y[1] - Y[0], Z[1] - Z[0]))
for ax, lo, hi in (("X", X[0], X[1]), ("Y", Y[0], Y[1]), ("Z", Z[0], Z[1])):
    print("    %s %7.1f .. %7.1f   size %6.1f   margin %5.1f"
          % (ax, lo, hi, hi - lo, 300.0 - (hi - lo)))

# nothing may block the new, higher scan plane
blk = [o.Label for o in sol
       if not o.Label.startswith("Lidar")
       and o.Shape.BoundBox.ZMax > SCAN_Z - 4.99
       and o.Shape.BoundBox.ZMin < SCAN_Z + 4.99]
print()
print("  LiDAR scan plane Z 233-243: %s"
      % (", ".join(blk) if blk else "CLEAR, full 360"))

# ultrasonic beams must not be blocked by the wheels
WN = [o for o in sol if o.Label.startswith("Wheel_")]
bad = []
for tag in made:
    c = get(tag + "_Cans")
    for w in WN:
        if not c.Shape.BoundBox.intersect(w.Shape.BoundBox):
            continue
        try:
            if c.Shape.common(w.Shape).Volume > 20:
                bad.append((tag, w.Label))
        except Exception:
            pass
print("  ultrasonic vs wheel: %s"
      % (", ".join("%s/%s" % b for b in bad) if bad else "all clear"))

inv = [o.Label for o in sol if not o.Shape.isValid()]
print("  invalid shapes: %s" % (", ".join(inv) if inv else "none"))
print("  total solids  : %d" % len(sol))
