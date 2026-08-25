"""extract_2d.py - project the fitted assembly to true 2D outlines for drawing.

Deliberately avoids hidden-line removal on the whole 152-solid compound; that
pass is what crashed FreeCAD on the first attempt. Everything here is projected
per component, which is cheap and gives outlines that can be dimensioned and
ballooned individually.
"""
import json
import os
import Part
import TechDraw
import FreeCAD as App

OUT = (r"C:\Users\Asus\AppData\Local\Temp\claude\D--robo-fest"
       r"\d6a0c4e0-6b85-40a4-b03f-9e511f00b1fd\scratchpad\draw2d")
if not os.path.isdir(OUT):
    os.makedirs(OUT)

VIEWS = {
    "front": (App.Vector(0, -1, 0), lambda p: (p.y, -p.x)),   # u=X v=Z
    "top":   (App.Vector(0, 0, -1), lambda p: (-p.x, p.y)),   # u=X v=Y
    "side":  (App.Vector(-1, 0, 0), lambda p: (-p.y, -p.x)),  # u=Y v=Z
}
VIS = (0, 1, 3)

# Z bands after the 30 mm drop that came with the 60 mm mecanum wheels
DECKS = [
    ("deck0_power",   46.0,  98.0, "DECK 0  -  battery and cell management"),
    ("deck1_dist",    98.0, 131.0, "DECK 1  -  drive and power distribution"),
    ("deck2_compute", 131.0, 184.0, "DECK 2  -  compute, audio and sensing"),
]

STRUCT = ("BodyShell", "TopCap", "ChassisBand", "SidePanel", "CamStripe",
          "BayLip", "LEDStripL", "LEDStripR")
BAYKEY = ("Bay", "Door", "LoadCell", "HX711")
SKIPKEY = ("Wheel_", "Shock_", "Harness", "Standoffs", "MountPlate",
           "Battery_Strap", "Battery_Wrap", "_Term", "_Cans", "_Disc",
           "Grille", "_Rotor", "Bracket", "_Ports", "_GPIO", "_SoC",
           "_Header", "_Shield", "_USBC", "_Coil", "_Terminals", "_Capsules",
           "_Cone", "_Chip", "_Gauge", "_Mounts", "_Lever", "_Horn", "_Bolt",
           "Emitters", "_Cap", "_Seal", "_Handle", "_Hinges", "_Window")


def get(label):
    """The bridge does not export this helper, so define it locally."""
    o = doc.getObject(label)
    if o is None:
        o = next((k for k in doc.Objects if k.Label == label), None)
    return o


def polylines(group, remap, defl):
    out = []
    if group is None:
        return out
    for e in group.Edges:
        try:
            pts = e.discretize(Deflection=defl)
        except Exception:
            continue
        if len(pts) >= 2:
            out.append([[round(c, 2) for c in remap(p)] for p in pts])
    return out


def project(shape, d, remap, defl=0.35):
    try:
        res = TechDraw.projectEx(shape, d)
    except Exception as e:
        return []
    out = []
    for i in VIS:
        if i < len(res):
            out.extend(polylines(res[i], remap, defl))
    return out


print("=" * 62)
print("  2D EXTRACTION  (per-component, no whole-assembly HLR)")
print("=" * 62)

# ---------------------------------------- 1. structural outlines, all views
struct = {}
for vname, (d, remap) in VIEWS.items():
    struct[vname] = {}
    for lbl in STRUCT:
        o = get(lbl)
        if o is None:
            continue
        p = project(o.Shape, d, remap, 0.3)
        if p:
            struct[vname][lbl] = p
    print("  structure %-6s %d parts" % (vname, len(struct[vname])))

# wheels are wanted in outline for the GA view only
wh = {}
for vname, (d, remap) in VIEWS.items():
    o = get("Wheel_WFL")
    if o:
        wh[vname] = project(o.Shape, d, remap, 0.6)
with open(os.path.join(OUT, "structure.json"), "w") as fh:
    json.dump({"struct": struct, "wheel": wh}, fh)

b = Part.makeCompound([o.Shape for o in solids()]).BoundBox
with open(os.path.join(OUT, "bbox.json"), "w") as fh:
    json.dump({"x": [b.XMin, b.XMax], "y": [b.YMin, b.YMax],
               "z": [b.ZMin, b.ZMax]}, fh)
print("  envelope %.1f x %.1f x %.1f" % (b.XLength, b.YLength, b.ZLength))

# --------------------------------------------------------- 2. deck plans
print()
d, remap = VIEWS["top"]
for key, z0, z1, title in DECKS:
    parts = {}
    for o in solids():
        L = o.Label
        if any(k in L for k in BAYKEY) or any(k in L for k in SKIPKEY):
            continue
        if L in STRUCT or L.startswith("Motor_") or L.startswith("Lidar"):
            continue
        bb = o.Shape.BoundBox
        if not (z0 <= bb.Center.z < z1):
            continue
        p = project(o.Shape, d, remap, 0.5)
        if not p:
            continue
        parts[L] = {"poly": p, "cx": round(bb.Center.x, 1),
                    "cy": round(bb.Center.y, 1),
                    "w": round(bb.XLength, 1), "d": round(bb.YLength, 1),
                    "h": round(bb.ZLength, 1),
                    "z": [round(bb.ZMin, 1), round(bb.ZMax, 1)]}
    with open(os.path.join(OUT, key + ".json"), "w") as fh:
        json.dump({"title": title, "z0": z0, "z1": z1, "parts": parts}, fh)
    print("  %-14s Z %5.0f-%-5.0f  %2d parts" % (key, z0, z1, len(parts)))

# bay level, front elevation
d2, remap2 = VIEWS["front"]
bay = {}
for o in solids():
    L = o.Label
    if not any(k in L for k in BAYKEY):
        continue
    if any(k in L for k in ("_Seal", "_Handle", "_Hinges")):
        continue
    p = project(o.Shape, d2, remap2, 0.4)
    if p:
        bb = o.Shape.BoundBox
        bay[L] = {"poly": p, "cx": round(bb.Center.x, 1),
                  "cy": round(bb.Center.z, 1),
                  "w": round(bb.XLength, 1), "d": round(bb.YLength, 1),
                  "h": round(bb.ZLength, 1)}
with open(os.path.join(OUT, "bay_front.json"), "w") as fh:
    json.dump({"title": "MEDICINE BAY  -  front elevation", "parts": bay}, fh)
print("  bay_front      %2d parts" % len(bay))

print()
print("written to %s" % OUT)
