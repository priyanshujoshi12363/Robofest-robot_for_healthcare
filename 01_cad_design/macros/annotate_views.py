"""annotate_views.py - render views and export accurate 2D callout anchors.

For each view it saves a PNG and a JSON of normalised screen coordinates for
every component of interest, so leader lines can be drawn exactly on the part
rather than guessed.  Screen origin from getPointOnScreen is bottom-left, so
the y value is flipped here into top-left image convention.
"""
import json
import os
import FreeCAD as App
import FreeCADGui as Gui

OUT = r"D:\robo_fest\02_images\system"
if not os.path.isdir(OUT):
    os.makedirs(OUT)

SHELL = ("BodyShell", "TopCap", "ChassisBand", "SidePanel", "CamStripe",
         "BayLip", "LEDStripL", "LEDStripR")
DOOR = ("BayDoor_Frame", "BayDoor_Window", "BayDoor_Handle", "BayDoor_Seal")
WHEELS = ("Wheel_WFL", "Wheel_WFR", "Wheel_WRL", "Wheel_WRR")

# BOM number -> (cad label, short name)
BOM = {
    1:  ("RaspberryPi5",         "Raspberry Pi 5 8GB"),
    2:  ("ESP32P4_DevKit",       "ESP32-P4 DevKit"),
    3:  ("LidarBody",            "360 deg LiDAR"),
    4:  ("CamBarrel",            "Front camera"),
    5:  ("BayCamera",            "Bay camera"),
    6:  ("DownSensorL",          "Downward camera"),
    7:  ("Ultrasonic_FL",        "Ultrasonic x4"),
    8:  ("IMU_9DOF",             "IMU 9-DOF"),
    9:  ("Encoder_FL",           "Wheel encoder x4"),
    10: ("IRArray_Line",         "IR line array"),
    11: ("MicArray_4ch",         "4-mic array"),
    12: ("Speaker_40mm",         "Speaker"),
    13: ("AudioAmp",             "Audio amplifier"),
    14: ("LoadCell_Bar",         "Load cell"),
    15: ("HX711_ADC",            "HX711 ADC"),
    16: ("DoorSwitch_Limit",     "Door limit switch"),
    17: ("DoorLock_Servo",       "Door lock servo"),
    18: ("BayLight",             "Bay LED strips"),
    19: ("Motor_FL",             "Gear motor x4"),
    20: ("MotorDriver_Front",    "Motor driver x2"),
    23: ("BatteryPack_4S",       "4S Li-ion pack"),
    24: ("BMS_4S_20A",           "BMS 4S"),
    25: ("Buck_5V1_Pi",          "Buck 5.1V - Pi"),
    26: ("Buck_6V_Servo",        "Buck 6V - servo"),
    27: ("Reg_3V3_Logic",        "3V3 logic reg"),
    28: ("PowerDistBoard",       "Power dist board"),
    29: ("MainFuse_Holder",      "Main fuse"),
    31: ("MainSwitch",           "Main switch"),
    32: ("EStop_Mushroom",       "Emergency stop"),
    33: ("CurrentSensor_INA219", "Current sensor"),
    34: ("VoltageMonitor",       "Voltage monitor"),
    35: ("ChargePort",           "Charge port"),
    36: ("LEDStripL",            "Status LED strip"),
    37: ("CoolingFan_L",         "Cooling fan x2"),
    38: ("TempSensor_Batt",      "Temp sensor"),
    40: ("Harness_Power_Main",   "Power harness"),
    41: ("TerminalBlock",        "Terminal blocks"),
    42: ("USBHub_Powered",       "Powered USB hub"),
}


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


def all_visible():
    for o in doc.Objects:
        if o.ViewObject:
            o.ViewObject.Visibility = True
            o.ViewObject.Transparency = 0


def cam(pos, look=(150, 150, 130), up=(0, 0, 1)):
    c = view.getCameraNode()
    p = App.Vector(*pos)
    d = App.Vector(*look) - p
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
    q = App.Rotation(m).Q
    c.orientation.setValue(q[0], q[1], q[2], q[3])
    c.position.setValue(p.x, p.y, p.z)
    Gui.updateGui()


