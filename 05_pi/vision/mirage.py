import re

import cv2
import numpy as np

ARUCO_ROOMS = {i: str(100 + i) for i in range(50)}
COLOUR_ROOMS = {"red": "101", "green": "102", "blue": "103", "yellow": "104"}
HUE = {"red": ((0, 10), (170, 180)), "yellow": ((20, 35),), "green": ((40, 85),), "blue": ((95, 130),)}

_qr = cv2.QRCodeDetector()
_aruco = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), cv2.aruco.DetectorParameters())


def room_from_text(t):
    m = re.search(r"(\d{1,4})", t or "")
    return m.group(1) if m else None


def colour_band(crop, min_frac=0.12):
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    sat = (hsv[..., 1] > 110) & (hsv[..., 2] > 60)
    if sat.mean() < min_frac:
        return None
    h = hsv[..., 0][sat]
    best, frac = None, 0.0
    for name, ranges in HUE.items():
        f = sum(((h >= a) & (h <= b)).mean() for a, b in ranges)
        if f > frac:
            best, frac = name, f
    return best if frac > 0.5 else None


def read_label(crop):
    if crop is None or crop.size == 0:
        return {"room": None, "method": None, "text": ""}
    big = cv2.resize(crop, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC) if max(crop.shape[:2]) < 300 else crop
    txt, _, _ = _qr.detectAndDecode(big)
    if txt:
        return {"room": room_from_text(txt), "method": "QR", "text": txt}
    _, ids, _ = _aruco.detectMarkers(big)
    if ids is not None and len(ids):
        i = int(ids.flatten()[0])
        return {"room": ARUCO_ROOMS.get(i), "method": "ARUCO", "text": "id %d" % i}
    c = colour_band(crop)
    if c:
        return {"room": COLOUR_ROOMS.get(c), "method": "COLOUR", "text": c}
    return {"room": None, "method": None, "text": ""}


def markers(img):
    out = []
    txt, pts, _ = _qr.detectAndDecode(img)
    if txt and pts is not None:
        out.append({"kind": "QR", "room": room_from_text(txt), "text": txt, "px": np.array(pts).reshape(-1, 2)})
    corners, ids, _ = _aruco.detectMarkers(img)
    if ids is not None:
        for i, c in zip(ids.flatten(), corners):
            out.append({"kind": "ARUCO", "room": ARUCO_ROOMS.get(int(i)), "text": "id %d" % i, "px": c.reshape(-1, 2)})
    return out
