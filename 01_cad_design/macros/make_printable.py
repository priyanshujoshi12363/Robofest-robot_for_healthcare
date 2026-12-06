"""make_printable.py - 3D-printable frame set from the full model.

Takes RobofestHealthcareBot_<VERSION>_FULL.FCStd and writes:

    RobofestHealthcareBot_<VERSION>_PRINT.FCStd   only the printed parts, assembled
    RobofestHealthcareBot_<VERSION>_PRINT.step    same, as STEP
    print/stl/*.stl                         one STL per part, laid flat for
                                            printing, units mm
    print/stl_split_220/*.stl               the three big shells cut in half
                                            for 220 x 220 mm beds
    print/PRINT_LIST.md                     part list: qty, material, size

What changes on the way:
  * BodyShell, TopCap and ChassisBand are modelled as solid blocks in the
    assembly. Printed solid they would be ~7 L of plastic, so they are
    hollowed to 3 mm walls (shell: open top and bottom, bay walls kept;
    cap: open underneath; chassis: floor + walls + deck).
  * Every printed part gets an exact-shape pocket (+0.3 mm fit) wherever a bought
    component sits inside it (motors, sensors, boards, the door window).
  * Electronics, servos, wheels, sensors, cables, horns, the acrylic door
    window - everything that is bought, not printed - is left out.
"""
import os
import Part
import FreeCAD as App

V = App.Vector

VERSION = "v12"
SRC = "D:/robo_fest/01_cad_design/RobofestHealthcareBot_%s_FULL.FCStd" % VERSION
DST = "D:/robo_fest/01_cad_design/RobofestHealthcareBot_%s_PRINT.FCStd" % VERSION
STEP = "D:/robo_fest/01_cad_design/RobofestHealthcareBot_%s_PRINT.step" % VERSION
PDIR = r"D:\robo_fest\01_cad_design\print"
WALL = 3.0
CLEAR = 0.3
BED = 256.0          # Bambu / Prusa-XL class
SMALL_BED = 220.0    # Ender-3 class

# label: (material, note)
PRINTED = {
    # ---------------------------------------------------------- body frame
    "BodyShell": ("PETG", "hollowed to 3 mm, open top/bottom, bay walls kept"),
    "TopCap": ("PETG", "lid, hollowed from below, print top face down"),
    "ChassisBand": ("PETG", "chassis tub: floor + walls + deck, motor pockets"),
    "SidePanel": ("PETG", "right service panel"),
    "MountPlate_Compute": ("PETG", "compute deck"),
    "MountPlate_Power": ("PETG", "power deck"),
    "MotorBracket_FL": ("PETG", "motor clamp"),
    "MotorBracket_FR": ("PETG", "motor clamp"),
    "MotorBracket_RL": ("PETG", "motor clamp"),
    "MotorBracket_RR": ("PETG", "motor clamp"),
    # ------------------------------------------------------- medicine bay
    "BayFloor": ("PETG", "tray floor, sits on the load cell"),
    "BayCeiling": ("PETG", ""),
    "BayBackWall": ("PETG", ""),
    "BayBackStop": ("PETG", ""),
    "BayRailL": ("PETG", ""),
    "BayRailR": ("PETG", ""),
    "BayLip": ("PETG", "door surround"),
    "BayCamMount": ("PETG", ""),
    "BayDoor_Frame": ("PETG", "window is 3 mm acrylic, not printed"),
    "BayDoor_Seal": ("TPU 95A", "door gasket"),
    "Door_Knuckles": ("PETG", "bottom-axle knuckles, 3 mm steel pin"),
    "Door_Sill": ("PETG", "sill + left axle bracket"),
    # ------------------------------------------------- slope + arm base
    "Slope_Panel": ("PETG", "20.6 deg front slope"),
    "CamStripe": ("PETG", "front camera fascia: lens + LED windows, 4 x M2 standoffs for Pi Camera Module 3"),
    "Arm_SlopeSocket": ("PETG", "inclined arm base ring, set in the slope"),
    "Lidar_Riser": ("PETG", "lifts the LiDAR 30 mm, hollow for the USB lead"),
    # ----------------------------------------------------------------- arm
    "Arm_Turntable": ("PETG", "bolts to the J1 MG996R horn"),
    "Arm_ThrustRing": ("PETG", "or a 40 mm thrust bearing"),
    "Arm_ShoulderBracket": ("PETG", "holds the J2 shoulder MG996R"),
    "Arm_UpperArm": ("PETG", "95 mm link + elbow servo clamp"),
    "Arm_Forearm": ("PETG", "140 mm cranked link, 5 mm horn plate: use a 25T aluminium horn, 4 x M3"),
    "Arm_GripperFrame": ("PETG", "wrist yoke, gripper servo cradle, camera post"),
    "Arm_GripperJaws": ("PETG", "gear-coupled jaws"),
    "Arm_GripperPads": ("TPU 95A", "grip pads"),
    "Arm_Idler2": ("PETG", "idler bush (or a 10 mm flanged bearing)"),
    "Arm_Idler4": ("PETG", "idler bush (or a 10 mm flanged bearing)"),
}
HOLLOW = ("BodyShell", "TopCap", "ChassisBand")
SPLIT = ("BodyShell", "TopCap", "ChassisBand")

