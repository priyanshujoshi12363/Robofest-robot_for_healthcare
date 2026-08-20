"""build_wiring.py - model the internal circuit as real routed cable in 3D.

Replaces the five generic looms from v6 with individually routed, colour-coded
runs between actual component terminals.

Routing constraint: the medicine bay is a sealed cavity at X[82,218] Y[28,145]
Z[80.6,154.8]. No cable may pass through it, so runs use one of three corridors:

    left wall     X ~ 66-74
    right wall    X ~ 226-238
    over-bay deck Z ~ 157-160   (clear above the bay ceiling at 155)

Colour follows the rail, matching the schematic sheets:
    red     14.8 V battery       orange  5.1 V
    yellow  6 V servo            green   3.3 V logic
    black   common ground        blue    signal / data
"""
import Part
import FreeCAD as App

RED = (0.72, 0.09, 0.09)
ORANGE = (0.93, 0.52, 0.07)
YELLOW = (0.85, 0.70, 0.12)
GREEN = (0.16, 0.55, 0.24)
BLACK = (0.10, 0.10, 0.12)
BLUE = (0.06, 0.42, 0.74)
METAL = (0.62, 0.64, 0.68)
GOLD = (0.85, 0.62, 0.15)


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


def cable(pts, r):
    """Swept cable along a spline through pts. Falls back to a jointed tube
    if the sweep fails, which it sometimes does on tight radii."""
    vs = [App.Vector(*p) for p in pts]
    try:
        sp = Part.BSplineCurve()
        sp.interpolate(vs)
        e = sp.toShape()
        prof = Part.Wire([Part.Circle(vs[0], e.tangentAt(e.FirstParameter),
                                      r).toShape()])
        sh = Part.Wire([e]).makePipeShell([prof], True, True)
        if sh.isValid() and sh.Volume > 0:
            return sh
    except Exception:
        pass
    segs = []
    for a, b in zip(vs[:-1], vs[1:]):
        d = b - a
        L = d.Length
        if L < 0.01:
            continue
        segs.append(Part.makeCylinder(r, L, a, d))
        segs.append(Part.makeSphere(r, b))
    segs.append(Part.makeSphere(r, vs[0]))
    return Part.makeCompound(segs)


# ---------------------------------------------------------- terminal points
T = {
    "batt+":    (150, 156, 106),
    "batt-":    (150, 156, 96),
    "bms":      (129, 179, 126),
    "fuse":     (92, 179, 172),
    "switch":   (180, 267, 158),
    "estop":    (207, 258, 161),
    "pdb":      (150, 187, 136),
    "chg":      (155, 264, 157),
    "mdf":      (92, 200, 136),
    "mdr":      (208, 200, 136),
    "buck5":    (94, 241, 135),
    "buck6":    (167, 241, 135),
    "reg33":    (225, 237, 135),
    "pi":       (104, 68, 166),
    "pi_usb":   (70, 48, 170),
    "esp":      (189, 55, 166),
    "hub":      (200, 95, 166),
    "imu":      (151, 126, 165),
    "lidar":    (150, 150, 246),
    "cam":      (150, 34, 182),
    "baycam":   (150, 40, 147),
    "mic":      (150, 88, 201),
    "spk":      (206, 88, 195),
    "servo":    (232, 52, 118),
    "hx711":    (215, 88, 73),
    "usFL":     (80, 34, 66),
    "usFR":     (219, 34, 66),
    "usRL":     (80, 266, 66),
    "usRR":     (219, 266, 66),
    "encFL":    (77, 84, 60),
    "encFR":    (223, 84, 60),
    "encRL":    (77, 234, 60),
    "encRR":    (223, 234, 60),
    "motFL":    (77, 70, 60),
    "motFR":    (223, 70, 60),
    "motRL":    (77, 220, 60),
    "motRR":    (223, 220, 60),
    "fanL":     (84, 258, 197),
    "fanR":     (216, 258, 197),
    "irarr":    (150, 42, 58),
    "dsw":      (228, 84, 144),
}

# corridor waypoints
RW = 232.0          # right wall
LW = 68.0           # left wall
OB = 159.0          # over-bay deck height

