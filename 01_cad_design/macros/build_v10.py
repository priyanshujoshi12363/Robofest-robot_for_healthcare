"""build_v10.py - MEDIBOT X1 v10: front cage + arm on the slope.

Starts from v7 and reuses the part models and checks of build_v9.py.

    front-low   CAGE: the old front bay, extended 44 mm forward. Clear
                windows on the front and both sides. The top opens through
                two half-lids, each on its own MG90S, that flip up to the
                sides. The arm drops medicine straight down into it.
    front-top   SLOPE: the top-front corner is cut at 32 deg. The front
                camera sits on the face just below it, recessed 13 mm so
                nothing overhangs the cage opening.
    top         ARM: 5 x MG996R on a turntable at the top of the slope. The
                forearm is offset sideways, so the parked arm folds flat in
                a Z on top, below the LiDAR scan plane.
    rear-top    LiDAR on its riser (as v9).
    bottom      unchanged (mecanum chassis, battery, power, sensors).

Picks from the floor left, right and front; drops into the cage.

Run standalone in the FreeCAD GUI: freecad.exe build_v10.py
"""
import math
import os
import Part
import FreeCAD as App

V = App.Vector
V7 = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v7.FCStd"
V9_SRC = r"D:\robo_fest\01_cad_design\macros\build_v9.py"

_standalone = "doc" not in globals()
if _standalone:
    doc = App.openDocument(V7)
RUN_MODE = "lib"
exec(open(V9_SRC, encoding="utf-8").read(), globals())

DST = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v10.FCStd"
STEP = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v10.step"
OUT = r"D:\robo_fest\02_images\v10"

GLASS = (0.70, 0.86, 0.95)
CAGE_COL = (0.93, 0.94, 0.96)
SLOPE_COL = (0.13, 0.13, 0.15)

# ------------------------------------------------------------------- layout
J1_FACE = 192.0                        # J1 sunk into the cap: turntable flush
TT_Z = J1_FACE + 3.0 + 3.0             # 198 = cap top
LIDAR_RISE = 36.0                      # scan plane 269-279
SCAN_Z = (233.0 + LIDAR_RISE, 243.0 + LIDAR_RISE)
ELBOW_RANGE = 270.0                    # J3 is a DS3218MG 270 deg (MG996R size)
BASE_X, BASE_Y = 150.0, 84.0           # J1 axis, at the top of the slope
L1, L2, L3 = 95.0, 140.0, 94.0
C_OFF = 57.0                           # forearm offset to the side
SLOPE = dict(y0=30.0, z0=168.0, y1=110.0, z1=198.0, t=4.0)   # 20.6 deg, arm base sits in it
CAM_DY = 13.0                          # camera recessed into the face
CAM_PARTS = ("CamBarrel", "CamGlass", "CamBezel", "CamFPC", "CamBase",
             "CamPivot", "CamServo")
STRIP_DY = 4.0                         # fascia strip flush with the face
STRIP_PARTS = ("CamStripe", "CamDot_L", "CamDot_R", "CamLED_L", "CamLED_R")
CAGE = dict(x0=82.0, x1=218.0, y0=-14.0, y1=28.0, z0=56.0, zr=114.0,
            zl=118.0, t=3.0)
LID_T = 3.0
LID_HINGE_Z = CAGE["zl"] + LID_T / 2
REMOVE = ("BayDoor_Frame", "BayDoor_Window", "BayDoor_Handle",
          "BayDoor_Hinges", "BayDoor_Seal", "DoorLock_Servo", "DoorLock_Horn",
          "DoorLock_Bolt", "BayLock", "DoorSwitch_Limit", "DoorSwitch_Lever",
          "BayRetainLip", "S_DoorSwitch")
PSI_WIN = (-200.0, -25.0)              # J1 range used, 175 deg

