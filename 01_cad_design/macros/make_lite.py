"""Light viewing file: only the outer printed parts, slope + arm base, storage.

Run in the GUI: freecad.exe make_lite.py  -> RobofestHealthcareBot_v12_LITE.FCStd
No cables, electronics or wheels, so it opens and rotates fast.
"""
import FreeCAD as App
import FreeCADGui as Gui

SRC = "D:/robo_fest/01_cad_design/RobofestHealthcareBot_v12_FULL.FCStd"
DST = "D:/robo_fest/01_cad_design/RobofestHealthcareBot_v12_LITE.FCStd"
IMG = "D:/robo_fest/02_images/v12/v12_LITE_iso.png"

GROUPS = {
    "Body": ["ChassisBand", "BodyShell", "TopCap", "SidePanel", "Lidar_Riser"],
    "Slope_ArmBase": ["Slope_Panel", "Arm_SlopeSocket", "Arm_ThrustRing",
                      "Arm_Turntable"],
    "Storage_Bay": ["BayFloor", "BayCeiling", "BayBackWall", "BayBackStop",
                    "BayRailL", "BayRailR", "BayLip", "BayDoor_Frame",
                    "BayDoor_Window", "BayDoor_Seal", "Door_Knuckles",
                    "Door_Sill", "Door_AxlePin", "Door_Servo"],
    "Arm_Printed": ["Arm_ShoulderBracket", "Arm_UpperArm", "Arm_Forearm",
                    "Arm_GripperFrame", "Arm_GripperJaws", "Arm_GripperPads"],
}

src = App.openDocument(SRC)
for d in list(App.listDocuments().values()):
    if d.FileName.replace("\\", "/") == DST:
        App.closeDocument(d.Name)
lite = App.newDocument("RobofestHealthcareBot_v12_LITE")
for gname, labels in GROUPS.items():
    g = lite.addObject("App::DocumentObjectGroup", gname)
    for lab in labels:
        o = next((k for k in src.Objects if k.Label == lab), None)
        if o is None:
            print("missing", lab)
            continue
        n = lite.addObject("Part::Feature", lab)
        n.Shape = o.Shape.copy()
        g.addObject(n)
        sv, nv = o.ViewObject, n.ViewObject
        nv.ShapeColor = sv.ShapeColor
        nv.Transparency = sv.Transparency
        nv.LineColor = sv.LineColor
        nv.Deviation = 0.5          # coarser tessellation -> smoother viewport
lite.recompute()
lite.saveAs(DST)
App.closeDocument(src.Name)
v = Gui.getDocument(lite.Name).activeView()
v.viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
v.saveImage(IMG, 1600, 1200, "White")
print("LITE saved", len(lite.Objects))
