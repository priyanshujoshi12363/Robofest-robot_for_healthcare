"""build_v9.py - MEDIBOT X1 v9: top half redesigned around the arm.

Starts from v7. The bottom half (mecanum chassis, motors, battery, power
deck, sensors, front medicine bay) is kept as it is. The top half changes:

    front-top   TOP-LOADING TRAY with a flip-up lid in the top cap.
                The arm drops medicine into it from above.
    centre-top  ARM TURNTABLE. The J1 MG996R hangs under the cap with its
                shaft up through it.
    rear-top    LiDAR, moved 72 mm back. Same height, same scan plane.
    under cap   mic array (moved right), speaker (moved to the rear-right),
                6 V / 10 A arm buck (rear-left), PCA9685 servo driver.

Arm - five MG996R:
    J1 base yaw     -180 (left) .. -90 (front, over the tray) .. 0 (right)
    J2 shoulder, J3 elbow, J4 wrist pitch, J5 gripper, plus a camera on the
    gripper.
    L1 115, L2 65, L3 90 mm.
Park: turned left, upper arm flat over the cap, forearm and gripper hanging
down the left side between the wheels. Below the LiDAR scan plane, inside
the 300 mm cube.

Run standalone in the FreeCAD GUI: freecad.exe build_v9.py
"""
import math
import os
import Part
import FreeCAD as App

V = App.Vector
SRC = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v7.FCStd"
DST = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v9.FCStd"
STEP = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v9.step"
OUT = r"D:\robo_fest\02_images\v9"

# ------------------------------------------------------------------ colours
SERVO_BLK = (0.07, 0.07, 0.08)
ARM_COL = (0.95, 0.47, 0.08)           # printed arm parts: orange PETG
HORN = (0.10, 0.32, 0.72)
RUBBER = (0.16, 0.16, 0.17)
PCB_BLU = (0.090, 0.220, 0.520)
PCB_PURP = (0.30, 0.16, 0.45)
PCB_GRN = (0.055, 0.330, 0.155)
ALU = (0.72, 0.74, 0.78)
BLUE = (0.06, 0.42, 0.74)
YELLOW = (0.85, 0.70, 0.12)
RED = (0.72, 0.09, 0.09)
TRAY_COL = (0.92, 0.93, 0.95)
LID_COL = (0.55, 0.78, 0.88)
MED = (0.92, 0.94, 0.97)
MED_BAND = (0.10, 0.55, 0.45)

# ------------------------------------------------------------------- MG996R
S_LEN, S_WID, S_BODY_H = 40.7, 19.7, 36.6
S_SHAFT_OFF = 10.2
S_TAB_LEN, S_TAB_T, S_TAB_Z = 54.5, 2.5, 27.0
S_FACE = 6.5
S_TOTAL = S_FACE + S_BODY_H            # 43.1

# joint stations along a joint axis (link frame y)
Y_FACE = 18.0
Y_HORN = (18.0, 21.0)
Y_PLATE_H = (21.0, 23.5)
Y_BODY_BOT = Y_FACE - S_TOTAL          # -25.1
Y_PLATE_I = (-31.0, -28.5)
Y_CHEEK = (-28.2, -25.4)

# ------------------------------------------------------------------- layout
CAP_TOP = 198.0
CAP_BOT = 184.0
BASE_X, BASE_Y = 150.0, 125.0          # J1 axis
J1_FACE = 197.6                        # spline face, just under the cap top
TT_Z = J1_FACE + 3.0 + 3.0             # horn + turntable -> 203.6
SH_DZ = 16.0                           # turntable top -> shoulder axis
SWING_R = 38.0
L1, L2, L3 = 130.0, 120.0, 94.0

TRAY = dict(x0=100.0, x1=200.0, y0=32.0, y1=106.0, z0=156.0, z1=194.0, t=2.0)
LIDAR_DY = 72.0
LIDAR_RISE = 30.0                      # printed riser: scan plane 263-273
SCAN_Z = (233.0 + LIDAR_RISE, 243.0 + LIDAR_RISE)
LIDAR_PARTS = ("LidarBase", "LidarRing", "LidarBody", "LidarMotorPod",
               "LidarConnector")

# grip targets: centre between the pads; gripper pointing straight down
PICK_L = (5.0, BASE_Y, 15.0)           # floor, beside the left side
PICK_R = (295.0, BASE_Y, 15.0)         # floor, beside the right side
# straight in front of the J1 axis, so the gripper's long side runs along
# the tray's long side
TRAY_DROP = (BASE_X, 60.0, TRAY["z0"] + 2 + 42)   # released 20 mm up
US_MOVES = {                           # left-side ultrasonics clear of the
    "US_Left_1": (-5.0, -50.5, 38.0),  # parked arm: front one up over the
    "US_Left_2": (0.0, 8.0, 0.0),      # front wheel, rear one 8 mm back
}


# ==================================================================== utils
def get(label):
    o = doc.getObject(label)
    if o is None:
        o = next((k for k in doc.Objects if k.Label == label), None)
    return o


def put(label, shape, color):
    o = get(label)
    if o is None:
        o = doc.addObject("Part::Feature", label.replace(" ", "_"))
    if not shape.Placement.isIdentity():
        shape = Part.makeCompound([shape])
    o.Placement = App.Placement()
    o.Shape = shape
    o.Placement = App.Placement()
    o.Label = label
    if o.ViewObject:
        o.ViewObject.ShapeColor = color
    return o


def bx(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, h, base, axis=(0, 0, 1)):
    return Part.makeCylinder(r, h, V(*base), V(*axis))


def fuse(shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    return s.removeSplitter()


def moved(shape, pl):
    s = shape.copy()
    s.transformShape(pl.toMatrix())
    return s


def tr(x, y, z):
    return App.Placement(V(x, y, z), App.Rotation())


def rotY(deg):
    return App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), deg))


