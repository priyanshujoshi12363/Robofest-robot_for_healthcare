import os, FreeCAD as App, Part, MeshPart
V = App.Vector
SCR = "C:/Users/Asus/AppData/Local/Temp/claude/25aee3f259a48330/701a1093-59ea-42a9-8abf-6d83aeb32d18/scratchpad/"
LOG = open(SCR + "split_log.txt", "w", buffering=1)
def say(*a): LOG.write(" ".join(str(x) for x in a) + "\n")
try:
    d = App.openDocument("D:/robo_fest/cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd")
    S = {o.Label: o.Shape.copy() for o in d.Objects if hasattr(o, "Shape")}
    RAW = SCR + "split_raw/"; os.makedirs(RAW, exist_ok=True)
    big = lambda: Part.makeBox(1000, 1000, 1000, V(-500, -500, -500))

    fa = S["LeftForearm"]; XC = 51.6
    A = fa.common(Part.makeBox(500, 1000, 1000, V(XC - 500, -500, -500))); B = fa.common(Part.makeBox(500, 1000, 1000, V(XC, -500, -500)))
    keep = []
    for lab in ("LeftWristMG90S", "LeftGripperMG90S", "LeftElbowMG996R", "LeftCamera"):
        o = d.getObject(lab) or [x for x in d.Objects if x.Label == lab][0]
        bb = o.Mesh.BoundBox if hasattr(o, "Mesh") else o.Shape.BoundBox
        keep.append(Part.makeBox(bb.XLength + 6, bb.YLength + 6, bb.ZLength + 6, V(bb.XMin - 3, bb.YMin - 3, bb.ZMin - 3)))
    keep.append(S["LeftCableDrum"].BoundBox and Part.makeBox(S["LeftCableDrum"].BoundBox.XLength + 6, S["LeftCableDrum"].BoundBox.YLength + 6, S["LeftCableDrum"].BoundBox.ZLength + 6,
                V(S["LeftCableDrum"].BoundBox.XMin - 3, S["LeftCableDrum"].BoundBox.YMin - 3, S["LeftCableDrum"].BoundBox.ZMin - 3)))
    KEEP = keep[0].multiFuse(keep[1:])
    fb = fa.BoundBox; cands = []
    for y in [fb.YMin + 10 + 4.0 * i for i in range(int((fb.YLength - 20) / 4.0))]:
        if abs(y - 107.0) < 16 or abs(y - 272.1) < 18: continue
        for z in [fb.ZMin + 5 + 2.0 * j for j in range(int((fb.ZLength - 10) / 2.0))]:
            boss = Part.makeCylinder(4.0, 68.0 - 51.0, V(51.0, y, z), V(1, 0, 0))
            inner = Part.makeCylinder(4.0, 66.5 - 52.5, V(52.5, y, z), V(1, 0, 0))
            if inner.common(fa).Volume > 1 or boss.common(KEEP).Volume > 0.5: continue
            ends = Part.makeCylinder(4.0, 3, V(48.5, y, z), V(1, 0, 0)).common(fa).Volume + Part.makeCylinder(4.0, 3, V(68.2, y, z), V(1, 0, 0)).common(fa).Volume
            if ends < 2 * 3.1416 * 16 * 3 * 0.95: continue
            cands.append((y, z))
    pick = []
    for y, z in sorted(cands, key=lambda c: -abs(c[1] - (fb.ZMin + fb.ZMax) / 2)):
        if all(abs(y - py) > 25 or abs(z - pz) > 20 for py, pz in pick): pick.append((y, z))
        if len(pick) == 3: break
    say("forearm bolt bosses (Y, Z):", [(round(y, 1), round(z, 1)) for y, z in pick])
    for y, z in pick:
        B = B.fuse(Part.makeCylinder(4.0, 68.2 - XC, V(XC, y, z), V(1, 0, 0)))
        h = Part.makeCylinder(1.7, 60, V(20, y, z), V(1, 0, 0)); A = A.cut(h); B = B.cut(h)
    A, B = A.removeSplitter(), B.removeSplitter()
    say("forearm A %.1f cm3 solids %d valid %s | B %.1f cm3 solids %d valid %s | original %.1f" % (
        A.Volume / 1000, len(A.Solids), A.isValid(), B.Volume / 1000, len(B.Solids), B.isValid(), fa.Volume / 1000))

    pa = S["LeftVThumbPalm"]
    pieces = {"Forearm_A_inner": A, "Forearm_B_outer": B}
    out = App.newDocument("SPLIT_ARMS")
    for n, s in pieces.items():
        for side in ("Left", "Right"):
            sh = s if side == "Left" else s.mirror(V(150, 0, 0), V(1, 0, 0))
            MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.03, AngularDeflection=0.3).write(RAW + side + n + ".stl")
            o = out.addObject("Part::Feature", side + n); o.Shape = sh
    for lab in S:
        if lab.endswith("Forearm"): continue
        if lab.startswith(("Left", "Right", "Tower", "BasePlate", "Hardware")):
            o = out.addObject("Part::Feature", lab); o.Shape = S[lab]
    out.saveAs("D:/robo_fest/cad/MEDIBOT_Floor_Reach_SPLIT_ARMS.FCStd")
    say("DONE")
except Exception:
    import traceback; LOG.write(traceback.format_exc() + "FAILED\n")
LOG.close()