def capture(name, wanted, scale=2):
    """Save PNG at the widget aspect and dump normalised anchors."""
    Gui.SendMsgToActiveView("ViewFit")
    Gui.updateGui()
    vw, vh = view.getSize()
    W, H = int(vw * scale), int(vh * scale)
    png = os.path.join(OUT, name + ".png")
    view.saveImage(png, W, H, "White")

    anchors = {}
    for num in wanted:
        lbl, short = BOM[num]
        o = O(lbl)
        if o is None:
            continue
        c = o.Shape.BoundBox.Center
        try:
            sx, sy = view.getPointOnScreen(c)
        except Exception:
            continue
        nx = float(sx) / vw
        ny = 1.0 - (float(sy) / vh)          # flip to top-left origin
        if not (-0.05 <= nx <= 1.05 and -0.05 <= ny <= 1.05):
            continue
        anchors[num] = {"x": round(nx, 5), "y": round(ny, 5), "name": short,
                        "label": lbl}
    with open(os.path.join(OUT, name + ".json"), "w") as fh:
        json.dump({"image": os.path.basename(png), "w": W, "h": H,
                   "anchors": anchors}, fh, indent=1)
    print("  %-22s %4d x %4d px   %2d anchors" % (name, W, H, len(anchors)))
    return anchors


view.setAnimationEnabled(False)
print("=" * 66)
print("  ANNOTATED VIEW CAPTURE")
print("=" * 66)

# --- A: internals, three-quarter -------------------------------------------
all_visible()
vis(SHELL + DOOR + WHEELS + ("BayCeiling", "MountPlate_Compute"), False)
cam((620, -500, 450))
capture("ann_internals_iso",
        [1, 2, 3, 8, 11, 12, 13, 20, 23, 24, 25, 26, 28, 29, 33, 37, 42])

# --- B: internals, plan ----------------------------------------------------
all_visible()
vis(SHELL + DOOR + WHEELS + ("BayCeiling", "MountPlate_Compute"), False)
cam((150, 150, 900), (150, 150, 130), (0, 1, 0))
capture("ann_internals_top",
        [1, 2, 8, 11, 12, 13, 20, 23, 24, 25, 26, 27, 28, 29, 33, 34, 37, 41, 42])

# --- C: cutaway on the centreline -----------------------------------------
import Part
all_visible()
half = Part.makeBox(400, 400, 400, App.Vector(150, -60, -20))
keep = {}
for o in list(doc.Objects):
    if not (hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()):
        continue
    if o.Shape.BoundBox.XMax <= 150.5:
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
capture("ann_cutaway", [1, 2, 3, 4, 5, 14, 18, 23, 28, 36])
for n, s in keep.items():
    doc.getObject(n).Shape = s
doc.recompute()

# --- D: medicine bay, door open -------------------------------------------
all_visible()
hinge = App.Vector(220, 24, 118)
for l in DOOR + ("BayDoor_Hinges",):
    o = O(l)
    if o:
        o.Placement.rotate(hinge, App.Vector(0, 0, 1), -115)
doc.recompute()
cam((470, -520, 300), (150, 85, 118))
capture("ann_bay", [5, 14, 15, 16, 17, 18])
for l in DOOR + ("BayDoor_Hinges",):
    o = O(l)
    if o:
        o.Placement.rotate(hinge, App.Vector(0, 0, 1), 115)
doc.recompute()

# --- E: rear service panel -------------------------------------------------
all_visible()
cam((320, 690, 320), (150, 250, 165))
capture("ann_rear", [31, 32, 35, 37])

# --- F: external sensing ---------------------------------------------------
all_visible()
cam((560, -560, 260), (150, 130, 110))
capture("ann_external", [3, 4, 6, 7, 9, 10, 36])

all_visible()
cam((640, -520, 470))
Gui.SendMsgToActiveView("ViewFit")
print("\ndone")