def solids():
    return [o for o in doc.Objects
            if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()
            and o.Shape.Volume > 0]


def cable(pts, r):
    vs = [V(*p) for p in pts]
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
        if d.Length < 0.01:
            continue
        segs.append(Part.makeCylinder(r, d.Length, a, d))
        segs.append(Part.makeSphere(r, b))
    segs.append(Part.makeSphere(r, vs[0]))
    return Part.makeCompound(segs)


def clashes(a_list, b_list, tol=1.0):
    out = []
    for a in a_list:
        for b in b_list:
            if a is b or not a.Shape.BoundBox.intersect(b.Shape.BoundBox):
                continue
            try:
                v = a.Shape.common(b.Shape).Volume
            except Exception:
                continue
            if v > tol:
                out.append((a.Label, b.Label, round(v, 1)))
    return out


# ================================================================== parts
def mg996r():
    """Output axis +Z, spline face z=0, body x in [-30.5, 10.2]."""
    x0, x1 = -(S_LEN - S_SHAFT_OFF), S_SHAFT_OFF
    zb = -S_TOTAL
    body = bx(x0, -S_WID / 2, zb, x1, S_WID / 2, -S_FACE)
    try:
        ed = [e for e in body.Edges
              if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1]
        body = body.makeFillet(1.2, ed)
    except Exception:
        pass
    tz = zb + S_TAB_Z
    ext = (S_TAB_LEN - S_LEN) / 2
    tabs = bx(x0 - ext, -S_WID / 2, tz, x1 + ext, S_WID / 2, tz + S_TAB_T)
    for hx in (x0 - ext / 2, x1 + ext / 2):
        for hy in (-5.0, 5.0):
            tabs = tabs.cut(cyl(2.25, S_TAB_T + 2, (hx, hy, tz - 1)))
    boss = cyl(6.8, 3.5, (0, 0, -S_FACE))
    boss2 = cyl(4.6, 2.5, (-9.5, 0, -S_FACE))
    spline = cyl(2.9, 3.0, (0, 0, -3.0))
    stub = bx(x0 - 3.0, -3.8, zb + 3, x0, 3.8, zb + 5)
    return fuse([body, tabs, boss, boss2, spline, stub])


def horn_disc(r=12.5):
    d = cyl(r, 3.0, (0, 0, 0))
    for a in range(0, 360, 45):
        rr = r * 0.68
        d = d.cut(cyl(1.4, 5, (rr * math.cos(math.radians(a)),
                               rr * math.sin(math.radians(a)), -1)))
    return d


SERVO_ON_Y = App.Placement(V(0, Y_FACE, 0), App.Rotation(V(1, 0, 0), -90))
HORN_ON_Y = App.Placement(V(0, Y_HORN[0], 0), App.Rotation(V(1, 0, 0), -90))


def joint_servo():
    s = moved(mg996r(), SERVO_ON_Y)
    cup = cyl(5.0, Y_BODY_BOT - Y_PLATE_I[1], (0, Y_PLATE_I[1], 0), (0, 1, 0))
    return s, cup


def joint_bracket(x_end):
    """Clamp for a joint servo whose axis is at x = x_end (link frame).
    The end web sits past the servo tabs, and tab rests take the screws."""
    zc = S_WID / 2
    xb = x_end - 41.0
    top = bx(xb, Y_CHEEK[1], zc, x_end + 12, Y_FACE - S_FACE, zc + 2.5)
    bot = bx(xb, Y_CHEEK[1], -zc - 2.5, x_end + 12, Y_FACE - S_FACE, -zc)
    cheek = bx(xb, Y_CHEEK[0], -zc - 2.5, x_end + 6, Y_CHEEK[1], zc + 2.5)
    cheek = cheek.fuse(cyl(zc + 2.5, Y_CHEEK[1] - Y_CHEEK[0],
                           (x_end, Y_CHEEK[0], 0), (0, 1, 0)))
    cheek = cheek.cut(cyl(5.3, 10, (x_end, Y_CHEEK[0] - 5, 0), (0, 1, 0)))
    end = bx(xb - 3, Y_PLATE_I[0], -zc - 2.5, xb, Y_PLATE_H[1], zc + 2.5)
    tab_y = Y_FACE - S_FACE - S_BODY_H + S_TAB_Z     # 1.9
    rests = [bx(x_end - 37.4, tab_y + S_TAB_T, -zc, x_end - 30.5,
                tab_y + S_TAB_T + 3, zc),
             bx(x_end + 10.2, tab_y + S_TAB_T, -zc, x_end + 17.1,
                tab_y + S_TAB_T + 3, zc)]
    return fuse([top, bot, cheek, end] + rests)


def link_plates(length):
    x1 = length - 44.0
    out = []
    for y0, y1 in (Y_PLATE_H, Y_PLATE_I):
        p = bx(0, y0, -11, x1, y1, 11).fuse(cyl(11, y1 - y0, (0, y0, 0),
                                                (0, 1, 0)))
        span = x1 - 16
        if span > 30:
            n = 2
            w = (span - 8) / n - 6
            for i in range(n):
                sx = 16 + i * (w + 6)
                p = p.cut(bx(sx, y0 - 1, -5, sx + w, y1 + 1, 5))
        p = p.cut(cyl(3.0, y1 - y0 + 2, (0, y0 - 1, 0), (0, 1, 0)))
        out.append(p)
    return fuse(out)


def link_horn():
    return moved(horn_disc(11.5), HORN_ON_Y)


# ----------------------------------------------------------------- gripper
GRIP_SHAFT_X = 63.0                    # servo tabs clear the base plate
PIV_Y = 9.5
PAD_X0, PAD_X1 = 84.0, 104.0           # grip centre at x = 94 = L3
FING_Z = (14.0, 20.0)
PAD_Z = (-10.0, 22.0)