# bought parts that may sit inside printed parts -> pockets
NOT_POCKET_PREFIX = ("W_", "S_", "C_", "Prop_")


def get(d, label):
    return next((k for k in d.Objects if k.Label == label), None)


def grown(shape, c):
    """Scale a shape about its centre so its extent grows by c on each side."""
    b = shape.BoundBox
    f = [(L + 2 * c) / L if L > 1e-6 else 1.0
         for L in (b.XLength, b.YLength, b.ZLength)]
    m = App.Matrix()
    m.move(V(-b.Center.x, -b.Center.y, -b.Center.z))
    sc = App.Matrix()
    sc.scale(f[0], f[1], f[2])
    m = sc.multiply(m)
    back = App.Matrix()
    back.move(b.Center)
    m = back.multiply(m)
    try:
        return shape.transformGeometry(m)
    except Exception:
        return shape


def outline_prism(shape, z_cut, z0, z1, inset):
    """Inner prism: horizontal section of `shape` at z_cut, offset inward."""
    sec = shape.slice(V(0, 0, 1), z_cut)
    w = max(sec, key=lambda k: Part.Face(k).Area)
    inner = w.makeOffset2D(-inset, 0, False, False, False)   # arc joins
    f = Part.Face(inner)
    f.translate(V(0, 0, z0 - z_cut))
    return f.extrude(V(0, 0, z1 - z0))


def bay_cavity(shell):
    """Find the bay cavity cut into the solid shell by probing."""
    def empty(x, y, z):
        return not shell.isInside(V(x, y, z), 0.01, True)
    yc, zc, xc = 0, 0, 0
    y = 32.0
    while empty(150, y, 90) and y < 270:
        y += 0.5
    yc = y
    xl = 150.0
    while empty(xl, 80, 90) and xl > 50:
        xl -= 0.5
    xr = 150.0
    while empty(xr, 80, 90) and xr < 250:
        xr += 0.5
    zl = 90.0
    while empty(150, 80, zl) and zl > 45:
        zl -= 0.5
    zh = 90.0
    while empty(150, 80, zh) and zh < 185:
        zh += 0.5
    return xl, xr, yc, zl, zh


def hollow(label, shape):
    b = shape.BoundBox
    if label == "BodyShell":
        xl, xr, yb, zl, zh = bay_cavity(shape)
        print("    bay cavity X %.1f-%.1f  Y ..%.1f  Z %.1f-%.1f"
              % (xl, xr, yb, zl, zh))
        void = outline_prism(shape, 160.0, b.ZMin - 1, b.ZMax + 1, WALL)
        keep = Part.makeBox(xr - xl + 2 * WALL, yb - b.YMin + WALL + 1,
                            zh - zl + 2 * WALL,
                            V(xl - WALL, b.YMin - 1, zl - WALL))
        void = void.cut(keep)
        return shape.cut(void)
    if label == "TopCap":
        mid = (b.ZMin + b.ZMax) / 2
        void = outline_prism(shape, mid, b.ZMin - 1, b.ZMax - WALL, WALL)
        return shape.cut(void)
    if label == "ChassisBand":
        mid = (b.ZMin + b.ZMax) / 2
        void = outline_prism(shape, mid, b.ZMin + WALL + 1, b.ZMax - WALL - 1,
                             WALL)
        return shape.cut(void)
    return shape


def orient(shape, label):
    """Lay the part down for printing: biggest flat face on the bed, except
    where a better orientation is known."""
    s = shape.copy()
    fixed = {"BodyShell": None, "ChassisBand": None,
             "TopCap": App.Rotation(V(1, 0, 0), 180)}
    if label in fixed:
        if fixed[label] is not None:
            s = s.transformGeometry(App.Placement(V(), fixed[label]).toMatrix())
    else:
        cands = [App.Rotation(), App.Rotation(V(1, 0, 0), 180),
                 App.Rotation(V(1, 0, 0), 90), App.Rotation(V(1, 0, 0), -90),
                 App.Rotation(V(0, 1, 0), 90), App.Rotation(V(0, 1, 0), -90)]
        best, score = s, -1
        for r in cands:
            t = s.copy()
            t.transformShape(App.Placement(V(), r).toMatrix())
            zmin = t.BoundBox.ZMin
            area = sum(f.Area for f in t.Faces
                       if f.Surface.__class__.__name__ == "Plane"
                       and abs(f.BoundBox.ZMax - zmin) < 0.01
                       and abs(f.BoundBox.ZMin - zmin) < 0.01)
            if area > score + 1e-6:
                best, score = t, area
        s = best
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    return s


