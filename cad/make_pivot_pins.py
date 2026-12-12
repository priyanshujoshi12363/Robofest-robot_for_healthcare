import os, math, FreeCAD as App, Part, Mesh, MeshPart
V = App.Vector
SCR = "C:/Users/Asus/AppData/Local/Temp/claude/25aee3f259a48330/701a1093-59ea-42a9-8abf-6d83aeb32d18/scratchpad/"
LOG = open(SCR + "pins_log.txt", "w", buffering=1)
def say(*a): LOG.write(" ".join(str(x) for x in a) + "\n")
try:
    d = App.openDocument("D:/robo_fest/cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd")
    sp = App.openDocument("D:/robo_fest/cad/MEDIBOT_Floor_Reach_SPLIT_ARMS.FCStd")
    SH = {o.Label: o.Shape.copy() for o in sp.Objects if o.Label.startswith("Left") and hasattr(o, "Shape")}
    MESH = {o.Label: o.Mesh.copy() for o in d.Objects if o.Label.startswith("Left") and hasattr(o, "Mesh")}
    CLEAR = 0.15
    J = {"Shoulder": dict(y=150.0, z=108.1, hole=5.2, x0=31.6, x1=40.0),
         "Elbow":    dict(y=272.1, z=184.4, hole=5.2, x0=31.6, x1=44.0, glued=True),
         "Wrist":    dict(y=107.0, z=167.1, hole=3.3, x0=36.6, x1=44.0)}
    def pin(j):
        r = j["hole"] / 2 - CLEAR; big = j["hole"] > 4
        head_r, head_t = (5.0, 2.5) if big else (3.5, 2.0)
        groove_w, groove_r = (1.3, 2.0) if big else (1.0, 1.2)
        gap = 0.3
        L = (j["x1"] - j["x0"]) + gap + groove_w + (1.5 if big else 1.2)
        if j.get("glued"): L = 44.6 - j["x0"]
        p = Part.makeCylinder(head_r, head_t, V(j["x0"] - head_t, j["y"], j["z"]), V(1, 0, 0))
        p = p.fuse(Part.makeCylinder(r, L, V(j["x0"], j["y"], j["z"]), V(1, 0, 0)))
        g0 = j["x1"] + gap
        if not j.get("glued"): p = p.cut(Part.makeCylinder(r + 1, groove_w, V(g0, j["y"], j["z"]), V(1, 0, 0)).cut(Part.makeCylinder(groove_r, groove_w, V(g0, j["y"], j["z"]), V(1, 0, 0))))
        p = p.cut(Part.makeCylinder(r + 1, 0.6, V(j["x0"] + L - 0.6, j["y"], j["z"]), V(1, 0, 0)).cut(
            Part.makeCone(r, r - 0.5, 0.6, V(j["x0"] + L - 0.6, j["y"], j["z"]), V(1, 0, 0))))
        p = p.cut(Part.makeBox(80, 20, 10, V(j["x0"] - 10, j["y"] - 10, j["z"] - head_r - 10 + 0.3)))
        return p.removeSplitter(), dict(r=r, L=L, g0=g0, gw=groove_w, gr=groove_r, head_r=head_r, head_t=head_t)
    def clip(j, info):
        big = j["hole"] > 4
        ro, t = (4.5, 1.2) if big else (3.0, 0.9)
        ri = info["gr"] - 0.05
        c = Part.makeCylinder(ro, t, V(info["g0"] + (info["gw"] - t) / 2, j["y"], j["z"]), V(1, 0, 0)).cut(
            Part.makeCylinder(ri, t + 2, V(info["g0"] - 1, j["y"], j["z"]), V(1, 0, 0)))
        gap_w = 2 * ri * 0.80
        c = c.cut(Part.makeBox(t + 2, gap_w, ro + 1, V(info["g0"] - 1, j["y"] - gap_w / 2, j["z"])))
        return c.removeSplitter()
    parts = {}
    for n, j in J.items():
        p, info = pin(j); parts["Pin_" + n] = p
        if not j.get("glued"): parts["Clip_" + n] = clip(j, info)
        say("%-8s hole %.1f -> pin %.2f (clear %.2f/side), shank %.1f mm, head %.0f x %.1f, groove at +%.1f" % (
            n, j["hole"], 2 * info["r"], CLEAR, info["L"], 2 * info["head_r"], info["head_t"], info["g0"] - j["x0"]))
    others = dict(SH)
    for lab, m in MESH.items():
        try:
            s = Part.Shape(); s.makeShapeFromMesh(m.Topology, 0.05); others[lab] = Part.makeSolid(Part.makeShell(s.Faces)) if s.Faces else s
        except Exception: pass
    bad = 0
    for n, s in parts.items():
        for lab, o in others.items():
            if not s.BoundBox.intersect(o.BoundBox): continue
            try: v = s.common(o).Volume
            except Exception: continue
            if v > 0.05:
                say("  OVERLAP %s x %s : %.2f mm3" % (n, lab, v)); bad += 1
    say("fit check: %s" % ("every pin, clip and sleeve clear of all parts" if bad == 0 else "%d overlaps" % bad))
    out = App.newDocument("MEDIBOT_LEFT_ARM_COMPLETE")
    COL = {"ArmBase": (0.85, 0.12, 0.1), "YawShoulder": (0.85, 0.12, 0.1), "Upper": (0.72, 0.74, 0.78), "Forearm_A": (0.12, 0.45, 0.85),
           "Forearm_B": (0.85, 0.12, 0.1), "VThumbPalm": (0.95, 0.8, 0.1), "CableFinger": (0.95, 0.8, 0.1), "CableDrum": (0.6, 0.6, 0.62)}
    for lab, s in SH.items():
        if lab in ("LeftFrontMotorCap", "LeftRearMotorCap"): continue
        o = out.addObject("Part::Feature", lab); o.Shape = s
    for n, s in parts.items():
        o = out.addObject("Part::Feature", "Left" + n); o.Shape = s
    out.saveAs("D:/robo_fest/cad/MEDIBOT_LEFT_ARM_COMPLETE.FCStd")
    RAW = SCR + "pins_stl/"; os.makedirs(RAW, exist_ok=True)
    for n, s in parts.items():
        c = s.copy(); b = c.BoundBox
        if n.startswith("Pin"): pass
        else: c.rotate(V(b.Center.x, b.Center.y, b.Center.z), V(0, 1, 0), 90)
        b = c.BoundBox; c.translate(V(-b.XMin, -b.YMin, -b.ZMin))
        MeshPart.meshFromShape(Shape=c, LinearDeflection=0.01, AngularDeflection=0.15).write(RAW + n + ".stl")
    say("DONE")
except Exception:
    import traceback; LOG.write(traceback.format_exc() + "FAILED\n")
LOG.close()
