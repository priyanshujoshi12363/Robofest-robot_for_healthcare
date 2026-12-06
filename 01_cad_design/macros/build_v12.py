"""build_v12.py - MEDIBOT X1 v12: inclined arm base on the slope + separate arm file.

Built on v11 (v7 bay with the bottom-axle door). Changes:

    SLOPE BASE  The arm base now sits IN the slope and is tilted with it
                (20.6 deg). The J1 servo axis is square to the slope, so the
                arm turns left/right on the incline. The robot file carries
                only the base: socket ring, J1 MG996R, horn, thrust ring.
    ARM FILE    The whole arm goes in its own file, RobofestArm_v12.FCStd:
                  Arm_Live     the arm on the robot, driven by
                               play_arm_v12.FCMacro (runs the full cycle)
                  Stage_1..7   rest / unfold / pick L / pick R / pick F /
                               lift / drop in bay, side by side, each on a
                               ghost of the robot
                Rest stage is inside the 30 x 30 x 30 cm cube.

Run standalone in the FreeCAD GUI: freecad.exe build_v12.py
"""
import math
import os
import Part
import FreeCAD as App

V = App.Vector
V7 = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v7.FCStd"
V11_SRC = r"D:\robo_fest\01_cad_design\macros\build_v11.py"

_standalone12 = "doc" not in globals()
if _standalone12:
    doc = App.openDocument(V7)
RUN_MODE_V10 = "lib"
exec(open(V11_SRC, encoding="utf-8").read(), globals())

DST = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v12.FCStd"
STEP = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v12.step"
FULL = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v12_FULL.FCStd"
FULL_STEP = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_v12_FULL.step"
ARM_DST = r"D:\robo_fest\01_cad_design\RobofestArm_v12.FCStd"
ARM_STEP = r"D:\robo_fest\01_cad_design\RobofestArm_v12.step"
MACRO = r"D:\robo_fest\01_cad_design\macros\play_arm_v12.FCMacro"
OUT = r"D:\robo_fest\02_images\v12"

# ------------------------------------------------------ inclined base
SLOPE_A = math.degrees(math.atan2(SLOPE["z1"] - SLOPE["z0"],
                                  SLOPE["y1"] - SLOPE["y0"]))     # 20.6
BASE_X, BASE_Y = 150.0, 84.0
BASE_P = V(BASE_X, BASE_Y, SLOPE["z0"] + (BASE_Y - SLOPE["y0"])
           * math.tan(math.radians(SLOPE_A)))                     # on surface
J1L = 4.0                     # servo spline face above the slope surface
TT_L = J1L + 6.0              # horn 3 + turntable 3 -> turntable top
BASE_R = 30.0                 # base ring radius
MOUNT = App.Placement(BASE_P, App.Rotation(V(1, 0, 0), SLOPE_A))   # slope frame
B0 = MOUNT.multiply(tr(0, 0, TT_L))                                # turntable top
_sa, _ca = math.sin(math.radians(SLOPE_A)), math.cos(math.radians(SLOPE_A))


# ============================================================ kinematics
def frames(p):
    B = B0.multiply(App.Placement(V(), App.Rotation(V(0, 0, 1), p["psi"])))
    S = B.multiply(tr(0, 0, SH_DZ))
    U = S.multiply(rotY(-p["t2"]))
    E = U.multiply(tr(L1, 0, 0)).multiply(rotY(-p["t3"]))
    W = E.multiply(tr(L2, C_OFF, 0)).multiply(rotY(-p["t4"]))
    return B, S, U, E, W