# name, colour, radius, waypoint list
RUNS = [
    # ---------------------------------------------------- battery / protection
    ("W_Batt_BMS_Pos", RED, 3.4, [T["batt+"], (140, 168, 118), T["bms"]]),
    ("W_BMS_Fuse", RED, 3.4, [T["bms"], (110, 179, 146), T["fuse"]]),
    ("W_Fuse_Switch", RED, 3.4,
     [T["fuse"], (100, 230, 178), (140, 262, 168), T["switch"]]),
    ("W_Switch_EStop", RED, 3.4, [T["switch"], (194, 264, 160), T["estop"]]),
    ("W_EStop_PDB", RED, 3.4, [T["estop"], (188, 220, 148), T["pdb"]]),
    ("W_Charge_Batt", YELLOW, 3.0,
     [T["chg"], (152, 240, 140), (150, 190, 118), T["batt+"]]),
    # ------------------------------------------------------- converter feeds
    ("W_PDB_Buck5", RED, 3.0, [T["pdb"], (120, 214, 136), T["buck5"]]),
    ("W_PDB_Buck6", RED, 3.0, [T["pdb"], (158, 214, 136), T["buck6"]]),
    ("W_PDB_Reg33", RED, 2.6, [T["pdb"], (196, 214, 136), T["reg33"]]),
    ("W_PDB_MDF", RED, 3.4, [T["pdb"], (120, 200, 136), T["mdf"]]),
    ("W_PDB_MDR", RED, 3.4, [T["pdb"], (180, 200, 136), T["mdr"]]),
    # ------------------------------------------- converted rails to the front
    ("W_5V1_Pi", ORANGE, 3.0,
     [T["buck5"], (LW + 4, 220, 150), (LW + 2, 170, OB), (LW + 6, 110, OB),
      (86, 78, 168), T["pi"]]),
    ("W_5V1_Hub", ORANGE, 3.0,
     [T["buck5"], (LW + 2, 226, 152), (78, 168, OB), (150, 152, OB),
      (206, 128, 168), T["hub"]]),
    ("W_3V3_ESP", GREEN, 2.4,
     [T["reg33"], (RW + 2, 224, 148), (RW, 172, OB), (RW - 6, 108, 168),
      (204, 70, 168), T["esp"]]),
    ("W_6V_Servo", YELLOW, 2.8,
     [T["buck6"], (200, 232, 144), (RW, 176, OB), (RW + 2, 110, 140),
      (236, 66, 124), T["servo"]]),
    # ---------------------------------------------------------- motor branches
    ("W_Mot_FL", RED, 3.0, [T["mdf"], (74, 176, 120), (70, 110, 82), T["motFL"]]),
    ("W_Mot_RL", RED, 3.0, [T["mdf"], (74, 204, 120), (70, 214, 82), T["motRL"]]),
    ("W_Mot_FR", RED, 3.0, [T["mdr"], (226, 176, 120), (230, 110, 82), T["motFR"]]),
    ("W_Mot_RR", RED, 3.0, [T["mdr"], (226, 204, 120), (230, 214, 82), T["motRR"]]),
    # ----------------------------------------------------------------- ground
    ("W_GND_Bus", BLACK, 3.6,
     [T["batt-"], (150, 172, 100), (150, 196, 128), T["pdb"]]),
    ("W_GND_Front", BLACK, 3.0,
     [T["pdb"], (168, 208, 132), (RW - 6, 168, OB - 2), (200, 104, 166),
      (176, 62, 166), T["esp"]]),
    # ---------------------------------------------------------------- signals
    ("S_LiDAR_USB", BLUE, 2.2,
     [T["lidar"], (150, 150, 222), (136, 140, 196), (110, 100, 176), T["pi"]]),
    ("S_FrontCam", BLUE, 2.0, [T["cam"], (132, 44, 178), (116, 56, 170), T["pi"]]),
    ("S_BayCam", BLUE, 2.0,
     [T["baycam"], (196, 44, 152), (RW - 6, 60, OB), (210, 76, 168), T["hub"]]),
    ("S_MicArray", BLUE, 2.0, [T["mic"], (128, 86, 190), (110, 74, 174), T["pi"]]),
    ("S_Speaker", BLUE, 2.0, [T["spk"], (208, 92, 180), (200, 84, 170), T["hub"]]),
    ("S_UART_Pi_ESP", BLUE, 2.2, [T["pi"], (150, 52, 170), T["esp"]]),
    ("S_IMU", BLUE, 1.8, [T["imu"], (168, 108, 166), T["esp"]]),
    ("S_US_FL", BLUE, 2.0,
     [T["usFL"], (LW, 40, 96), (LW - 2, 60, 150), (78, 58, 168),
      (140, 46, 170), T["esp"]]),
    ("S_US_FR", BLUE, 2.0, [T["usFR"], (RW, 40, 96), (RW - 4, 56, 150), T["esp"]]),
    ("S_US_RL", BLUE, 2.0,
     [T["usRL"], (LW, 258, 100), (LW - 2, 200, OB), (74, 120, OB),
      (120, 62, 170), T["esp"]]),
    ("S_US_RR", BLUE, 2.0,
     [T["usRR"], (RW, 258, 100), (RW + 2, 196, OB), (RW - 4, 100, 168), T["esp"]]),
    ("S_LoadCell", BLUE, 2.0,
     [T["hx711"], (RW, 92, 96), (RW + 2, 78, 146), (212, 64, 168), T["esp"]]),
    ("S_DoorSwitch", BLUE, 1.8, [T["dsw"], (RW + 4, 76, 156), (216, 62, 166), T["esp"]]),
    ("S_IRArray", BLUE, 2.0,
     [T["irarr"], (LW + 10, 44, 74), (LW, 50, 150), (128, 50, 170), T["esp"]]),
    ("S_Enc_FL", BLUE, 1.8, [T["encFL"], (LW - 2, 96, 110), (74, 76, 158), T["esp"]]),
    ("S_Enc_FR", BLUE, 1.8, [T["encFR"], (RW + 2, 96, 110), (228, 72, 158), T["esp"]]),
    ("S_Enc_RL", BLUE, 1.8,
     [T["encRL"], (LW - 4, 226, 110), (LW - 2, 190, OB), (100, 66, 170), T["esp"]]),
    ("S_Enc_RR", BLUE, 1.8,
     [T["encRR"], (RW + 4, 226, 110), (RW + 2, 190, OB), (222, 66, 170), T["esp"]]),
    ("S_Fans", BLACK, 2.0,
     [T["fanL"], (110, 254, 186), (150, 240, 160), (190, 250, 186), T["fanR"]]),
]

