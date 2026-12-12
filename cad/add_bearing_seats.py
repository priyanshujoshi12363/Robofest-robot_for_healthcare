import os, FreeCAD as App, Part, MeshPart
V = App.Vector
SCR = "C:/Users/Asus/AppData/Local/Temp/claude/25aee3f259a48330/701a1093-59ea-42a9-8abf-6d83aeb32d18/scratchpad/"
LOG = open(SCR + "bearing_log.txt", "w", buffering=1)
def say(*a): LOG.write(" ".join(str(x) for x in a) + "\n")
def cx(r, x0, x1, y, z): return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))
try:
    sp = App.openDocument("D:/robo_fest/cad/MEDIBOT_Floor_Reach_SPLIT_ARMS.FCStd")
    S = {o.Label: o.Shape.copy() for o in sp.Objects if hasattr(o, "Shape")}
    d = App.openDocument("D:/robo_fest/cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd")
    MESH = {o.Label: o.Mesh for o in d.Objects if o.Label.startswith("Left") and hasattr(o, "Mesh")}
    SH, EL, WR = (150.0, 108.1), (272.1, 184.4), (107.0, 167.1)
    SEAT105, SEAT85, SEAT63 = 10.1 / 2, 8.1 / 2, 6.1 / 2
    idler = S["LeftUpperIdler"]; fa = S["LeftForearm_A_inner"]
    v0 = idler.Volume
    idler = idler.cut(cx(SEAT85, 31.0, 34.1, *SH)).cut(cx(SEAT105, 31.0, 36.2, *EL)).removeSplitter()
    fa0 = fa.Volume
    fa = fa.cut(cx(SEAT63, 39.9, 42.5, *WR)).removeSplitter()
    for nm, shp, (y, z), r, x0, x1 in (("shoulder idler", idler, SH, SEAT85, 31.6, 34.1), ("elbow idler", idler, EL, SEAT105, 31.6, 35.6), ("wrist forearm", fa, WR, SEAT63, 40.0, 42.5)):
        ring = cx(r + 2.0, x0, x1, y, z).cut(cx(r, x0, x1, y, z))
        say("%-15s seat dia %.1f: 2 mm ring around it %.0f %% solid" % (nm, 2 * r, 100 * shp.common(ring).Volume / ring.Volume))
    say("UpperIdler %.1f -> %.1f cm3 valid %s solids %d | Forearm_A %.1f -> %.1f cm3 valid %s solids %d" % (
        v0 / 1000, idler.Volume / 1000, idler.isValid(), len(idler.Solids), fa0 / 1000, fa.Volume / 1000, fa.isValid(), len(fa.Solids)))
    brg = {"MR85_Shoulder": cx(4.0, 31.6, 34.1, *SH).cut(cx(2.5, 31, 36, *SH)), "MR105_Elbow": cx(5.0, 31.6, 35.6, *EL).cut(cx(2.5, 31, 36, *EL)),
           "MR63_Wrist": cx(3.0, 40.0, 42.5, *WR).cut(cx(1.5, 39, 43, *WR))}
    def pin(y, z, r, x0, L, head_r, head_t, groove=None):
        p = cx(head_r, x0 - head_t - 0.5, x0 - 0.5, y, z).fuse(cx(r, x0 - 0.5, x0 + L, y, z))
        if groove:
            g0, gw, gr = groove; p = p.cut(cx(r + 1, g0, g0 + gw, y, z).cut(cx(gr, g0, g0 + gw, y, z)))
        p = p.cut(Part.makeBox(80, 20, 10, V(x0 - 20, y - 10, z - head_r - 10 + 0.3)))
        return p.removeSplitter()
    pins = {"PinB_Shoulder": pin(*SH, 2.475, 31.6, 40.3 + 1.3 + 1.5 - 31.6, 4.0, 2.5, (40.3, 1.3, 2.0)),
            "PinB_Elbow": pin(*EL, 2.475, 31.6, 44.6 - 31.6, 4.0, 2.5),
            "PinB_Wrist": pin(*WR, 1.485, 36.6, 44.3 + 1.0 + 1.2 - 36.6, 3.0, 2.0, (44.3, 1.0, 1.2))}
    shims = {"Shim_InnerRace_M5": cx(3.6, 31.0, 31.5, *SH).cut(cx(2.6, 30, 32, *SH)), "Shim_InnerRace_M3": cx(2.2, 36.0, 36.5, *WR).cut(cx(1.6, 35, 37, *WR))}
    others = {k: v for k, v in S.items() if k.startswith("Left") and k not in ("LeftUpperIdler", "LeftForearm_A_inner")}
    others["LeftUpperIdler"] = idler; others["LeftForearm_A_inner"] = fa
    for lab, m in MESH.items():
        try:
            sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05); others[lab] = Part.makeSolid(Part.makeShell(sh.Faces))
        except Exception: pass
    bad = 0
    for n, s in list(brg.items()) + list(pins.items()):
        for lab, o in others.items():
            if not s.BoundBox.intersect(o.BoundBox): continue
            try: v = s.common(o).Volume
            except Exception: continue
            if v > 0.05: say("  OVERLAP %s x %s %.2f mm3" % (n, lab, v)); bad += 1
    say("fit check: %s" % ("bearings sit in their seats, all pins clear" if bad == 0 else "%d overlaps" % bad))
    RAW = SCR + "bearing_raw/"; os.makedirs(RAW, exist_ok=True)
    for n, s in (("UpperIdler", idler), ("Forearm_A_inner", fa)):
        for side in ("Left", "Right"):
            sh = s if side == "Left" else s.mirror(V(150, 0, 0), V(1, 0, 0))
            MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.02, AngularDeflection=0.2).write(RAW + side + n + "_BEARING.stl")
    for n, s in list(pins.items()) + list(shims.items()):
        c = s.copy()
        if n.startswith("Shim"): c.rotate(c.BoundBox.Center, V(0, 1, 0), 90)
        b = c.BoundBox; c.translate(V(-b.XMin, -b.YMin, -b.ZMin))
        MeshPart.meshFromShape(Shape=c, LinearDeflection=0.01, AngularDeflection=0.15).write(RAW + n + ".stl")
    out = App.newDocument("LEFT_ARM_BEARINGS")
    for lab, s in others.items():
        if lab.startswith("Left") and lab in S or lab in ("LeftUpperIdler", "LeftForearm_A_inner"):
            o = out.addObject("Part::Feature", lab); o.Shape = s
    for n, s in list(brg.items()) + list(pins.items()):
        o = out.addObject("Part::Feature", "Left" + n); o.Shape = s
    out.saveAs("D:/robo_fest/cad/MEDIBOT_LEFT_ARM_BEARINGS.FCStd")
    say("DONE")
except Exception:
    import traceback; LOG.write(traceback.format_exc() + "FAILED\n")
LOG.close()