def ik(target, elbow_up=True, grip=12.0, tilt=0.0):
    """Grip centre at target (world). The gripper points as close to straight
    down (world) as the arm plane allows, leaned outward by tilt deg."""
    loc = B0.inverse().multVec(V(*target))
    dx, dy, dz = loc.x, loc.y, loc.z
    R = math.hypot(dx, dy)
    if R <= C_OFF:
        raise ValueError("target inside the forearm offset")
    rg = math.sqrt(R * R - C_OFF * C_OFF)
    psi_r = math.atan2(dy, dx) - math.atan2(C_OFF, rg)
    psi = math.degrees(psi_r)
    while psi > PSI_WIN[1] + 0.5:
        psi -= 360.0
    while psi < PSI_WIN[0] - 0.5:
        psi += 360.0
    # world-down seen in the slope frame is (0, -sin a, -cos a). tilt > 0
    # leans the gripper tip back toward the base, so straight down (world)
    # needs tau0 = -(outward part of the slope tilt)
    tau0 = math.degrees(math.atan2(_sa * math.sin(psi_r), _ca))
    t = math.radians(tau0 + tilt)
    r = rg + L3 * math.sin(t)
    wz = dz + L3 * math.cos(t) - SH_DZ
    c3 = (r * r + wz * wz - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    if abs(c3) > 1:
        raise ValueError("out of reach (%.1f mm)" % math.hypot(r, wz))
    t3 = -math.acos(c3) if elbow_up else math.acos(c3)
    t2 = math.atan2(wz, r) - math.atan2(L2 * math.sin(t3),
                                        L1 + L2 * math.cos(t3))
    t2, t3 = math.degrees(t2), math.degrees(t3)
    return dict(psi=psi, t2=t2, t3=t3,
                t4=-90.0 - math.degrees(t) - t2 - t3, grip=grip)


# J1 window: the arm parks folded to the RIGHT (psi 0) - folded left, the
# tilted base swings the forearm down the slope and out of the cube
PSI_WIN = (-185.0, 5.0)
CAGE_DROP = (198.0, -12.0, 143.0)      # over the open door, pack slides in
CAGE_TILT = 61.0                       # gripper tipped toward the bay to drop
PICK_L = (-15.0, 60.0, 15.0)             # 45 mm out from the left wheels
PICK_R = (330.0, 100.0, 15.0)            # 60 mm out, behind the front wheel
PICK_F = (150.0, -90.0, 15.0)            # 84 mm in front of the bumper
_cage = ik(CAGE_DROP, grip=16.0, tilt=CAGE_TILT)
_pick = {k: ik(v, grip=11.5) for k, v in (("L", PICK_L), ("R", PICK_R),
                                          ("F", PICK_F))}
POSES = {
    "park": dict(psi=0.0, t2=4.0, t3=176.0, t4=15.0, grip=3.0),
    "cage_above": ik(CAGE_DROP, grip=11.5, tilt=CAGE_TILT),
    "cage_drop": _cage,
    "cage_up": ik(CAGE_DROP, grip=16.0, tilt=CAGE_TILT),
}
for k in ("L", "R", "F"):
    P = {"L": PICK_L, "R": PICK_R, "F": PICK_F}[k]
    psi = _pick[k]["psi"]
    POSES["up_%s" % k] = up(psi, 16.0)
    POSES["up_%sc" % k] = up(psi, 11.5)
    POSES["pick_%s_above" % k] = ik(lifted(P, 40), grip=16.0)
    POSES["pick_%s" % k] = ik(P, grip=11.5)
    POSES["lift_%s" % k] = ik(lifted(P, 40), grip=11.5)
POSES["up_C"] = up(_cage["psi"], 11.5)
POSES["up_Co"] = up(_cage["psi"], 16.0)
POSES["up_P"] = up(0.0, 3.0)


# ============================================================ arm tweaks
# The cranked forearm holds the elbow from the horn side only (that is what
# lets it fold flat beside the upper arm), so the old idler-side bush has
# nothing to carry: dropped. The horn side is made stiffer instead.
FA_PLATE_T = 5.0          # horn plate 2.5 -> 5 mm, for a 25T aluminium horn


def forearm_shape():
    y0, y1 = Y_PLATE_H[0], Y_PLATE_H[0] + FA_PLATE_T
    plate = bx(-12, y0, -12, 22, y1, 12).fuse(
        cyl(12, y1 - y0, (0, y0, 0), (0, 1, 0)))
    plate = plate.cut(cyl(3.0, 10, (0, y0 - 1, 0), (0, 1, 0)))
    for a in range(45, 360, 90):            # 4 x M3 to the alu horn, r 8
        plate = plate.cut(cyl(1.6, 10, (8 * math.cos(math.radians(a)), y0 - 1,
                                        8 * math.sin(math.radians(a))),
                              (0, 1, 0)))
    web = bx(14, y0, -12, 22, C_OFF + Y_PLATE_I[1], 12)
    body = moved(fuse([link_plates(L2), joint_bracket(L2)]), tr(0, C_OFF, 0))
    body = body.cut(cyl(12, 80, (0, C_OFF - 40, 0), (0, 1, 0)))
    return fuse([plate, web, body])


# ---- structural upgrade (arm only): box-section links with X-braced
# sides, gusseted servo clamps. Outer size unchanged.
RIB = 3.0                 # X rib width
WALL_T = 2.5              # top/bottom box walls


def _x_bay_cutters(a, b, h, y0, y1):
    """Four triangles between an X brace and a bay's frame, as cutters."""
    cx = (a + b) / 2.0
    tris = [((a, h), (b, h), (cx, 0.0)), ((a, -h), (b, -h), (cx, 0.0)),
            ((a, h), (a, -h), (cx, 0.0)), ((b, h), (b, -h), (cx, 0.0))]
    out = []
    for t in tris:
        gx = sum(p[0] for p in t) / 3.0
        gz = sum(p[1] for p in t) / 3.0
        # shrink about the centroid so ribs and rim are left standing
        pts = []
        for (x, z) in t:
            r = math.hypot(x - gx, z - gz)
            k = max(0.0, (r - RIB * 1.6) / r) if r > 0 else 0.0
            pts.append(V(gx + (x - gx) * k, y0 - 1, gz + (z - gz) * k))
        if min(math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z)
               for i in range(3)) < 2.0:
            continue
        w = Part.makePolygon(pts + [pts[0]])
        out.append(Part.Face(w).extrude(V(0, y1 - y0 + 2, 0)))
    return out


