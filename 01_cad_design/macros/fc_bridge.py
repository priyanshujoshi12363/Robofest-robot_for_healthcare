"""fc_bridge.py — live control bridge for a running FreeCAD GUI session.

Launch:
    E:\\free\\bin\\freecad.exe "D:\\robo_fest\\01_cad_design\\macros\\fc_bridge.py"

It opens the healthcare bot document, then polls BRIDGE_DIR for request files
(``req_<id>.py``) on a Qt timer in the **main GUI thread** — so anything the
request does to the document or the 3D view is safe. Each request's stdout,
stderr and traceback are written to ``res_<id>.txt``, and the request file is
deleted. A ``STOP`` file shuts the bridge down.

Everything a request needs is already in scope: ``App``, ``Gui``, ``doc``,
``view``, plus ``bbox()``, ``shot()`` and ``fit()`` helpers.
"""

import os
import io
import sys
import glob
import traceback

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore

DOC_PATH = r"D:\robo_fest\01_cad_design\RobofestHealthcareBot_fixed.FCStd"
SHOT_DIR = r"D:\robo_fest\02_images\cad_views"
BRIDGE_DIR = (r"C:\Users\Asus\AppData\Local\Temp\claude\D--robo-fest"
              r"\d6a0c4e0-6b85-40a4-b03f-9e511f00b1fd\scratchpad\fc_bridge")
LIMIT = 300.0  # mm — Robofest static bounding cube

doc = None
view = None
_timer = None


# --- helpers made available to every request --------------------------------

def solids():
    return [o for o in doc.Objects
            if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()]


def bbox(objs=None):
    """Overall bounding box as (xmin, ymin, zmin, xmax, ymax, zmax)."""
    bbs = [o.Shape.BoundBox for o in (objs if objs is not None else solids())]
    return (min(b.XMin for b in bbs), min(b.YMin for b in bbs), min(b.ZMin for b in bbs),
            max(b.XMax for b in bbs), max(b.YMax for b in bbs), max(b.ZMax for b in bbs))


def report():
    lo_hi = bbox()
    n = len(solids())
    print("=" * 64)
    print("  %s  (%d solids)" % (os.path.basename(DOC_PATH), n))
    print("=" * 64)
    for i, axis in enumerate(("X (width) ", "Y (length)", "Z (height)")):
        size = lo_hi[i + 3] - lo_hi[i]
        print("  %s %8.2f .. %8.2f   size %7.2f   margin %6.2f   %s"
              % (axis, lo_hi[i], lo_hi[i + 3], size, LIMIT - size,
                 "OK" if size <= LIMIT else "*** OVER 300 ***"))
    print("=" * 64)


def fit():
    Gui.SendMsgToActiveView("ViewFit")
    Gui.updateGui()


def shot(name, orientation=None, w=1400, h=1400, background="White"):
    """Save a PNG of the 3D view. `orientation` is e.g. 'Front', 'Top', 'Axonometric'."""
    if orientation:
        getattr(view, "view" + orientation)()
    fit()
    if not os.path.isdir(SHOT_DIR):
        os.makedirs(SHOT_DIR)
    path = os.path.join(SHOT_DIR, name if name.endswith(".png") else name + ".png")
    view.saveImage(path, w, h, background)
    print("saved %s" % path)
    return path


def shot_set(prefix):
    """Save the standard 7-view set."""
    out = []
    for tag, orient in (("iso", "Axonometric"), ("front", "Front"), ("rear", "Rear"),
                        ("left", "Left"), ("right", "Right"),
                        ("top", "Top"), ("bottom", "Bottom")):
        out.append(shot("%s_%s" % (prefix, tag), orient))
    view.viewAxonometric()
    fit()
    return out


# --- request pump -----------------------------------------------------------

def _pump():
    if os.path.exists(os.path.join(BRIDGE_DIR, "STOP")):
        _timer.stop()
        print("[bridge] stopped")
        return

    for req in sorted(glob.glob(os.path.join(BRIDGE_DIR, "req_*.py"))):
        rid = os.path.basename(req)[4:-3]
        res = os.path.join(BRIDGE_DIR, "res_%s.txt" % rid)
        buf = io.StringIO()
        old_out, old_err = sys.stdout, sys.stderr
        try:
            with open(req, "r", encoding="utf-8") as fh:
                code = fh.read()
            os.remove(req)
            sys.stdout = sys.stderr = buf
            exec(compile(code, "req_%s" % rid, "exec"), globals())
        except Exception:
            traceback.print_exc(file=buf)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        text = buf.getvalue()
        with open(res, "w", encoding="utf-8") as fh:
            fh.write(text if text.strip() else "(no output)\n")
        print("[bridge] ran %s" % rid)


def _boot():
    global doc, view, _timer
    if not os.path.isdir(BRIDGE_DIR):
        os.makedirs(BRIDGE_DIR)
    for stale in glob.glob(os.path.join(BRIDGE_DIR, "*")):
        os.remove(stale)

    doc = App.openDocument(DOC_PATH)
    App.setActiveDocument(doc.Name)
    doc.recompute()
    view = Gui.activeDocument().activeView()
    view.setAnimationEnabled(False)
    view.viewAxonometric()
    fit()
    report()

    _timer = QtCore.QTimer()
    _timer.timeout.connect(_pump)
    _timer.start(300)
    with open(os.path.join(BRIDGE_DIR, "READY"), "w") as fh:
        fh.write(doc.Name)
    print("[bridge] listening in %s" % BRIDGE_DIR)


QtCore.QTimer.singleShot(3000, _boot)
