"""render_system.py - presentation renders of the internal system.

Produces the set that replaces the line drawings:
    hero            shell on, three-quarter view
    ghost           shell made transparent, internals showing through
    internals       shell and cap hidden, systems exposed
    internals_top   plan view of the component layout
    internals_side  elevation showing the deck stack
    cutaway         longitudinal section on the centreline
    bay_open        medicine bay with the door swung open
    rear_panel      service panel detail
    exploded        vertical explode of the deck stack
"""
import os
import math
import Part
import FreeCAD as App
import FreeCADGui as Gui

OUT = r"D:\robo_fest\02_images\system"
if not os.path.isdir(OUT):
    os.makedirs(OUT)

W, H = 2000, 1500

SHELL = ("BodyShell", "TopCap", "ChassisBand", "SidePanel", "CamStripe",
         "BayLip", "LEDStripL", "LEDStripR")
DOOR = ("BayDoor_Frame", "BayDoor_Window", "BayDoor_Handle", "BayDoor_Seal")
WHEELS = ("Wheel_WFL", "Wheel_WFR", "Wheel_WRL", "Wheel_WRR")


def O(label):
    o = doc.getObject(label)
    if o is None:
        o = next((k for k in doc.Objects if k.Label == label), None)
    return o


def vis(labels, state):
    for l in labels:
        o = O(l)
        if o and o.ViewObject:
            o.ViewObject.Visibility = state


def trans(labels, t):
    for l in labels:
        o = O(l)
        if o and o.ViewObject:
            o.ViewObject.Transparency = t


def all_visible():
    for o in doc.Objects:
        if o.ViewObject:
            o.ViewObject.Visibility = True
            o.ViewObject.Transparency = 0


def smooth():
    """Tighter tessellation so cylinders and lofts render clean."""
    n = 0
    for o in doc.Objects:
        v = o.ViewObject
        if v is None:
            continue
        try:
            v.Deviation = 0.10
            v.AngularDeflection = 8.0
            n += 1
        except Exception:
            pass
    print("  tessellation tightened on %d objects" % n)


def cam(pos, look=(150, 150, 130), up=(0, 0, 1)):
    """Point the camera from `pos` at `look`."""
    import pivy.coin as coin
    c = view.getCameraNode()
    p = App.Vector(*pos)
    t = App.Vector(*look)
    d = (t - p)
    d.normalize()
    zc = -d
    uv = App.Vector(*up)
    xc = uv.cross(zc)
    if xc.Length < 1e-6:
        xc = App.Vector(1, 0, 0)
    xc.normalize()
    yc = zc.cross(xc)
    m = App.Matrix(xc.x, yc.x, zc.x, 0, xc.y, yc.y, zc.y, 0,
                   xc.z, yc.z, zc.z, 0, 0, 0, 0, 1)
    r = App.Rotation(m)
    q = r.Q
    c.orientation.setValue(q[0], q[1], q[2], q[3])
    c.position.setValue(p.x, p.y, p.z)
    Gui.updateGui()


def snap(name, fit_view=True):
    if fit_view:
        Gui.SendMsgToActiveView("ViewFit")
    Gui.updateGui()
    p = os.path.join(OUT, name + ".png")
    view.saveImage(p, W, H, "White")
    print("  saved %s" % name)
    return p


print("=" * 66)
print("  SYSTEM RENDERS")
print("=" * 66)
smooth()
view.setAnimationEnabled(False)

# ------------------------------------------------------------------ 1 hero
all_visible()
cam((640, -520, 470))
snap("01_hero")

# ----------------------------------------------------------------- 2 ghost
trans(SHELL, 82)
trans(DOOR, 88)
trans(WHEELS, 60)
cam((640, -520, 470))
snap("02_ghost")

# ------------------------------------------------------------- 3 internals
all_visible()
vis(SHELL + DOOR + WHEELS + ("BayCeiling",), False)
cam((620, -500, 450))
snap("03_internals_iso")

cam((150, 150, 900), (150, 150, 130), (0, 1, 0))
snap("04_internals_top")

cam((900, 150, 200), (150, 150, 130))
snap("05_internals_side")

cam((150, -820, 200), (150, 150, 140))
snap("06_internals_front")