def link_plates(length):
    """Box-section link: two side plates with X bracing, closed top and
    bottom between them, from the joint hub out to the far servo clamp."""
    x1 = length - 44.0
    h_in = 11.0 - WALL_T                  # bay half-height inside the walls
    span = x1 - 16.0
    n = max(1, int(round(span / 34.0)))
    bw = span / n
    out = []
    for y0, y1 in (Y_PLATE_H, Y_PLATE_I):
        p = bx(0, y0, -11, x1, y1, 11).fuse(cyl(11, y1 - y0, (0, y0, 0),
                                                (0, 1, 0)))
        for i in range(n):
            a, b = 16.0 + i * bw + RIB / 2, 16.0 + (i + 1) * bw - RIB / 2
            for c in _x_bay_cutters(a, b, h_in - RIB / 2, y0, y1):
                p = p.cut(c)
        p = p.cut(cyl(3.0, y1 - y0 + 2, (0, y0 - 1, 0), (0, 1, 0)))
        out.append(p)
    # top + bottom walls close the box between the plates
    ya, yb = Y_PLATE_I[1], Y_PLATE_H[0]
    for z0 in (11.0 - WALL_T, -11.0):
        # start past the swing circle of the joint servo's tabs (r 19.7)
        out.append(bx(21.0, ya, z0, x1, yb, z0 + WALL_T))
    return fuse(out)


_joint_bracket_v9 = joint_bracket


def joint_bracket(x_end):
    """v9 clamp + gussets in the four inside corners of the end web."""
    jb = _joint_bracket_v9(x_end)
    zc = S_WID / 2
    xb = x_end - 41.0
    g = 3.2
    gus = []
    for sz in (1, -1):
        pts = [V(xb, Y_CHEEK[1], sz * zc), V(xb + g, Y_CHEEK[1], sz * zc),
               V(xb, Y_CHEEK[1], sz * (zc - g))]
        f = Part.Face(Part.makePolygon(pts + [pts[0]]))
        gus.append(f.extrude(V(0, (Y_FACE - S_FACE) - Y_CHEEK[1], 0)))
    return fuse([jb] + gus)