# the gripper body is turned 90 deg about its own axis, so its wide side runs
# along the robot's side when the arm hangs there, and the jaws open in the
# arm's plane
GRIP_TWIST = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), 90))


def gripper_static():
    plates = []
    for y0, y1 in (Y_PLATE_H, Y_PLATE_I):
        plates.append(bx(0, y0, -11, 22, y1, 11).fuse(
            cyl(11, y1 - y0, (0, y0, 0), (0, 1, 0))))
    # yoke joining the two wrist plates; it and everything beyond it sit
    # more than 20 mm from the wrist axis, outside the reach of the forearm's
    # wrist clamp (17-20 mm) at every wrist angle
    yoke = bx(22, Y_PLATE_I[0], -11, 25, Y_PLATE_H[1], 11)
    sy = -PIV_Y
    ya, yb = sy - S_WID / 2 - 2.5, sy + S_WID / 2 + 2.5
    base = bx(22, ya, -33.5, 25, 20.0, 14)
    cradle = bx(25, ya, -33.5, GRIP_SHAFT_X + 15, yb, -30.6)
    rail_l = bx(25, ya, -30.6, GRIP_SHAFT_X + 15, sy - S_WID / 2, -14)
    rail_r = bx(25, sy + S_WID / 2, -30.6, GRIP_SHAFT_X + 15, yb, -14)
    pil_l = bx(48, ya, -30.6, 51, sy - S_WID / 2, 11.0)
    pil_r = bx(48, sy + S_WID / 2, -30.6, 51, yb, 11.0)
    top = bx(GRIP_SHAFT_X - 14, ya, 11.0, GRIP_SHAFT_X + 12, 20, 13.0)
    top = top.cut(cyl(3.5, 4, (GRIP_SHAFT_X, -PIV_Y, 10)))
    top = top.cut(cyl(3.5, 4, (GRIP_SHAFT_X, PIV_Y, 10)))
    # camera bracket on the base plate, looking along the gripper
    cam_post = bx(25, 10.0, -6, 29, 20.0, 6)
    rest = moved(fuse([base, cradle, rail_l, rail_r, pil_l, pil_r, top,
                       cam_post]), GRIP_TWIST)
    frame = fuse(plates + [yoke, rest])
    sv = moved(mg996r(), GRIP_TWIST.multiply(tr(GRIP_SHAFT_X, -PIV_Y, 13.0)))
    cam = fuse([bx(29, 5.0, -12.5, 30.5, 20.0, 12.5),            # 25x24 board
                cyl(4.0, 4.0, (30.5, 12.5, 0), (1, 0, 0))])      # lens
    return frame, sv, moved(cam, GRIP_TWIST)


def spur(r, z0, z1, n=16):
    g = cyl(r - 1.2, z1 - z0, (0, 0, z0))
    for i in range(n):
        tooth = bx(r - 1.6, -0.9, z0, r + 0.4, 0.9, z1)
        g = g.fuse(moved(tooth, App.Placement(
            V(0, 0, 0), App.Rotation(V(0, 0, 1), 360.0 * i / n))))
    return g.removeSplitter()


def gripper_jaws(g):
    parts = []
    for side in (-1, 1):
        py = side * PIV_Y
        gear = moved(spur(PIV_Y, FING_Z[0], FING_Z[0] + 4),
                     tr(GRIP_SHAFT_X, py, 0))
        tip = V(PAD_X0 + 2, side * (g + 3.0), 0)
        piv = V(GRIP_SHAFT_X, py, 0)
        d = tip - piv
        ang = math.degrees(math.atan2(d.y, d.x))
        arm = bx(0, -3.0, FING_Z[0] + 4, d.Length, 3.0, FING_Z[1] + 2)
        arm = arm.fuse(cyl(5.0, FING_Z[1] - FING_Z[0] - 2, (0, 0, FING_Z[0] + 4)))
        arm = moved(arm, App.Placement(piv, App.Rotation(V(0, 0, 1), ang)))
        y_in, y_out = side * g, side * (g + 6.0)
        holder = bx(PAD_X0 - 2, min(side * (g + 2.5), y_out), PAD_Z[0],
                    PAD_X1, max(side * (g + 2.5), y_out), PAD_Z[1])
        pad = bx(PAD_X0, min(y_in, side * (g + 2.5)), PAD_Z[0] + 2,
                 PAD_X1 - 1, max(y_in, side * (g + 2.5)), PAD_Z[1] - 2)
        parts.append((fuse([gear, arm, holder]), pad))
    return (moved(fuse([p[0] for p in parts]), GRIP_TWIST),
            moved(Part.makeCompound([p[1] for p in parts]), GRIP_TWIST))


# ============================================================= kinematics
def frames(p):
    B = App.Placement(V(BASE_X, BASE_Y, TT_Z), App.Rotation(V(0, 0, 1), p["psi"]))
    S = B.multiply(tr(0, 0, SH_DZ))
    U = S.multiply(rotY(-p["t2"]))
    E = U.multiply(tr(L1, 0, 0)).multiply(rotY(-p["t3"]))
    W = E.multiply(tr(L2, 0, 0)).multiply(rotY(-p["t4"]))
    return B, S, U, E, W


