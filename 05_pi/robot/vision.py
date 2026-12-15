import random

import numpy as np

from robot import settings as S


class MedicineFinder:
    def __init__(self, fake_world=None):
        self.fake = fake_world
        self.yolo = None
        if fake_world is None:
            try:
                from vision.cams import Yolo
                self.yolo = Yolo()
            except Exception as e:
                self.error = str(e)

    def find(self, img):
        if self.fake is not None:
            dets = self.fake.medicine()
        elif self.yolo is None or img is None:
            return []
        else:
            dets = self.yolo(img)
        out = []
        for name, conf, (x, y, w, h) in dets:
            if name in S.MEDICINE_CLASSES and conf >= S.MEDICINE_CONF:
                out.append({"cx": x + w / 2.0, "cy": y + h / 2.0, "w": w, "h": h, "conf": conf})
        return sorted(out, key=lambda d: -d["h"])


def choose_arm(det, width=S.CAM_SIZE[0]):
    u = det["cx"] / width - 0.5
    if u < -S.CENTER_BAND:
        return "L", "left"
    if u > S.CENTER_BAND:
        return "R", "right"
    return random.choice("LR"), "centre (random)"


class InfectionZones:
    def __init__(self):
        self.model = None
        if S.MIRAGE_MODEL:
            try:
                import ncnn
                self.model = ncnn.Net()
                self.model.load_param(S.MIRAGE_MODEL + ".param")
                self.model.load_model(S.MIRAGE_MODEL + ".bin")
            except Exception as e:
                self.model, self.error = None, str(e)

    def mask(self, img):
        if self.model is not None:
            return self._mirage(img)
        from vision.zones import red_mask
        return red_mask(img) > 0

    def _mirage(self, img):
        raise NotImplementedError("Mirage zone model output format: fill in tomorrow")

    def ahead(self, img):
        if img is None:
            return {"blocked": False, "left": 0.0, "centre": 0.0, "right": 0.0}
        m = self.mask(img)
        h, w = m.shape[:2]
        low = m[h // 2:]
        thirds = [low[:, i * w // 3:(i + 1) * w // 3].mean() for i in range(3)]
        return {"blocked": max(thirds) > S.ZONE_MIN_FRACTION, "left": float(thirds[0]),
                "centre": float(thirds[1]), "right": float(thirds[2])}


def read_room(img):
    if img is None:
        return None
    from vision.mirage import read_label
    return read_label(img)["room"]


def room_marker(img, room):
    if img is None or room is None:
        return None
    from vision.mirage import markers
    for m in markers(img):
        if m["room"] == room:
            return float(np.mean(m["px"][:, 0]))
    return None