_arm_local_parts_v10 = arm_local_parts


def arm_local_parts(grip):
    return [t for t in _arm_local_parts_v10(grip) if t[0] != "Arm_Idler3"]


# =========================================================== robot changes
_build_top_half_v11 = build_top_half
_build_cables_v11 = build_cables


def on_slope(shape):
    return moved(shape, MOUNT)


def build_top_half():
    made = _build_top_half_v11()
    # drop v11's vertical base, rebuild it square to the slope
    for l in ("Arm_SlopeSocket", "Arm_Servo1_Base", "Arm_Horn1",
              "Arm_ThrustRing", "Slope_Panel"):
        o = get(l)
        if o is not None:
            made = [m for m in made if m.Name != o.Name]
            doc.removeObject(o.Name)
    ext = (S_TAB_LEN - S_LEN) / 2
    pocket = on_slope(bx(-S_WID / 2 - 0.5, -S_SHAFT_OFF - ext - 0.5, -70.0,
                         S_WID / 2 + 0.5, S_LEN - S_SHAFT_OFF + ext + 0.5,
                         J1L + 0.5))
    shaft = on_slope(cyl(14.0, 90, (0, 0, -70)))
    well = on_slope(cyl(23.5, 30, (0, 0, J1L - 1.0)))
    for l in ("TopCap", "BodyShell"):
        o = get(l)
        o.Shape = o.Shape.cut(pocket).cut(shaft).removeSplitter()
    S = SLOPE
    panel = slope_prism(S["y0"], S["z0"], S["y1"], S["z1"], None,
                        x0=50.0, x1=250.0, t=S["t"])
    panel = panel.cut(pocket).cut(shaft).cut(well).cut(
        on_slope(cyl(BASE_R - 0.2, 30, (0, 0, -10))))
    made.append(put("Slope_Panel", panel, SLOPE_COL))
    # the base: a ring set into the slope, its top face parallel to it
    ring = cyl(BASE_R, TT_L + 4.0 + 2.0, (0, 0, -6.0))
    ring = ring.cut(cyl(23.5, 30, (0, 0, J1L - 1.0)))
    ring = ring.cut(bx(-S_WID / 2 - 0.5, -S_SHAFT_OFF - ext - 0.5, -70.0,
                       S_WID / 2 + 0.5, S_LEN - S_SHAFT_OFF + ext + 0.5,
                       J1L + 0.5))
    try:
        top = [e for e in ring.Edges if abs(e.BoundBox.ZMax - TT_L) < 0.01
               and e.BoundBox.XLength > 2 * BASE_R - 1]
        ring = ring.makeChamfer(2.0, top)
    except Exception:
        pass
    made.append(put("Arm_SlopeSocket", on_slope(ring), SLOPE_COL))
    j1 = moved(mg996r(), App.Placement(V(0, 0, J1L),
                                       App.Rotation(V(0, 0, 1), -90)))
    made.append(put("Arm_Servo1_Base", on_slope(j1), SERVO_BLK))
    made.append(put("Arm_Horn1", on_slope(moved(horn_disc(),
                                                tr(0, 0, J1L))), HORN))
    tr_ring = cyl(22.5, 3.0, (0, 0, J1L - 0.5)).cut(
        cyl(18.0, 10, (0, 0, J1L - 2)))
    made.append(put("Arm_ThrustRing", on_slope(tr_ring), ALU))
    # front camera fascia is printed: it carries 4 M2 standoffs for the Pi
    # Camera Module 3 board (holes 21 x 12.5 mm, top pair 2 mm from the top)
    fas, cam = get("CamStripe"), get("CamBarrel").Shape.BoundBox
    fb = fas.Shape.BoundBox
    cx = (cam.XMin + cam.XMax) / 2
    so = []
    for dx in (-10.5, 10.5):
        for z in (cam.ZMax - 2.0, cam.ZMax - 14.5):
            so.append(cyl(2.4, cam.YMin - fb.YMax, (cx + dx, fb.YMax, z),
                          (0, 1, 0)).cut(cyl(0.9, 20, (cx + dx, fb.YMax - 1, z),
                                             (0, 1, 0))))
    col = fas.ViewObject.ShapeColor if fas.ViewObject else SLOPE_COL
    # the v7 strip is two halves with a gap for the camera: bridge it and
    # cut a square lens window for the bezel, so it is one printed piece
    bz = get("CamBezel").Shape.BoundBox
    bridge = bx(cx - 11.0, fb.YMin, fb.ZMin, cx + 11.0, fb.YMax, fb.ZMax)
    bridge = bridge.cut(bx(bz.XMin - 0.3, fb.YMin - 1, bz.ZMin - 0.3,
                           bz.XMax + 0.3, fb.YMax + 1, bz.ZMax + 0.3))
    so.append(bridge)
    fas_new = put("CamStripe", fuse([fas.Shape] + so).cut(
        get("Slope_Panel").Shape).removeSplitter(), col)   # trim under slope
    made.append(fas_new)
    return made