def ik(target, elbow_up=True, grip=12.0):
    """Gripper pointing straight down with its grip centre at target."""
    tx, ty, tz = target
    psi = math.degrees(math.atan2(ty - BASE_Y, tx - BASE_X))
    if psi > 0.5:               # J1 works in -180 .. 0 (through the front)
        psi -= 360.0
    r = math.hypot(tx - BASE_X, ty - BASE_Y)
    wz = tz + L3 - (TT_Z + SH_DZ)
    c3 = (r * r + wz * wz - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    if abs(c3) > 1:
        raise ValueError("out of reach (%.1f mm)" % math.hypot(r, wz))
    t3 = -math.acos(c3) if elbow_up else math.acos(c3)
    t2 = math.atan2(wz, r) - math.atan2(L2 * math.sin(t3), L1 + L2 * math.cos(t3))
    t2, t3 = math.degrees(t2), math.degrees(t3)
    return dict(psi=psi, t2=t2, t3=t3, t4=-90.0 - t2 - t3, grip=grip)


def lifted(t, dz):
    return (t[0], t[1], t[2] + dz)


HIGH_R = 60.0          # transit: gripper tucked 60 mm from the J1 axis
HIGH_Z = 220.0         # ... with its grip centre this high (above the lid)
POSES = {
    # parked: turned left, upper arm raised 13 deg, forearm + gripper hanging
    # down the left side below the raised LiDAR scan plane
    "park": dict(psi=-180.0, t2=11.0, t3=-101.0, t4=0.0, grip=3.0),
    "out_L": ik((5.0, BASE_Y, 150.0), grip=16.0),
    "out_R": ik((295.0, BASE_Y, 150.0), grip=16.0),
    "out_L_c": ik((5.0, BASE_Y, 150.0), grip=11.5),
    "out_R_c": ik((295.0, BASE_Y, 150.0), grip=11.5),
    "high_L": ik((BASE_X - HIGH_R, BASE_Y, HIGH_Z), grip=11.5),
    "high_R": ik((BASE_X + HIGH_R, BASE_Y, HIGH_Z), grip=11.5),
    "high_Lo": ik((BASE_X - HIGH_R, BASE_Y, HIGH_Z), grip=16.0),
    "high_Ro": ik((BASE_X + HIGH_R, BASE_Y, HIGH_Z), grip=16.0),
    # over the cap edge: the gripper goes up and over it between the
    # tucked transit pose and the side
    "edge_L": ik((BASE_X - 120, BASE_Y, 245.0), grip=11.5),
    "edge_R": ik((BASE_X + 120, BASE_Y, 245.0), grip=11.5),
    "edge_Lo": ik((BASE_X - 120, BASE_Y, 245.0), grip=16.0),
    "edge_Ro": ik((BASE_X + 120, BASE_Y, 245.0), grip=16.0),
    "high_tray": ik((BASE_X, BASE_Y - HIGH_R, HIGH_Z), grip=11.5),
    "high_tray_o": ik((BASE_X, BASE_Y - HIGH_R, HIGH_Z), grip=16.0),
    "pick_L_above": ik(lifted(PICK_L, 45), grip=16.0),
    "pick_L": ik(PICK_L, grip=11.5),
    "lift_L": ik(lifted(PICK_L, 45), grip=11.5),
    "pick_R_above": ik(lifted(PICK_R, 45), grip=16.0),
    "pick_R": ik(PICK_R, grip=11.5),
    "lift_R": ik(lifted(PICK_R, 45), grip=11.5),
    "tray_above": ik(lifted(TRAY_DROP, 25), grip=11.5),
    "tray_drop": ik(TRAY_DROP, grip=16.0),
    "tray_up": ik(lifted(TRAY_DROP, 25), grip=16.0),
}
SEQUENCE = ["park", "out_L", "pick_L_above", "pick_L", "lift_L", "out_L_c",
            "edge_L", "high_L", "high_tray", "tray_above", "tray_drop",
            "tray_up", "high_tray_o", "high_Ro", "edge_Ro", "out_R",
            "pick_R_above", "pick_R", "lift_R", "out_R_c", "edge_R", "high_R",
            "high_tray", "tray_above", "tray_drop", "tray_up", "high_tray_o",
            "high_Lo", "edge_Lo", "out_L", "park"]


_LOCAL = {}


def arm_local_parts(grip):
    """Every moving arm part in its own joint frame, built once per grip
    opening and then only moved. Frame keys: B S U UE E EW W."""
    key = round(grip, 1)
    if key in _LOCAL:
        return _LOCAL[key]
    tt = cyl(22.0, 3.0, (0, 0, -3.0))
    for a in range(0, 360, 60):
        tt = tt.cut(cyl(1.8, 5, (15 * math.cos(math.radians(a)),
                                 15 * math.sin(math.radians(a)), -4)))
    # base plate runs up to meet the servo clamp so the bracket is one piece
    sb = bx(-38, Y_PLATE_I[0], -SH_DZ, 6, Y_PLATE_H[1], -S_WID / 2 - 2.5)
    sb = sb.fuse(joint_bracket(0.0).cut(bx(-60, -60, -60, 60, 60,
                                           -S_WID / 2 - 2.5)))
    sb = sb.common(cyl(SWING_R, 80, (0, 0, -SH_DZ - 1))).removeSplitter()
    s2, c2 = joint_servo()
    s3, c3 = joint_servo()
    s4, c4 = joint_servo()
    frame, gsv, cam = gripper_static()
    metal, rubber = gripper_jaws(grip)
    out = [
        ("Arm_Turntable", "B", tt, ARM_COL),
        ("Arm_ShoulderBracket", "S", sb, ARM_COL),
        ("Arm_Servo2_Shoulder", "S", s2, SERVO_BLK),
        ("Arm_Idler2", "S", c2, ALU),
        ("Arm_UpperArm", "U", fuse([link_plates(L1), joint_bracket(L1)]), ARM_COL),
        ("Arm_Horn2", "U", link_horn(), HORN),
        ("Arm_Servo3_Elbow", "UE", s3, SERVO_BLK),
        ("Arm_Idler3", "UE", c3, ALU),
        ("Arm_Forearm", "E", fuse([link_plates(L2), joint_bracket(L2)]), ARM_COL),
        ("Arm_Horn3", "E", link_horn(), HORN),
        ("Arm_Servo4_Wrist", "EW", s4, SERVO_BLK),
        ("Arm_Idler4", "EW", c4, ALU),
        ("Arm_GripperFrame", "W", frame, ARM_COL),
        ("Arm_Horn4", "W", link_horn(), HORN),
        ("Arm_Servo5_Gripper", "W", gsv, SERVO_BLK),
        ("Arm_GripperCam", "W", cam, PCB_GRN),
        ("Arm_GripperJaws", "W", metal, ARM_COL),
        ("Arm_GripperPads", "W", rubber, RUBBER),
    ]
    _LOCAL[key] = out
    return out


def pose_shapes(pose):
    p = POSES[pose] if isinstance(pose, str) else pose
    B, S, U, E, W = frames(p)
    F = {"B": B, "S": S, "U": U, "UE": U.multiply(tr(L1, 0, 0)), "E": E,
         "EW": E.multiply(tr(L2, 0, 0)), "W": W}
    return [(lbl, moved(sh, F[f]), col)
            for lbl, f, sh, col in arm_local_parts(p["grip"])]


def build_arm(pose):
    return [put(lbl, sh, col) for lbl, sh, col in pose_shapes(pose)]


def grip_point(pose):
    return frames(POSES[pose])[4].multVec(V(L3, 0, 0))


# ======================================================= robot changes
def end_points(o):
    return [f.CenterOfMass for f in o.Shape.Faces
            if f.Surface.__class__.__name__ == "Plane" and f.Area < 40]


def move_parts(labels, d):
    for l in labels:
        o = get(l)
        s = o.Shape.copy()
        s.translate(d)
        o.Shape = s


def build_top_half():
    made = []
    # ---------------------------------------------------------- LiDAR back
    move_parts(LIDAR_PARTS, V(0, LIDAR_DY, LIDAR_RISE))
    lb = get("LidarBase").Shape.BoundBox
    riser = bx(lb.XMin + 5, lb.YMin + 12, CAP_TOP, lb.XMax - 5, lb.YMax - 16,
               lb.ZMin)
    riser = riser.cut(bx(lb.XMin + 9, lb.YMin + 16, CAP_TOP - 1, lb.XMax - 9,
                         lb.YMax - 20, lb.ZMin - 3))          # hollow, cable way
    riser = riser.cut(cyl(5.0, 10, (BASE_X, (lb.YMin + lb.YMax) / 2,
                                    lb.ZMin - 5)))           # USB lead hole
    made.append(put("Lidar_Riser", riser, (0.12, 0.12, 0.14)))
    # ------------------------------------------------- mic array + speaker
    mic = get("MicArray_4ch").Shape.BoundBox
    move_parts(("MicArray_4ch", "MicArray_Capsules"),
               V(175.0 - mic.XMin, 175.0 - mic.YMin, 172.0 - mic.ZMin))
    spk = get("Speaker_40mm").Shape.BoundBox
    move_parts(("Speaker_40mm", "Speaker_Cone"),
               V(56.0 - spk.XMin, 40.0 - spk.YMin, 158.0 - spk.ZMin))
    # left ultrasonics clear of the parked arm (cables re-run in build_cables)
    for lbl, d in US_MOVES.items():
        move_parts((lbl, lbl + "_Cans"), V(*d))
    # -------------------------------------------------------------- tray
    T = TRAY
    outer = bx(T["x0"], T["y0"], T["z0"], T["x1"], T["y1"], T["z1"])
    inner = bx(T["x0"] + T["t"], T["y0"] + T["t"], T["z0"] + T["t"],
               T["x1"] - T["t"], T["y1"] - T["t"], T["z1"] + 1)
    tray = outer.cut(inner)
    # floor ribs keep packs off the floor, and a fillet strip so the
    # gripper doesn't catch on the corners
    for i in range(1, 6):
        x = T["x0"] + i * (T["x1"] - T["x0"]) / 6
        tray = tray.fuse(bx(x - 1, T["y0"] + T["t"], T["z0"] + T["t"],
                            x + 1, T["y1"] - T["t"], T["z0"] + T["t"] + 1.5))
    made.append(put("Tray_TopLoading", tray.removeSplitter(), TRAY_COL))
    sh = get("BodyShell")
    sh.Shape = sh.Shape.cut(bx(T["x0"], T["y0"], T["z0"], T["x1"], T["y1"],
                               CAP_TOP + 1)).removeSplitter()
    # lid: sits on the tray rim, hinged on the front edge
    lid = bx(T["x0"] + 0.5, T["y0"] + 0.5, T["z1"], T["x1"] - 0.5,
             T["y1"] - 0.5, CAP_TOP)
    knob = bx((T["x0"] + T["x1"]) / 2 - 8, T["y1"] - 9, CAP_TOP,
              (T["x0"] + T["x1"]) / 2 + 8, T["y1"] - 3, CAP_TOP + 5)
    made.append(put("Tray_Lid", lid.fuse(knob), LID_COL))
    hinge = fuse([cyl(2.5, 14, (x, T["y0"] + 1, CAP_TOP), (1, 0, 0))
                  for x in (T["x0"] + 8, T["x1"] - 22)])
    made.append(put("Tray_LidHinges", hinge, ALU))

    # ------------------------------------------- top cap: openings + pockets
    cap = get("TopCap")
    c = cap.Shape
    c = c.cut(bx(T["x0"], T["y0"], CAP_BOT - 1, T["x1"], T["y1"], CAP_TOP + 1))
    c = c.cut(cyl(14.0, 20, (BASE_X, BASE_Y, CAP_BOT - 1)))
    yb0 = BASE_Y - S_SHAFT_OFF - 0.5
    yb1 = BASE_Y + (S_LEN - S_SHAFT_OFF) + 0.5
    c = c.cut(bx(BASE_X - S_WID / 2 - 0.5, yb0, CAP_BOT - 1,
                 BASE_X + S_WID / 2 + 0.5, yb1, J1_FACE - S_FACE + 0.5))
    # mic + speaker grilles
    mb = get("MicArray_Capsules").Shape.BoundBox
    for i in range(4):
        for j in range(4):
            c = c.cut(cyl(1.6, 20, (mb.XMin + 8 + i * 15, mb.YMin + 8 + j * 15,
                                    CAP_BOT - 1)))
    sb = get("Speaker_Cone").Shape.BoundBox
    for i in range(3):
        for j in range(3):
            c = c.cut(cyl(1.6, 20, (sb.Center.x - 9 + i * 9,
                                    sb.Center.y - 9 + j * 9, CAP_BOT - 1)))
    cap.Shape = c.removeSplitter()

    # --------------------------------------------- J1 servo under the cap
    tab_top = CAP_BOT
    j1 = moved(mg996r(), App.Placement(V(BASE_X, BASE_Y, J1_FACE),
                                       App.Rotation(V(0, 0, 1), -90)))
    made.append(put("Arm_Servo1_Base", j1, SERVO_BLK))
    made.append(put("Arm_Horn1", moved(horn_disc(), tr(BASE_X, BASE_Y,
                                                       J1_FACE)), HORN))
    ring = cyl(22.0, TT_Z - 3.0 - CAP_TOP, (BASE_X, BASE_Y, CAP_TOP))
    ring = ring.cut(cyl(18.0, 10, (BASE_X, BASE_Y, CAP_TOP - 1)))
    made.append(put("Arm_ThrustRing", ring, ALU))

    # -------------------------------------------- PCA9685 + arm power buck
    pca = bx(162.0, 112.0, 176.0, 187.0, 174.0, 177.6)
    so = fuse([cyl(1.5, CAP_BOT - 177.6, (x, y, 177.6))
               for x in (165.0, 184.0) for y in (115.0, 171.0)])
    pins = fuse([bx(164 + 3 * i, 158, 168.5, 166 + 3 * i, 172, 176.0)
                 for i in range(6)])
    made.append(put("Arm_PCA9685", pca, PCB_PURP))
    made.append(put("Arm_PCA9685_Mount", fuse([so, pins]), SERVO_BLK))
    buck = bx(62.0, 194.0, 166.0, 122.0, 244.0, 168.0)
    sink = fuse([bx(72.0 + 7 * i, 200.0, 168.0, 75.0 + 7 * i, 238.0, 182.0)
                 for i in range(7)])
    made.append(put("Buck_6V_Arm", buck, PCB_BLU))
    made.append(put("Buck_6V_Arm_Heatsink", sink, ALU))
    return made


def build_cables():
    made = []
    pi = (104.0, 68.0, 136.0)
    lc = get("LidarBase").Shape.BoundBox
    made.append(put("S_LiDAR_USB", cable(
        [pi, (112, 100, 140), (128, 168, 150), (150, 200, 172),
         (150, (lc.YMin + lc.YMax) / 2, 200),
         (150, (lc.YMin + lc.YMax) / 2, lc.ZMin + 2)], 2.2),
        BLUE))
    mb = get("MicArray_4ch").Shape.BoundBox
    made.append(put("S_MicArray", cable(
        [pi, (95, 98, 146), (128, 150, 152), (175, 192, 160),
         (mb.Center.x, mb.Center.y, 166), (mb.Center.x, mb.Center.y,
                                           mb.ZMin + 1)], 2.0), BLUE))
    sb = get("Speaker_40mm").Shape.BoundBox
    made.append(put("S_Speaker", cable(
        [(200, 95, 136), (180, 100, 150), (130, 100, 153), (100, 90, 153),
         (sb.Center.x + 6, sb.Center.y + 8, 155), (sb.Center.x, sb.Center.y,
                                                   sb.ZMin + 1)], 2.0), BLUE))
    made.append(put("S_Arm_Bus", cable(
        [(189, 55, 143), (204, 76, 151), (206, 104, 160), (180, 114, 172),
         (172, 116, 175.5)], 1.5), BLUE))
    for lbl, d in US_MOVES.items():
        c = get("S_" + lbl)
        ends = sorted(end_points(c), key=lambda p: p.z)
        lo = ends[0] + V(*d)        # sensor end moved with the sensor
        hi = ends[-1]               # ESP32 end stays
        made.append(put("S_" + lbl, cable(
            [lo, (lo.x + 8, lo.y, lo.z + 4), (66, lo.y, lo.z + 14),
             (66, 100, 120), (90, 100, 140), (150, 100, 145), (175, 75, 145),
             hi], 1.8), BLUE))
    # encoder lead FL used to run over the bay where the tray now sits
    c = get("S_Enc_FL")
    ends = sorted(end_points(c), key=lambda p: p.z)
    made.append(put("S_Enc_FL", cable(
        [ends[0], (66, 96, 60), (66, 100, 120), (90, 100, 141),
         (150, 100, 146), (175, 75, 146), ends[-1]], 1.8), BLUE))
    made.append(put("W_6V_Arm_In", cable(
        [(150, 186, 111), (138, 204, 126), (112, 214, 150), (92, 219, 165)],
        2.6), RED))
    made.append(put("W_6V_Arm_Out", cable(
        [(122, 219, 167), (140, 206, 176), (166, 186, 178), (176, 172, 177)],
        2.6), YELLOW))
    yb = BASE_Y + (S_LEN - S_SHAFT_OFF) + 3
    made.append(put("S_Arm_J1", cable(
        [(166, 150, 175), (158, yb + 3, 168), (BASE_X, yb + 1,
                                                J1_FACE - S_TOTAL + 4)], 1.6),
        YELLOW))
    return made


# ============================================================ verification
ARM_FIXED = ("Arm_Servo1_Base", "Arm_Horn1", "Arm_ThrustRing", "Arm_PCA9685",
             "Arm_PCA9685_Mount")
NEW_CABLES = ("S_LiDAR_USB", "S_MicArray", "S_Speaker", "S_Arm_Bus",
              "W_6V_Arm_In", "W_6V_Arm_Out", "S_Arm_J1", "S_US_Left_1",
              "S_US_Left_2", "S_Enc_FL")


def is_moving(o):
    return o.Label.startswith("Arm_") and o.Label not in ARM_FIXED


ALLOWED = {
    ("Arm_Turntable", "Arm_Horn1"), ("Arm_Turntable", "Arm_ThrustRing"),
    ("Arm_GripperJaws", "Arm_GripperPads"),
}


def allowed(a, b):
    return (a, b) in ALLOWED or (b, a) in ALLOWED


_LID_HOME = {}


def lid(open_):
    T = TRAY
    o = get("Tray_Lid")
    home = _LID_HOME.setdefault("p", App.Placement(o.Placement))
    sw = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), 112),
                       V(0, T["y0"] + 1, CAP_TOP))
    o.Placement = sw.multiply(home) if open_ else App.Placement(home)