# -------------------------------------------------------------- 7 cutaway
all_visible()
half = Part.makeBox(400, 400, 400, App.Vector(150, -60, -20))
keep = {}
for o in list(doc.Objects):
    if not (hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()):
        continue
    b = o.Shape.BoundBox
    if b.XMax <= 150.5:
        continue
    try:
        cut = o.Shape.cut(half)
    except Exception:
        continue
    if cut.Volume < 1.0:
        o.ViewObject.Visibility = False
        continue
    keep[o.Name] = o.Shape
    o.Shape = cut
doc.recompute()
cam((700, -560, 430))
snap("07_cutaway")
for n, s in keep.items():
    doc.getObject(n).Shape = s
doc.recompute()
all_visible()

# ------------------------------------------------------------- 8 bay open
all_visible()
hinge = App.Vector(220, 24, 118)
for l in DOOR + ("BayDoor_Hinges",):
    o = O(l)
    if o:
        o.Placement.rotate(hinge, App.Vector(0, 0, 1), -115)
doc.recompute()
cam((480, -540, 300), (150, 90, 118))
snap("08_bay_open", False)
for l in DOOR + ("BayDoor_Hinges",):
    o = O(l)
    if o:
        o.Placement.rotate(hinge, App.Vector(0, 0, 1), 115)
doc.recompute()

# ----------------------------------------------------------- 9 rear panel
all_visible()
cam((330, 700, 330), (150, 250, 165))
snap("09_rear_panel", False)

# ------------------------------------------------------------ 10 exploded
all_visible()
vis(WHEELS, False)
LIFT = [
    (("TopCap", "LidarBase", "LidarRing", "LidarBody", "MicArray_4ch",
      "MicArray_Capsules", "Speaker_40mm", "Speaker_Cone"), 260),
    (("MountPlate_Compute", "Standoffs_Pi", "RaspberryPi5", "Pi5_Ports",
      "Pi5_GPIO", "Pi5_SoC", "Pi5_ActiveCooler", "Pi5_CoolerFan", "Pi5_SSD",
      "Standoffs_ESP32", "ESP32P4_DevKit", "ESP32P4_Shield", "ESP32P4_USBC",
      "ESP32P4_Header", "USBHub_Powered", "USBHub_Ports", "IMU_9DOF",
      "IMU_Chip", "AudioAmp"), 170),
    (("MountPlate_Power", "MotorDriver_Front", "MotorDriver_Front_HS",
      "MotorDriver_Front_Term", "MotorDriver_Rear", "MotorDriver_Rear_HS",
      "MotorDriver_Rear_Term", "PowerDistBoard", "PDB_Terminals",
      "Buck_5V1_Pi", "Buck_5V1_Coil", "Buck_6V_Servo", "Buck_6V_Coil",
      "Reg_3V3_Logic", "CurrentSensor_INA219", "VoltageMonitor",
      "TerminalBlock", "MainFuse_Holder", "MainFuse_Cap"), 95),
    (("BodyShell",), 40),
    (DOOR + ("BayDoor_Hinges",)),
]
moved = []
for entry in LIFT:
    if not isinstance(entry, tuple) or len(entry) != 2:
        continue
    labels, dz = entry
    for l in labels:
        o = O(l)
        if o:
            o.Placement.Base = o.Placement.Base + App.Vector(0, 0, dz)
            moved.append((o.Name, dz))
for l in DOOR + ("BayDoor_Hinges",):
    o = O(l)
    if o:
        o.Placement.Base = o.Placement.Base + App.Vector(0, -150, 40)
        moved.append((o.Name, None))
doc.recompute()
cam((760, -640, 620), (150, 150, 250))
snap("10_exploded")
for name, dz in moved:
    o = doc.getObject(name)
    if dz is None:
        o.Placement.Base = o.Placement.Base + App.Vector(0, 150, -40)
    else:
        o.Placement.Base = o.Placement.Base + App.Vector(0, 0, -dz)
doc.recompute()

all_visible()
cam((640, -520, 470))
Gui.SendMsgToActiveView("ViewFit")
doc.save()
print()
print("done - %d renders in %s" % (10, OUT))