MESH_BAD = []


def _mesh_ok(m):
    return (m.isSolid() and not m.hasNonManifolds()
            and not m.hasSelfIntersections())


def write_stl(shape, path):
    """Tessellate until the mesh is watertight; try several resolutions,
    then the mesher's own repair, before giving up and reporting it."""
    import MeshPart
    try:
        shape = shape.removeSplitter()
    except Exception:
        pass
    m = None
    for lin, ang in ((0.03, 0.15), (0.05, 0.2), (0.02, 0.1), (0.1, 0.3),
                     (0.01, 0.08)):
        m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin,
                                   AngularDeflection=ang, Relative=False)
        if _mesh_ok(m):
            m.write(path)
            return True
    for _ in range(3):
        m.removeDuplicatedPoints(); m.removeDuplicatedFacets()
        m.fixSelfIntersections(); m.removeNonManifolds()
        m.removeFoldsOnSurface(); m.fillupHoles(1000)
        m.fixIndices(); m.harmonizeNormals()
        if _mesh_ok(m):
            m.write(path)
            return True
    m.write(path)
    MESH_BAD.append(os.path.basename(path))
    return False


def main():
    src = App.openDocument(SRC)
    out = App.newDocument("RobofestHealthcareBot_%s_PRINT" % VERSION)
    for sub in ("stl", "stl_split_220"):
        p = os.path.join(PDIR, sub)
        if not os.path.isdir(p):
            os.makedirs(p)
        for f in os.listdir(p):
            if f.lower().endswith(".stl"):
                os.remove(os.path.join(p, f))

    bought = [o for o in src.Objects
              if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()
              and o.Shape.Volume > 0 and o.Label not in PRINTED
              and not o.Label.startswith(NOT_POCKET_PREFIX)]

    rows = []
    print("=" * 72)
    print("  PRINTABLE FRAME SET")
    print("=" * 72)
    for label, (mat, note) in PRINTED.items():
        o = get(src, label)
        if o is None:
            print("  !! missing %s" % label)
            continue
        s = o.Shape.copy()
        v0 = s.Volume
        if label in HOLLOW:
            s = hollow(label, s)
        # clearance pockets for bought parts sitting inside this part
        pockets = []
        for k in bought:
            if not k.Shape.BoundBox.intersect(s.BoundBox):
                continue
            try:
                if k.Shape.common(s).Volume > 0.5:
                    pockets.append(k)
            except Exception:
                pass
        # exact-shape pockets, grown CLEAR mm each side: a bounding box would
        # eat clamp rings that wrap round their part, and an exact cut leaves
        # coincident faces that won't mesh. The growth is the print fit.
        for k in pockets:
            s = s.cut(grown(k.Shape, CLEAR))
        try:
            s = s.removeSplitter()
        except Exception:
            pass
        sols = s.Solids
        # drop slivers left between pockets and walls (< 1 cm3 and < 1 %)
        big = max(x.Volume for x in sols)
        keep = [x for x in sols if x.Volume >= 1000.0 or x.Volume >= 0.01 * big]
        if len(keep) < len(sols):
            print("    dropped %d sliver(s)" % (len(sols) - len(keep)))
            sols = keep
            s = sols[0] if len(sols) == 1 else Part.makeCompound(sols)
        ok = s.isValid() and all(x.isClosed() for x in sols)
        print("  %-22s %-7s %3d piece(s)  %7.0f -> %7.0f cm3/1000  pockets: %s%s"
              % (label, mat, len(sols), v0, s.Volume,
                 ", ".join(k.Label for k in pockets) or "-",
                 "" if ok else "   *** INVALID ***"))
        no = out.addObject("Part::Feature", label)
        no.Shape = s
        no.Label = label
        if no.ViewObject and o.ViewObject:
            no.ViewObject.ShapeColor = o.ViewObject.ShapeColor
        # STL per piece, laid flat
        for i, piece in enumerate(sols):
            name = label if len(sols) == 1 else "%s_%d" % (label, i + 1)
            p = orient(piece, label)
            bb = p.optimalBoundingBox()
            fits = max(bb.XLength, bb.YLength) <= BED and bb.ZLength <= BED
            fits220 = (max(bb.XLength, bb.YLength) <= SMALL_BED
                       and bb.ZLength <= SMALL_BED)
            write_stl(p, os.path.join(PDIR, "stl", name + ".stl"))
            rows.append((name, mat, bb.XLength, bb.YLength, bb.ZLength,
                         piece.Volume / 1000.0, fits, fits220, note))
        # halves for small beds
        if label in SPLIT:
            b = s.BoundBox
            ym = (b.YMin + b.YMax) / 2
            cutter = Part.makeBox(b.XLength + 20, b.YLength + 20,
                                  b.ZLength + 20,
                                  V(b.XMin - 10, ym, b.ZMin - 10))
            for tag, half in (("front", s.cut(cutter)), ("rear", s.common(cutter))):
                p = orient(half, label)
                write_stl(p, os.path.join(PDIR, "stl_split_220",
                                          "%s_%s.stl" % (label, tag)))
                bb = p.optimalBoundingBox()
                print("      split %-5s %5.0f x %5.0f x %5.0f mm"
                      % (tag, bb.XLength, bb.YLength, bb.ZLength))

    out.recompute()
    out.saveAs(DST)
    import Import
    Import.export([o for o in out.Objects], STEP)
    print("  saved %s" % DST)
    print("  saved %s" % STEP)

    # ------------------------------------------------------------ part list
    tot = {}
    lines = ["# Printable parts - MEDIBOT X1 %s" % VERSION, "",
             "Generated by `macros/make_printable.py` from "
             "`RobofestHealthcareBot_%s_FULL.FCStd`. Units" % VERSION + " mm. One of each unless "
             "the name says otherwise.", "",
             "Settings that suit every PETG part: 0.2 mm layers, 4 walls, "
             "20-25 % gyroid infill, supports only where the slicer flags "
             "overhangs (bay walls inside the shell, door hinges). TPU parts: "
             "100 % infill, slow.", "",
             "Big shells: `stl/` versions need a 256 mm bed (Bambu A1/P1/X1, "
             "Prusa XL). For a 220 mm bed (Ender-3 class) print the halves in "
             "`stl_split_220/` and join them with M3 bolts through the seam "
             "or epoxy.", "",
             "| Part | Material | Size X x Y x Z | Solid volume cm3 | "
             "256 bed | 220 bed | Note |",
             "|---|---|---|---|---|---|---|"]
    for name, mat, x, y, z, vol, f, f2, note in rows:
        lines.append("| %s | %s | %.0f x %.0f x %.0f | %.1f | %s | %s | %s |"
                     % (name, mat, x, y, z, vol, "yes" if f else "**no**",
                        "yes" if f2 else "split", note))
        tot[mat] = tot.get(mat, 0) + vol
    lines += ["", "Solid volume by material (slicer infill brings the real "
              "figure down to roughly 35-45 % of this for PETG):", ""]
    for m, v in tot.items():
        dens = 1.27 if m == "PETG" else 1.21
        lines.append("- %s: %.0f cm3 solid  (~%.0f g at 100 %%, ~%.0f g "
                     "at typical settings)" % (m, v, v * dens,
                                               v * dens * (0.4 if m == "PETG"
                                                           else 1.0)))
    lines += ["", "Not printed - buy: 4 x MG996R (base, shoulder, wrist, "
              "gripper) + 1 x DS3218MG 270 deg (elbow), metal horns, "
              "1 x MG90S (cage lid), 2 mm clear acrylic for the cage windows, PCA9685 servo driver, "
              "6 V / 10 A buck for the arm, 25 x 24 mm camera for the gripper, "
              "M3 hardware, and every electronic "
              "part in `03_docs/EQUIPMENT_LIST.md`."]
    with open(os.path.join(PDIR, "PRINT_LIST.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("  wrote %s" % os.path.join(PDIR, "PRINT_LIST.md"))
    print("  %d STL files, watertight check: %s"
          % (len(rows), "all pass" if not MESH_BAD
             else "FAILED " + ", ".join(MESH_BAD)))
    return out


out_doc = main()
try:
    import FreeCADGui as Gui
    if Gui.ActiveDocument is not None:
        for o in out_doc.Objects:
            if o.ViewObject:
                o.ViewObject.Visibility = True
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
        Gui.updateGui()
        img = "D:/robo_fest/02_images/%s/print_set_iso.png" % VERSION
        Gui.ActiveDocument.ActiveView.saveImage(img, 2000, 1500, "White")
        print("  saved %s" % img)
        out_doc.save()
except Exception as e:
    print("  (no GUI: %s)" % e)