# side picks beside the front wheels, 40 mm out from each side and a little
# in front of the J1 axis, which keeps J1 inside its 180 deg
PICK_L = (-10.0, 60.0, 15.0)
PICK_R = (310.0, 60.0, 15.0)
PICK_F = (150.0, -75.0, 15.0)            # 61 mm in front of the cage
# where the arm faces straight ahead (forearm offset), just above the
# opening: the pack drops in
CAGE_DROP = (198.0, 2.0, 143.0)
CAGE_TILT = 62.0                       # gripper leans forward at the drop
LID_OPEN_DEG = 200.0                   # up and over, resting forward


# ============================================================ kinematics
def frames(p):
    B = App.Placement(V(BASE_X, BASE_Y, TT_Z), App.Rotation(V(0, 0, 1), p["psi"]))
    S = B.multiply(tr(0, 0, SH_DZ))
    U = S.multiply(rotY(-p["t2"]))
    E = U.multiply(tr(L1, 0, 0)).multiply(rotY(-p["t3"]))
    W = E.multiply(tr(L2, C_OFF, 0)).multiply(rotY(-p["t4"]))
    return B, S, U, E, W


def grip_of(p):
    return frames(p)[4].multVec(V(L3, 0, 0))


def ik(target, elbow_up=True, grip=12.0, tilt=0.0):
    """Grip centre at target. tilt (deg) leans the gripper so the wrist sits
    further out than the grip; 0 = straight down."""
    tx, ty, tz = target
    dx, dy = tx - BASE_X, ty - BASE_Y
    R = math.hypot(dx, dy)
    if R <= C_OFF:
        raise ValueError("target inside the forearm offset")
    rg = math.sqrt(R * R - C_OFF * C_OFF)      # in-plane radius of the grip
    psi = math.degrees(math.atan2(dy, dx) - math.atan2(C_OFF, rg))
    while psi > PSI_WIN[1] + 0.5:
        psi -= 360.0
    while psi < PSI_WIN[0] - 0.5:
        psi += 360.0
    t = math.radians(tilt)
    r = rg + L3 * math.sin(t)
    wz = tz + L3 * math.cos(t) - (TT_Z + SH_DZ)
    c3 = (r * r + wz * wz - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    if abs(c3) > 1:
        raise ValueError("out of reach (%.1f mm)" % math.hypot(r, wz))
    t3 = -math.acos(c3) if elbow_up else math.acos(c3)
    t2 = math.atan2(wz, r) - math.atan2(L2 * math.sin(t3), L1 + L2 * math.cos(t3))
    t2, t3 = math.degrees(t2), math.degrees(t3)
    return dict(psi=psi, t2=t2, t3=t3, t4=-90.0 - tilt - t2 - t3, grip=grip)


def lifted(t, dz):
    return (t[0], t[1], t[2] + dz)


def up(psi, grip):
    """Transit: upper arm flat, forearm and gripper pointing straight up.
    The arm turns on J1 like this, above everything."""
    return dict(psi=psi, t2=0.0, t3=90.0, t4=0.0, grip=grip)


_cage = ik(CAGE_DROP, grip=16.0, tilt=CAGE_TILT)
_pick = {k: ik(v, grip=11.5) for k, v in (("L", PICK_L), ("R", PICK_R),
                                          ("F", PICK_F))}
POSES = {
    # parked: turned left, upper arm flat, forearm folded back over the top
    # (J3 at +172), gripper level - a flat Z, below the LiDAR scan plane
    "park": dict(psi=-180.0, t2=0.0, t3=172.0, t4=8.0, grip=3.0),
    # the arm comes straight down from the transit pose to the drop pose
    # (no separate hover: that bent the wrist past its clearance)
    "cage_above": ik(CAGE_DROP, grip=11.5, tilt=CAGE_TILT),
    "cage_drop": _cage,
    "cage_up": ik(CAGE_DROP, grip=16.0, tilt=CAGE_TILT),
}
for k in ("L", "R", "F"):
    P = {"L": PICK_L, "R": PICK_R, "F": PICK_F}[k]
    psi = _pick[k]["psi"]
    POSES["up_%s" % k] = up(psi, 16.0)
    POSES["up_%sc" % k] = up(psi, 11.5)
    POSES["out_%s" % k] = ik((P[0], P[1], 150.0), grip=16.0)
    POSES["out_%sc" % k] = ik((P[0], P[1], 150.0), grip=11.5)
    POSES["pick_%s_above" % k] = ik(lifted(P, 45), grip=16.0)
    POSES["pick_%s" % k] = ik(P, grip=11.5)
    POSES["lift_%s" % k] = ik(lifted(P, 45), grip=11.5)
POSES["up_C"] = up(_cage["psi"], 11.5)
POSES["up_Co"] = up(_cage["psi"], 16.0)
POSES["up_P"] = up(-180.0, 3.0)
SEQUENCE = ["park", "up_P"]
for k in ("L", "R", "F"):
    SEQUENCE += ["up_%s" % k, "pick_%s_above" % k, "pick_%s" % k,
                 "lift_%s" % k, "up_%sc" % k, "up_C", "cage_above",
                 "cage_drop", "cage_up", "up_Co"]
SEQUENCE += ["up_P", "park"]


def joint_ranges():
    """Range each joint sweeps over every pose in SEQUENCE."""
    out = {}
    for j in ("psi", "t2", "t3", "t4"):
        v = [POSES[n][j] for n in SEQUENCE]
        out[j] = (min(v), max(v), max(v) - min(v))
    return out


def forearm_shape():
    """Cranked forearm: horn plate on the elbow servo, a web out to the side,
    then the usual two-plate link and wrist clamp, offset by C_OFF."""
    horn_plate = bx(-11, Y_PLATE_H[0], -11, 22, Y_PLATE_H[1], 11).fuse(
        cyl(11, Y_PLATE_H[1] - Y_PLATE_H[0], (0, Y_PLATE_H[0], 0), (0, 1, 0)))
    horn_plate = horn_plate.cut(cyl(3.0, 5, (0, Y_PLATE_H[0] - 1, 0), (0, 1, 0)))
    web = bx(16, Y_PLATE_H[0], -11, 22, C_OFF + Y_PLATE_I[1], 11)
    body = moved(fuse([link_plates(L2), joint_bracket(L2)]), tr(0, C_OFF, 0))
    body = body.cut(cyl(12, 80, (0, C_OFF - 40, 0), (0, 1, 0)))   # no hub
    return fuse([horn_plate, web, body])


def arm_local_parts(grip):
    key = round(grip, 1)
    if key in _LOCAL:
        return _LOCAL[key]
    tt = cyl(22.0, 3.0, (0, 0, -3.0))
    for a in range(0, 360, 60):
        tt = tt.cut(cyl(1.8, 5, (15 * math.cos(math.radians(a)),
                                 15 * math.sin(math.radians(a)), -4)))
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
        ("Arm_Servo3_Elbow", "UE", s3, SERVO_BLK),   # DS3218MG 270 deg
        ("Arm_Idler3", "UE", c3, ALU),
        ("Arm_Forearm", "E", forearm_shape(), ARM_COL),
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
         "EW": E.multiply(tr(L2, C_OFF, 0)), "W": W}
    return [(lbl, moved(sh, F[f]), col)
            for lbl, f, sh, col in arm_local_parts(p["grip"])]