def check(pose, verbose=True):
    build_arm(pose)
    doc.recompute()
    sol = solids()
    mov = [o for o in sol if is_moving(o)]
    # the solid assembly shell stands in for the outer skin; it is checked
    # too, since the arm moves outside it
    rest = [o for o in sol if not is_moving(o)]
    cl = [c for c in clashes(mov, rest) if not allowed(c[0], c[1])]
    for i, a in enumerate(mov):
        for b in mov[i + 1:]:
            if not allowed(a.Label, b.Label):
                cl += clashes([a], [b])
    top = max(o.Shape.BoundBox.ZMax for o in mov)
    if verbose:
        p = POSES[pose] if isinstance(pose, str) else pose
        g = frames(p)[4].multVec(V(L3, 0, 0))
        print("  %-13s J1 %7.1f J2 %6.1f J3 %6.1f J4 %6.1f  grip (%4.0f,%4.0f,%4.0f)"
              "  %s" % (pose, p["psi"], p["t2"], p["t3"], p["t4"], g.x, g.y, g.z,
                        "clear" if not cl else cl))
    return cl, top


def sweep(steps=10):
    keys = ("psi", "t2", "t3", "t4", "grip")
    bad, hi = [], 0.0
    for a, b in zip(SEQUENCE[:-1], SEQUENCE[1:]):
        pa, pb = POSES[a], POSES[b]
        for i in range(1, steps):
            f = i / float(steps)
            p = {k: pa[k] + f * (pb[k] - pa[k]) for k in keys}
            cl, top = check(p, verbose=False)
            hi = max(hi, top)
            if cl:
                bad.append((a, b, round(f, 2), cl[:4]))
    return bad, hi


