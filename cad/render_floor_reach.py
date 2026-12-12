import os, FreeCAD as App, FreeCADGui as Gui
OUT = "D:/robo_fest/cad/images/"
LOG = open("C:/Users/Asus/AppData/Local/Temp/claude/25aee3f259a48330/701a1093-59ea-42a9-8abf-6d83aeb32d18/scratchpad/render_fr_log.txt", "w", buffering=1)
try:
    for n in list(App.listDocuments()): App.closeDocument(n)
    d = App.openDocument("D:/robo_fest/cad/MEDIBOT_Floor_Reach.FCStd")
    COL = {"Tower": (0.95, 0.95, 0.96), "BasePlate": (0.22, 0.22, 0.25), "ArmBase": (0.85, 0.12, 0.1), "YawShoulder": (0.85, 0.12, 0.1),
           "UpperHorn": (0.72, 0.74, 0.78), "UpperIdler": (0.72, 0.74, 0.78), "UpperSpacer": (0.72, 0.74, 0.78), "Forearm": (0.85, 0.12, 0.1),
           "VThumbPalm": (0.95, 0.8, 0.1), "CableFinger": (0.95, 0.8, 0.1), "CableDrum": (0.6, 0.6, 0.62), "MotorCap": (0.12, 0.45, 0.85),
           "Shelf": (0.75, 0.6, 0.4), "TopPlate": (0.12, 0.45, 0.85)}
    labs = []
    for o in d.Objects:
        if getattr(o, "ViewObject", None) and hasattr(o, "Shape"):
            o.ViewObject.Visibility = True; labs.append(o.Label)
            for k, c in COL.items():
                if k in o.Label: o.ViewObject.ShapeColor = c
    LOG.write("objects: %s\n" % labs)
    v = Gui.getDocument(d.Name).activeView()
    try: Gui.runCommand("Std_DrawStyle", 0)
    except Exception: pass
    for nm, w in (("design_iso", "Isometric"), ("design_front", "Front"), ("design_right", "Right"), ("design_top", "Top"), ("design_rear", "Rear")):
        getattr(v, "view" + w)(); Gui.updateGui(); v.fitAll(); Gui.updateGui(); v.saveImage(OUT + nm + ".png", 1800, 1350, "White")
    v.viewAxonometric() if hasattr(v, "viewAxonometric") else None
    v.viewIsometric(); v.fitAll(); LOG.write("DONE\n")
except Exception:
    import traceback; LOG.write(traceback.format_exc() + "FAILED\n")
LOG.close()