def grip_point(pose):
    return grip_of(POSES[pose])


# =========================================================== robot changes
def mg90s():
    """MG90S micro servo: output axis +Z, spline face z=0, body x -17..5.8."""
    body = bx(-17.0, -6.1, -25.5, 5.8, 6.1, -3.0)
    tabs = bx(-22.0, -6.1, -9.0, 10.8, 6.1, -6.5)
    boss = cyl(5.9, 3.0, (0, 0, -3.0))
    return fuse([body, tabs, boss])


def slope_prism(y0, z0, y1, z1, zt, x0=40.0, x1=260.0, t=None):
    """Prism under (t given) or above the slope line through (y0,z0)-(y1,z1)."""
    k = (z1 - z0) / (y1 - y0)
    ya, yb = 18.0, y1
    za, zb = z0 + k * (ya - y0), z1
    if t is None:
        pts = [V(x0, ya, za), V(x0, yb, zb), V(x0, yb, zt), V(x0, ya, zt)]
    else:
        pts = [V(x0, y0, z0), V(x0, y1, z1), V(x0, y1, z1 - t),
               V(x0, y0, z0 - t)]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(V(x1 - x0, 0, 0))


_LID_HOME = {}


LID_HINGE_Y = CAGE["y0"] + 4.0


def lid(open_):
    """One clear lid, hinged on its front edge: it flips up and over and
    rests leaning forward, clear of the opening, the arm and the camera."""
    o = get("Cage_Lid")
    home = _LID_HOME.setdefault("lid", App.Placement(o.Placement))
    sw = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), LID_OPEN_DEG),
                       V(0, LID_HINGE_Y, LID_HINGE_Z))
    o.Placement = sw.multiply(home) if open_ else App.Placement(home)