def main_build():
    print("=" * 74)
    print("  MEDIBOT X1 v9  -  top-loading tray + 5 x MG996R arm on top")
    print("=" * 74)
    base_hard = [o for o in solids()
                 if not o.Label.startswith(("W_", "S_", "C_"))]
    cable_base = {}
    for n in ("S_LiDAR_USB", "S_MicArray", "S_Speaker", "S_US_Left_1",
              "S_US_Left_2", "S_Enc_FL"):
        cable_base[n] = {c[1] for c in clashes([get(n)], base_hard)}
    sens = [get(l + x) for l in US_MOVES for x in ("", "_Cans")]
    fixed_base = {(a, b) for a, b, _ in clashes(sens, base_hard)}
    fixed = build_top_half()
    cables = build_cables()
    build_arm("park")
    lid(False)
    doc.recompute()
    sol = solids()
    hard = [o for o in sol if not o.Label.startswith(("W_", "S_", "C_"))
            and not is_moving(o)]
    # interior parts sit inside the solid assembly shell, as in v7, so the
    # shell is left out of the interior checks
    inner = [o for o in hard if o.Label not in ("BodyShell",)]
    moved_lbls = set(LIDAR_PARTS) | {"MicArray_4ch", "MicArray_Capsules",
                                     "Speaker_40mm", "Speaker_Cone"} | {
        l + s for l in US_MOVES for s in ("", "_Cans")}
    new_fixed = [o for o in fixed] + [get(l) for l in moved_lbls]
    ign = {("Arm_Servo1_Base", "TopCap"), ("Arm_Horn1", "TopCap"),
           ("Tray_Lid", "TopCap"), ("Tray_TopLoading", "TopCap"),
           ("Arm_ThrustRing", "Arm_Horn1"), ("Arm_PCA9685_Mount", "TopCap"),
           ("Tray_LidHinges", "TopCap"), ("Lidar_Riser", "TopCap")}
    cl = [c for c in clashes(new_fixed, [o for o in inner if o not in new_fixed])
          if (c[0], c[1]) not in ign and (c[1], c[0]) not in ign
          and (c[0], c[1]) not in fixed_base]
    print("  new/moved top-half parts vs robot: %s" % (cl if cl else "none"))
    cl = []
    for k in cables:
        base = cable_base.get(k.Label, set())
        cl += [c for c in clashes([k], inner)
               if c[1] not in base and c[1] not in (
                   "MountPlate_Compute", "MountPlate_Power", "TopCap",
                   "PDB_Terminals", "ESP32P4_Header", "Arm_PCA9685",
                   "Buck_6V_Arm", "RaspberryPi5")]
    print("  re-run / new cables vs parts: %s" % (cl if cl else "none"))
    # old cables that now cross the tray or the J1 servo
    olds = [o for o in sol if o.Label.startswith(("W_", "S_", "C_"))
            and o.Label not in NEW_CABLES]
    cl = clashes(olds, [get("Tray_TopLoading"), get("Arm_Servo1_Base"),
                        get("Arm_PCA9685"), get("Buck_6V_Arm"),
                        get("Buck_6V_Arm_Heatsink"), get("Speaker_40mm"),
                        get("MicArray_4ch")])
    print("  existing cables crossing new parts: %s" % (cl if cl else "none"))

    print()
    for p in ("park", "pick_L", "pick_R", "tray_drop"):
        lid(p.startswith("tray"))
        check(p)
    lid(False)
    if not globals().get("SKIP_SWEEP"):
        lid(True)
        bad, hi = sweep()
        lid(False)
        print("  full cycle sweep (%s): %s" % (" > ".join(SEQUENCE),
                                               "collision-free" if not bad
                                               else ""))
        for b in bad[:12]:
            print("     ", b)
        print("  highest arm point while working: Z %.0f" % hi)
    build_arm("park")
    doc.recompute()

    bb = [o.Shape.BoundBox for o in solids()]
    X = (min(b.XMin for b in bb), max(b.XMax for b in bb))
    Y = (min(b.YMin for b in bb), max(b.YMax for b in bb))
    Z = (min(b.ZMin for b in bb), max(b.ZMax for b in bb))
    print()
    print("  envelope parked: %.1f x %.1f x %.1f mm" % (X[1] - X[0], Y[1] - Y[0],
                                                       Z[1] - Z[0]))
    for ax, (lo, hi_) in (("X", X), ("Y", Y), ("Z", Z)):
        print("    %s %7.1f .. %7.1f  size %6.1f  margin %5.1f  %s"
              % (ax, lo, hi_, hi_ - lo, 300 - (hi_ - lo),
                 "OK" if hi_ - lo <= 300 else "*** OVER ***"))
    blk = [o.Label for o in solids() if not o.Label.startswith("Lidar")
           and o.Shape.BoundBox.ZMax > SCAN_Z[0]
           and o.Shape.BoundBox.ZMin < SCAN_Z[1]]
    print("  LiDAR scan plane Z %.0f-%.0f (parked): %s" % (SCAN_Z[0], SCAN_Z[1],", ".join(blk) if blk
                                               else "CLEAR, full 360"))
    inv = [o.Label for o in solids() if not o.Shape.isValid()]
    print("  invalid shapes: %s" % (", ".join(inv) if inv else "none"))
    print("  total solids: %d" % len(solids()))