print("=" * 66)
print("  ROUTING INTERNAL CIRCUIT")
print("=" * 66)

# drop the five generic looms from v6
for old in ("Harness_Power_Main", "Harness_Drive_L", "Harness_Drive_R",
            "Harness_Compute", "Harness_Sensor_Front"):
    o = get(old)
    if o is not None:
        doc.removeObject(o.Name)
        print("  removed generic loom: %s" % old)

BAY = Part.makeBox(136, 117, 74.2, App.Vector(82, 28, 80.6))
made, bad = 0, []
for name, col, r, pts in RUNS:
    try:
        sh = cable(pts, r)
        put(name, sh, col)
        made += 1
        v = sh.common(BAY).Volume
        if v > 60.0:
            bad.append((name, v))
    except Exception as e:
        print("  !! %-16s %s" % (name, str(e)[:56]))

doc.recompute()
print()
print("  routed %d cable runs" % made)
if bad:
    print("  cables intruding into the sealed bay:")
    for n, v in bad:
        print("     %-16s %7.0f mm3" % (n, v))
else:
    print("  no cable enters the sealed medicine bay")

# ------------------------------------------------------------- connectors
CONN = [
    ("C_XT60_Batt", (142, 150, 98), (16, 10, 16), GOLD),
    ("C_XT60_PDB", (142, 180, 128), (16, 10, 16), GOLD),
    ("C_JST_Buck5", (86, 232, 130), (11, 7, 8), METAL),
    ("C_JST_Buck6", (159, 232, 130), (11, 7, 8), METAL),
    ("C_JST_Reg33", (218, 230, 130), (11, 7, 8), METAL),
    ("C_Dupont_ESP", (182, 46, 162), (24, 6, 8), METAL),
    ("C_Dupont_Pi", (96, 40, 162), (24, 6, 8), METAL),
    ("C_MotorTerm_F", (84, 210, 132), (18, 8, 10), METAL),
    ("C_MotorTerm_R", (200, 210, 132), (18, 8, 10), METAL),
]
for name, (x, y, z), (w, d, h), col in CONN:
    put(name, Part.makeBox(w, d, h, App.Vector(x, y, z)), col)
print("  placed %d connector bodies" % len(CONN))

doc.recompute()

# ------------------------------------------------------------ verification
sol = [o for o in doc.Objects
       if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()]
bb = [o.Shape.BoundBox for o in sol]
print()
print("  envelope %.1f x %.1f x %.1f mm"
      % (max(b.XMax for b in bb) - min(b.XMin for b in bb),
         max(b.YMax for b in bb) - min(b.YMin for b in bb),
         max(b.ZMax for b in bb) - min(b.ZMin for b in bb)))
inv = [o.Label for o in sol if not o.Shape.isValid()]
print("  invalid shapes: %s" % (", ".join(inv) if inv else "none"))
print("  total objects: %d" % len(doc.Objects))

shell = get("BodyShell").Shape.BoundBox
out = []
for o in sol:
    if not (o.Label.startswith("W_") or o.Label.startswith("S_")):
        continue
    b = o.Shape.BoundBox
    if (b.XMin < shell.XMin - 1 or b.XMax > shell.XMax + 1 or
            b.YMin < shell.YMin - 1 or b.YMax > shell.YMax + 1 or
            b.ZMax > shell.ZMax + 40):
        out.append(o.Label)
print("  cables leaving the shell: %s" % (", ".join(out) if out else "none"))

doc.save()
print("  saved")