def build_top_half():
    made = []
    for l in REMOVE:
        o = get(l)
        if o is not None:
            doc.removeObject(o.Name)
    # ---------------------------------------------------------- LiDAR back
    move_parts(LIDAR_PARTS, V(0, LIDAR_DY, LIDAR_RISE))
    lb = get("LidarBase").Shape.BoundBox
    riser = bx(lb.XMin + 5, lb.YMin + 12, CAP_TOP, lb.XMax - 5, lb.YMax - 16,
               lb.ZMin)
    riser = riser.cut(bx(lb.XMin + 9, lb.YMin + 16, CAP_TOP - 1, lb.XMax - 9,
                         lb.YMax - 20, lb.ZMin - 3))
    riser = riser.cut(cyl(5.0, 10, (BASE_X, (lb.YMin + lb.YMax) / 2,
                                    lb.ZMin - 5)))
    made.append(put("Lidar_Riser", riser, (0.12, 0.12, 0.14)))
    # ------------------------------------------------ mic array to the rear
    mic = get("MicArray_4ch").Shape.BoundBox
    move_parts(("MicArray_4ch", "MicArray_Capsules"),
               V(175.0 - mic.XMin, 175.0 - mic.YMin, 172.0 - mic.ZMin))
    # -------------------------------------------- camera recessed, strip flush
    move_parts(CAM_PARTS, V(0, CAM_DY, 0))
    move_parts(STRIP_PARTS, V(0, STRIP_DY, 0))

    # ------------------------------------------------------------- slope
    S = SLOPE
    wedge = slope_prism(S["y0"], S["z0"], S["y1"], S["z1"], 260.0)
    for lbl in ("BodyShell", "TopCap"):
        o = get(lbl)
        o.Shape = o.Shape.cut(wedge).removeSplitter()
    panel = slope_prism(S["y0"], S["z0"], S["y1"], S["z1"], None,
                        x0=50.0, x1=250.0, t=S["t"])
    panel = panel.cut(cyl(14.0, 40, (BASE_X, BASE_Y, 170.0)))
    panel = panel.cut(cyl(23.5, 20, (BASE_X, BASE_Y, J1_FACE - 3.0)))
    ext = (S_TAB_LEN - S_LEN) / 2          # pocket covers the servo tabs too
    panel = panel.cut(bx(BASE_X - S_WID / 2 - 0.5,
                         BASE_Y - S_SHAFT_OFF - ext - 0.5, 150.0,
                         BASE_X + S_WID / 2 + 0.5,
                         BASE_Y + (S_LEN - S_SHAFT_OFF) + ext + 0.5, 199.0))
    made.append(put("Slope_Panel", panel, SLOPE_COL))
    # socket in the slope that the arm's turntable sits in
    sock = cyl(28.0, TT_Z - 176.0, (BASE_X, BASE_Y, 176.0))
    sock = sock.cut(cyl(23.5, 20, (BASE_X, BASE_Y, J1_FACE - 1.0)))
    sock = sock.cut(bx(BASE_X - S_WID / 2 - 0.5, BASE_Y - S_SHAFT_OFF - 0.5,
                       150.0, BASE_X + S_WID / 2 + 0.5,
                       BASE_Y + (S_LEN - S_SHAFT_OFF) + 0.5, J1_FACE + 0.5))
    sock = sock.cut(cyl(14.0, 30, (BASE_X, BASE_Y, 170.0)))
    made.append(put("Arm_SlopeSocket", sock, SLOPE_COL))

    # -------------------------------------------------------------- cage
    C = CAGE
    t = C["t"]
    floor = bx(C["x0"], C["y0"], C["z0"], C["x1"], C["y1"], C["z0"] + t)
    posts = [bx(x, y, C["z0"], x + t, y + t, C["zr"])
             for x in (C["x0"], C["x1"] - t) for y in (C["y0"], C["y1"] - t)]
    rim = bx(C["x0"], C["y0"], C["zr"], C["x1"], C["y1"], C["zl"])
    rim = rim.cut(bx(C["x0"] + 6, C["y0"] + 4, C["zr"] - 1, C["x1"] - 6,
                     C["y1"] - 2, C["zl"] + 1))
    # closes the gap between the rim and the top of the bay opening
    upper = bx(C["x0"], C["y1"] - 2, C["zl"], C["x1"], C["y1"], 127.0)
    frame = fuse([floor, rim, upper] + posts)
    made.append(put("Cage_Frame", frame, CAGE_COL))
    wz0, wz1 = C["z0"] + t, C["zr"]
    win_f = bx(C["x0"] + t, C["y0"], wz0, C["x1"] - t, C["y0"] + 2, wz1)
    win_l = bx(C["x0"], C["y0"] + t, wz0, C["x0"] + 2, C["y1"] - t, wz1)
    win_r = bx(C["x1"] - 2, C["y0"] + t, wz0, C["x1"], C["y1"] - t, wz1)
    made.append(put("Cage_Window_Front", win_f, GLASS))
    made.append(put("Cage_Window_L", win_l, GLASS))
    made.append(put("Cage_Window_R", win_r, GLASS))
    lid_ = bx(C["x0"] + 5.5, LID_HINGE_Y, C["zl"], C["x1"] - 5.5,
              C["y1"] - 2.5, C["zl"] + LID_T)
    hinge = cyl(1.6, C["x1"] - C["x0"] - 12, (C["x0"] + 6, LID_HINGE_Y,
                                              LID_HINGE_Z), (1, 0, 0))
    made.append(put("Cage_Lid", lid_.fuse(hinge), GLASS))
    # lid servo at the front-right corner, its shaft on the hinge line
    rot = App.Rotation(V(0, 1, 0), -90)        # tabs up/down, not forward
    sv = moved(mg90s(), App.Placement(V(C["x1"] + 0.5, LID_HINGE_Y,
                                        LID_HINGE_Z), rot))
    made.append(put("Cage_LidServo", sv, SERVO_BLK))
    # bay opening is now the cage's back: cut the cage's front out of the
    # solid shell (nothing there in v7 except the door)
    sh = get("BodyShell")
    sh.Shape = sh.Shape.cut(bx(C["x0"], C["y0"] - 1, C["z0"], C["x1"],
                               C["y1"] + 3, 127.0)).removeSplitter()

    # ------------------------------------------- top cap: J1 pocket + grille
    cap = get("TopCap")
    c = cap.Shape
    c = c.cut(cyl(14.0, 20, (BASE_X, BASE_Y, CAP_BOT - 1)))
    c = c.cut(cyl(23.0, 10, (BASE_X, BASE_Y, J1_FACE - 0.5)))  # turntable well
    yb0 = BASE_Y - S_SHAFT_OFF - 0.5
    yb1 = BASE_Y + (S_LEN - S_SHAFT_OFF) + 0.5
    c = c.cut(bx(BASE_X - S_WID / 2 - 0.5, yb0, CAP_BOT - 1,
                 BASE_X + S_WID / 2 + 0.5, yb1, J1_FACE - S_FACE + 0.5))
    mb = get("MicArray_Capsules").Shape.BoundBox
    for i in range(4):
        for j in range(4):
            c = c.cut(cyl(1.6, 20, (mb.XMin + 8 + i * 15, mb.YMin + 8 + j * 15,
                                    CAP_BOT - 1)))
    cap.Shape = c.removeSplitter()

    # --------------------------------------------- J1 servo under the cap
    j1 = moved(mg996r(), App.Placement(V(BASE_X, BASE_Y, J1_FACE),
                                       App.Rotation(V(0, 0, 1), -90)))
    made.append(put("Arm_Servo1_Base", j1, SERVO_BLK))
    made.append(put("Arm_Horn1", moved(horn_disc(), tr(BASE_X, BASE_Y,
                                                       J1_FACE)), HORN))
    # bearing ring in the bottom of the turntable well, under its rim
    ring = cyl(22.5, 3.0, (BASE_X, BASE_Y, J1_FACE - 0.5))
    ring = ring.cut(cyl(18.0, 10, (BASE_X, BASE_Y, J1_FACE - 2)))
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
         (150, (lc.YMin + lc.YMax) / 2, lc.ZMin + 2)], 2.2), BLUE))
    mb = get("MicArray_4ch").Shape.BoundBox
    made.append(put("S_MicArray", cable(
        [pi, (95, 98, 146), (128, 150, 152), (175, 192, 160),
         (mb.Center.x, mb.Center.y, 166), (mb.Center.x, mb.Center.y,
                                           mb.ZMin + 1)], 2.0), BLUE))
    c = get("S_FrontCam")
    ends = sorted(end_points(c), key=lambda p: p.y)
    front = ends[0] + V(0, CAM_DY, 0)
    made.append(put("S_FrontCam", cable(
        [front, (front.x - 6, front.y, front.z + 4), (136, 48, 157),
         (115, 54, 150), (104, 62, 140), ends[-1]], 2.0), BLUE))
    made.append(put("S_Arm_Bus", cable(
        [(189, 55, 143), (200, 88, 150), (176, 104, 156), (170, 114, 172),
         (172, 116, 175.5)], 1.5), BLUE))
    made.append(put("W_6V_Arm_In", cable(
        [(150, 186, 111), (138, 204, 126), (112, 214, 150), (92, 219, 165)],
        2.6), RED))
    made.append(put("W_6V_Arm_Out", cable(
        [(122, 219, 167), (140, 206, 176), (166, 186, 178), (176, 172, 177)],
        2.6), YELLOW))
    yb = BASE_Y + (S_LEN - S_SHAFT_OFF) + 3
    made.append(put("S_Arm_J1", cable(
        [(166, 130, 175), (158, yb + 3, 168), (BASE_X, yb + 1,
                                                J1_FACE - S_TOTAL + 4)], 1.6),
        YELLOW))
    # 6 V servo rail used to feed the door-lock servo; it now feeds the two
    # lid servos, out through the front face beside the cage
    c = get("W_6V_Servo")
    ends = sorted(end_points(c), key=lambda p: p.y)
    far = ends[-1]
    made.append(put("W_6V_Servo", cable(
        [far, (172, 219, 118), (176, 212, 132), (233, 190, 148),
         (234, 100, 146), (240, 50, 128), (241, 12, 112), (232, -4, 100)],
        2.8), YELLOW))
    made.append(put("S_LidServo", cable(
        [(189, 55, 143), (226, 46, 132), (243, 30, 124), (241, 10, 110),
         (234, -4, 98)], 1.4), BLUE))
    return made