def build_cables():
    made = _build_cables_v11()
    o = get("S_Arm_J1")
    made = [m for m in made if m.Name != o.Name]
    doc.removeObject(o.Name)
    end = MOUNT.multVec(V(0, S_LEN - S_SHAFT_OFF + 2.5, J1L - S_TOTAL + 4))
    mid = MOUNT.multVec(V(0, S_LEN - S_SHAFT_OFF + 12, J1L - S_TOTAL + 2))
    made.append(put("S_Arm_J1", cable(
        [(166, 130, 175), (158, mid.y + 4, mid.z + 2), (mid.x, mid.y, mid.z),
         (end.x, end.y, end.z)], 1.6), YELLOW))
    return made


# ============================================================ arm file
STAGES = [("Stage_1_Rest", "park", False),
          ("Stage_2_Unfold", "up_F", False),
          ("Stage_3_PickLeft", "pick_L", False),
          ("Stage_4_PickRight", "pick_R", False),
          ("Stage_5_PickFront", "pick_F", False),
          ("Stage_6_Lift", "lift_F", False),
          ("Stage_7_DropInBay", "cage_drop", True)]
GHOST = ("ChassisBand", "BodyShell", "TopCap", "SidePanel", "Slope_Panel",
         "Lidar_Riser", "LidarBase", "LidarBody", "LidarRing",
         "BayDoor_Frame", "BayDoor_Window", "Door_Knuckles", "Door_Sill",
         "Door_Servo", "Wheel_WFL", "Wheel_WFR", "Wheel_WRL", "Wheel_WRR")
BASE_PARTS = ("Arm_SlopeSocket", "Arm_Servo1_Base", "Arm_Horn1",
              "Arm_ThrustRing")
STAGE_DX = 420.0
FRAME_KEYS = ("B", "S", "U", "UE", "E", "EW", "W")


def frame_map(p):
    B, S, U, E, W = frames(p)
    return {"B": B, "S": S, "U": U, "UE": U.multiply(tr(L1, 0, 0)), "E": E,
            "EW": E.multiply(tr(L2, C_OFF, 0)), "W": W}