# ================================================================= renders
def render_all():
    import FreeCADGui as Gui
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    view = Gui.ActiveDocument.ActiveView
    for o in doc.Objects:
        if o.ViewObject:
            o.ViewObject.Visibility = True
            try:
                o.ViewObject.Transparency = 0
                o.ViewObject.Deviation = 0.10
                o.ViewObject.AngularDeflection = 8.0
            except Exception:
                pass

    def snap(name, which):
        getattr(view, "view" + which)()
        Gui.SendMsgToActiveView("ViewFit")
        Gui.updateGui()
        p = os.path.join(OUT, name + ".png")
        view.saveImage(p, 2000, 1500, "White")
        print("  saved %s" % p)

    def ghost(on):
        for l in ("BodyShell", "TopCap", "ChassisBand"):
            o = get(l)
            if o and o.ViewObject:
                o.ViewObject.Transparency = 75 if on else 0

    props = []

    def prop(lbl, shape, col):
        props.append(put(lbl, shape, col))

    def pack(c):
        return (bx(c[0] - 11, c[1] - 10, c[2] - 9, c[0] + 11, c[1] + 10, c[2] + 9),
                bx(c[0] - 11.3, c[1] - 3, c[2] - 9.3, c[0] + 11.3, c[1] + 3,
                   c[2] + 9.3))

    def clear_props():
        for p in props:
            doc.removeObject(p.Name)
        props[:] = []

    build_arm("park"); lid(False); doc.recompute()
    snap("v9_01_parked_iso", "Isometric")
    snap("v9_02_parked_front", "Front")
    snap("v9_03_parked_top", "Top")
    ghost(True); snap("v9_04_parked_ghost", "Isometric"); ghost(False)

    for side, pose in (("left", "pick_L"), ("right", "pick_R")):
        build_arm(pose); lid(False)
        g = grip_point(pose)
        b, band = pack((g.x, g.y, 9.0))
        prop("Prop_Pack", b, MED); prop("Prop_PackBand", band, MED_BAND)
        doc.recompute()
        snap("v9_05_pick_%s_iso" % side, "Isometric")
        snap("v9_06_pick_%s_front" % side, "Front")
        clear_props()

    build_arm("tray_drop"); lid(True)
    g = grip_point("tray_drop")
    b, band = pack((g.x, g.y, TRAY["z0"] + TRAY["t"] + 1.5 + 9))
    prop("Prop_Pack", b, MED); prop("Prop_PackBand", band, MED_BAND)
    doc.recompute()
    snap("v9_07_drop_in_tray_iso", "Isometric")
    snap("v9_08_drop_in_tray_front", "Front")
    clear_props()
    lid(False); build_arm("park"); doc.recompute()


# ================================================================== entry
if "doc" not in globals():
    doc = App.openDocument(SRC)
    main_build()
    doc.recompute()
    doc.saveAs(DST)
    import Import
    Import.export(solids(), STEP)
    print("  saved %s" % DST)
    print("  saved %s" % STEP)
    try:
        import FreeCADGui as Gui
        if Gui.ActiveDocument is not None:
            render_all()
            for o in doc.Objects:
                if o.ViewObject:
                    o.ViewObject.Visibility = True
            doc.save()
    except Exception as e:
        print("  (no GUI renders: %s)" % e)
elif globals().get("RUN_MODE") != "lib":
    main_build()