ARM_FIXED = ("Arm_Servo1_Base", "Arm_Horn1", "Arm_ThrustRing", "Arm_PCA9685",
             "Arm_PCA9685_Mount", "Arm_SlopeSocket")
NEW_CABLES = ("S_LiDAR_USB", "S_MicArray", "S_FrontCam", "S_Arm_Bus",
              "W_6V_Arm_In", "W_6V_Arm_Out", "S_Arm_J1", "W_6V_Servo",
              "S_LidServo")


def main_build():
    print("=" * 74)
    print("  MEDIBOT X1 v10  -  front cage + 5 x MG996R arm on the slope")
    print("=" * 74)
    for n, p in POSES.items():
        if not (PSI_WIN[0] - 0.5 <= p["psi"] <= PSI_WIN[1] + 0.5):
            print("  !! %s: J1 %.1f outside %s" % (n, p["psi"], PSI_WIN))
    jr = joint_ranges()
    lim = {"psi": 180.0, "t2": 180.0, "t3": ELBOW_RANGE, "t4": 180.0}
    for j, nm in (("psi", "J1 base"), ("t2", "J2 shoulder"),
                  ("t3", "J3 elbow"), ("t4", "J4 wrist")):
        lo, hi, span = jr[j]
        print("  %-12s %7.1f .. %7.1f  span %5.1f / %3.0f  %s"
              % (nm, lo, hi, span, lim[j], "OK" if span <= lim[j] else "*** OVER ***"))
    base_hard = [o for o in solids()
                 if not o.Label.startswith(("W_", "S_", "C_"))]
    cable_base = {n: {c[1] for c in clashes([get(n)], base_hard)}
                  for n in ("S_LiDAR_USB", "S_MicArray", "S_FrontCam",
                            "W_6V_Servo")}
    moved_lbls = set(LIDAR_PARTS) | {"MicArray_4ch", "MicArray_Capsules"} | \
        set(CAM_PARTS) | set(STRIP_PARTS)
    moved_base = {(a, b) for a, b, _ in clashes([get(l) for l in moved_lbls],
                                                base_hard)}
    fixed = build_top_half()
    cables = build_cables()
    build_arm("park")
    lid(False)
    doc.recompute()
    sol = solids()
    hard = [o for o in sol if not o.Label.startswith(("W_", "S_", "C_"))
            and not is_moving(o)]
    inner = [o for o in hard if o.Label not in ("BodyShell",)]
    new_fixed = list(fixed) + [get(l) for l in moved_lbls]
    ign = {("Arm_Servo1_Base", "TopCap"), ("Arm_Horn1", "TopCap"),
           ("Arm_ThrustRing", "Arm_Horn1"), ("Arm_PCA9685_Mount", "TopCap"),
           ("Lidar_Riser", "TopCap"), ("Cage_Frame", "BayLip"),
           ("Cage_Frame", "BayFloor"), ("Slope_Panel", "TopCap"),
           ("Cage_Lid", "Cage_Frame"), ("Arm_SlopeSocket", "Slope_Panel"),
           ("Arm_SlopeSocket", "TopCap"), ("Arm_SlopeSocket", "Arm_ThrustRing"),
           ("Arm_SlopeSocket", "Arm_Horn1"), ("Arm_SlopeSocket", "Arm_Servo1_Base")}
    cl = [c for c in clashes(new_fixed, [o for o in inner if o not in new_fixed])
          if (c[0], c[1]) not in ign and (c[1], c[0]) not in ign
          and (c[0], c[1]) not in moved_base]
    # fixed new parts against each other (lid vs frame etc.)
    for i, a in enumerate(fixed):
        for b in fixed[i + 1:]:
            cl += [c for c in clashes([a], [b])
                   if (c[0], c[1]) not in ign and (c[1], c[0]) not in ign]
    print("  new/moved parts vs robot: %s" % (cl if cl else "none"))
    cl = []
    for k in cables:
        base = cable_base.get(k.Label, set())
        cl += [c for c in clashes([k], inner)
               if c[1] not in base and c[1] not in (
                   "MountPlate_Compute", "MountPlate_Power", "TopCap",
                   "PDB_Terminals", "ESP32P4_Header", "Arm_PCA9685",
                   "Buck_6V_Arm", "RaspberryPi5", "Cage_LidServo",
                   "ESP32P4_DevKit",
                   "Cage_Frame", "Arm_Servo1_Base")]
    print("  re-run / new cables vs parts: %s" % (cl if cl else "none"))
    olds = [o for o in sol if o.Label.startswith(("W_", "S_", "C_"))
            and o.Label not in NEW_CABLES]
    cl = clashes(olds, [get("Arm_Servo1_Base"), get("Arm_PCA9685"),
                        get("Buck_6V_Arm"), get("Buck_6V_Arm_Heatsink"),
                        get("MicArray_4ch"), get("Slope_Panel"),
                        get("Cage_Frame"), get("Cage_LidServo")]
                 + [get(l) for l in CAM_PARTS])
    print("  existing cables crossing new parts: %s" % (cl if cl else "none"))
    print()
    for p in ("park", "pick_L", "pick_R", "pick_F", "cage_drop"):
        lid(p.startswith("cage"))
        check(p)
    lid(False)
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
    print("  LiDAR scan plane Z %.0f-%.0f (parked): %s"
          % (SCAN_Z[0], SCAN_Z[1], ", ".join(blk) if blk else "CLEAR, full 360"))
    inv = [o.Label for o in solids() if not o.Shape.isValid()]
    print("  invalid shapes: %s" % (", ".join(inv) if inv else "none"))
    print("  total solids: %d" % len(solids()))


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
    for l in ("Cage_Window_Front", "Cage_Window_L", "Cage_Window_R",
              "Cage_Lid"):
        o = get(l)
        if o and o.ViewObject:
            o.ViewObject.Transparency = 55

    def snap(name, which):
        getattr(view, "view" + which)()
        Gui.SendMsgToActiveView("ViewFit")
        Gui.updateGui()
        p = os.path.join(OUT, name + ".png")
        view.saveImage(p, 2000, 1500, "White")
        print("  saved %s" % p)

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

    build_arm("park"); lid(False)
    for i, (x, y) in enumerate(((120, 0), (165, 8), (140, 18))):
        b, band = pack((x, y, CAGE["z0"] + CAGE["t"] + 9))
        prop("Prop_Med%d" % i, b, MED); prop("Prop_MedBand%d" % i, band, MED_BAND)
    doc.recompute()
    snap("v10_01_parked_iso", "Isometric")
    snap("v10_02_parked_front", "Front")
    snap("v10_03_parked_right", "Right")
    snap("v10_04_parked_top", "Top")
    clear_props()
    for side, pose in (("left", "pick_L"), ("right", "pick_R"),
                       ("front", "pick_F")):
        build_arm(pose); lid(False)
        g = grip_point(pose)
        b, band = pack((g.x, g.y, 9.0))
        prop("Prop_Pack", b, MED); prop("Prop_PackBand", band, MED_BAND)
        doc.recompute()
        snap("v10_05_pick_%s_iso" % side, "Isometric")
        snap("v10_06_pick_%s_front" % side, "Front")
        clear_props()
    build_arm("cage_drop"); lid(True)
    g = grip_point("cage_drop")
    b, band = pack((g.x, g.y, g.z))
    prop("Prop_Pack", b, MED); prop("Prop_PackBand", band, MED_BAND)
    doc.recompute()
    snap("v10_07_drop_in_cage_iso", "Isometric")
    snap("v10_08_drop_in_cage_right", "Right")
    clear_props()
    lid(False); build_arm("park"); doc.recompute()


if _standalone:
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
elif globals().get("RUN_MODE_V10") != "lib":
    main_build()