def make_arm_doc():
    import FreeCADGui as Gui
    for d in list(App.listDocuments().values()):
        if d.FileName and d.FileName.replace("\\", "/") == ARM_DST.replace("\\", "/"):
            App.closeDocument(d.Name)
    ad = App.newDocument("RobofestArm_v12")

    def add(group, label, shape, col, transp=0, pl=None):
        o = ad.addObject("Part::Feature", label)
        o.Shape = shape
        if pl is not None:
            o.Placement = pl
        group.addObject(o)
        if o.ViewObject:
            o.ViewObject.ShapeColor = col
            o.ViewObject.Transparency = transp
            o.ViewObject.Deviation = 0.4
        return o

    def ghost_shape():
        return Part.makeCompound([get(l).Shape.copy() for l in GHOST
                                  if get(l) is not None])

    base = [(l, get(l).Shape.copy(), get(l).ViewObject.ShapeColor
             if get(l).ViewObject else (0.2, 0.2, 0.2)) for l in BASE_PARTS]
    # ---- live arm on the robot: local shapes + placements (animated)
    lid(False)
    g = ad.addObject("App::DocumentObjectGroup", "Arm_Live")
    add(g, "Live_RobotGhost", ghost_shape(), (0.75, 0.78, 0.82), 75)
    for l, s, c in base:
        add(g, "Live_" + l, s, c)
    F = frame_map(POSES["park"])
    for lbl, f, sh, col in arm_local_parts(11.5):
        o = add(g, "Live_" + lbl, sh.copy(), col, 0, F[f])
        o.addProperty("App::PropertyString", "Frame", "Arm").Frame = f
    # ---- stages side by side
    cube = Part.makeBox(300, 300, 300)
    for i, (name, pose, door_open) in enumerate(STAGES):
        dx = STAGE_DX * (i + 1)
        lid(door_open)
        sg = ad.addObject("App::DocumentObjectGroup", name)
        gs = ghost_shape()
        gs.translate(V(dx, 0, 0))
        add(sg, name + "_RobotGhost", gs, (0.75, 0.78, 0.82), 70)
        for l, s, c in base:
            s2 = s.copy()
            s2.translate(V(dx, 0, 0))
            add(sg, "%s_%s" % (name, l), s2, c)
        for lbl, sh, col in pose_shapes(pose):
            s2 = sh.copy()
            s2.translate(V(dx, 0, 0))
            add(sg, "%s_%s" % (name, lbl), s2, col)
        if pose == "park":
            # 30 cm cube around the parked robot (wireframe)
            bb = Part.makeCompound([get(l).Shape for l in GHOST]).BoundBox
            c = cube.copy()
            c.translate(V(dx + bb.Center.x - 150, bb.Center.y - 150,
                          bb.ZMin))
            o = add(sg, name + "_30cm_Cube", c, (0.1, 0.7, 0.2), 0)
            if o.ViewObject:
                o.ViewObject.DisplayMode = "Wireframe"
                o.ViewObject.LineWidth = 2.0
        if pose.startswith(("pick", "lift")):
            gp = grip_of(POSES[pose])
            pk = bx(gp.x - 11, gp.y - 10, gp.z - 9, gp.x + 11, gp.y + 10,
                    gp.z + 9)
            pk.translate(V(dx, 0, 0))
            add(sg, name + "_MedPack", pk, MED)
    lid(False)
    ad.recompute()
    ad.saveAs(ARM_DST)
    import Import
    Import.export([o for o in ad.Objects if o.isDerivedFrom("Part::Feature")
                   and not o.Label.endswith(("RobotGhost", "30cm_Cube"))],
                  ARM_STEP)
    return ad


