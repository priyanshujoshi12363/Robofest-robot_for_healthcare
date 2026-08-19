"""svg2png.py — rasterise SVG drawing sheets to PNG using FreeCAD's bundled Qt.

Sent to the running FreeCAD session via the command bridge. Set SRC to a folder
of .svg files; each is written alongside as .png at the given DPI.
"""
import glob
import os

from PySide import QtCore, QtGui
try:
    from PySide import QtSvg
except ImportError:
    from PySide2 import QtSvg

SRC = r"D:\robo_fest\02_images\drawings"
DPI = 160.0


def convert(path, dpi=DPI):
    r = QtSvg.QSvgRenderer(path)
    if not r.isValid():
        print("   !! invalid svg: %s" % os.path.basename(path))
        return None
    ds = r.defaultSize()          # in px, from the svg width/height (mm -> px at 90dpi)
    vb = r.viewBoxF()
    # viewBox is in mm for these sheets; scale mm -> px at the requested dpi
    w = int(round(vb.width() / 25.4 * dpi))
    h = int(round(vb.height() / 25.4 * dpi))
    img = QtGui.QImage(w, h, QtGui.QImage.Format_ARGB32)
    img.fill(QtGui.QColor("white"))
    p = QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.Antialiasing, True)
    p.setRenderHint(QtGui.QPainter.TextAntialiasing, True)
    r.render(p)
    p.end()
    out = os.path.splitext(path)[0] + ".png"
    img.save(out, "PNG")
    print("   %-38s %5d x %5d px" % (os.path.basename(out), w, h))
    return out


files = sorted(glob.glob(os.path.join(SRC, "*.svg")))
print("rasterising %d sheet(s) at %d dpi" % (len(files), DPI))
for f in files:
    convert(f)
print("done")