def write_macro():
    seq = [(n, POSES[n]) for n in SEQUENCE]
    lines = ["# play_arm_v12.FCMacro - runs the MEDIBOT X1 arm through its cycle",
             "# Open RobofestArm_v12.FCStd, then Macro > Execute this file.",
             "import FreeCAD as App, FreeCADGui as Gui, time",
             "V = App.Vector",
             "R = App.Rotation",
             "P = App.Placement",
             "B0 = P(V(%r, %r, %r), R(%r, %r, %r, %r))" % (
                 B0.Base.x, B0.Base.y, B0.Base.z, B0.Rotation.Q[0],
                 B0.Rotation.Q[1], B0.Rotation.Q[2], B0.Rotation.Q[3]),
             "SH_DZ, L1, L2, C_OFF = %r, %r, %r, %r" % (SH_DZ, L1, L2, C_OFF),
             "SEQ = %r" % [(n, {k: round(v, 2) for k, v in p.items()})
                           for n, p in seq],
             "STEPS, DT = 18, 0.03",
             "",
             "def tr(x, y, z): return P(V(x, y, z), R())",
             "def ry(d): return P(V(), R(V(0, 1, 0), d))",
             "def frames(p):",
             "    B = B0.multiply(P(V(), R(V(0, 0, 1), p['psi'])))",
             "    S = B.multiply(tr(0, 0, SH_DZ))",
             "    U = S.multiply(ry(-p['t2']))",
             "    E = U.multiply(tr(L1, 0, 0)).multiply(ry(-p['t3']))",
             "    W = E.multiply(tr(L2, C_OFF, 0)).multiply(ry(-p['t4']))",
             "    return {'B': B, 'S': S, 'U': U, 'UE': U.multiply(tr(L1, 0, 0)),",
             "            'E': E, 'EW': E.multiply(tr(L2, C_OFF, 0)), 'W': W}",
             "",
             "doc = App.ActiveDocument",
             "parts = [o for o in doc.Objects if hasattr(o, 'Frame')]",
             "def show(p):",
             "    F = frames(p)",
             "    for o in parts:",
             "        o.Placement = F[o.Frame]",
             "    Gui.updateGui()",
             "for i in range(len(SEQ) - 1):",
             "    a, b = SEQ[i][1], SEQ[i + 1][1]",
             "    App.Console.PrintMessage('%s -> %s\\n' % (SEQ[i][0], SEQ[i + 1][0]))",
             "    for s in range(STEPS + 1):",
             "        f = s / float(STEPS)",
             "        show({k: a[k] + f * (b[k] - a[k]) for k in ('psi', 't2', 't3', 't4')})",
             "        time.sleep(DT)",
             ""]
    open(MACRO, "w", encoding="utf-8").write("\n".join(lines))


def render12(ad):
    import FreeCADGui as Gui
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    Gui.setActiveDocument(ad.Name)
    view = Gui.getDocument(ad.Name).activeView()

    def snap(name, which):
        getattr(view, "view" + which)()
        Gui.SendMsgToActiveView("ViewFit")
        Gui.updateGui()
        p = os.path.join(OUT, name + ".png")
        view.saveImage(p, 2400, 1200, "White")
        print("  saved %s" % p)

    live = ad.getObject("Arm_Live")
    live.ViewObject.Visibility = False
    snap("v12_arm_stages_iso", "Isometric")
    snap("v12_arm_stages_front", "Front")
    snap("v12_arm_stages_right", "Right")
    live.ViewObject.Visibility = True


if _standalone12:
    main_build()
    doc.recompute()
    # full model: robot + arm parked, everything visible
    for o in doc.Objects:
        if o.ViewObject:
            o.ViewObject.Visibility = True
    doc.saveAs(FULL)
    import Import
    Import.export(solids(), FULL_STEP)
    print("  saved %s" % FULL)
    write_macro()
    import FreeCADGui as Gui
    has_gui = Gui.ActiveDocument is not None
    ad = make_arm_doc()
    # robot file: everything except the moving arm (base stays on the slope)
    for o in list(doc.Objects):
        if is_moving(o):
            doc.removeObject(o.Name)
    doc.recompute()
    App.setActiveDocument(doc.Name)
    doc.saveAs(DST)
    import Import
    Import.export(solids(), STEP)
    print("  saved %s" % DST)
    print("  saved %s" % ARM_DST)
    if has_gui:
        Gui.setActiveDocument(doc.Name)
        v = Gui.getDocument(doc.Name).activeView()
        if not os.path.isdir(OUT):
            os.makedirs(OUT)
        for which in ("Isometric", "Right"):
            getattr(v, "view" + which)()
            Gui.SendMsgToActiveView("ViewFit")
            Gui.updateGui()
            v.saveImage(os.path.join(OUT, "v12_robot_base_%s.png"
                                     % which.lower()), 2000, 1500, "White")
        render12(ad)
elif globals().get("RUN_MODE_V12") != "lib":
    main_build()
