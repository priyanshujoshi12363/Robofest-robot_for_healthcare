import glob
import threading
import time

import cv2
import numpy as np


def usb_cameras():
    return sorted(p for p in glob.glob("/dev/v4l/by-id/*") if p.endswith("index0"))


class Cam:
    def __init__(self, device, width=640, height=480):
        self.cap = cv2.VideoCapture(device, cv2.CAP_V4L2)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.frame = None
        self.t = 0.0
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            ok, f = self.cap.read()
            if ok:
                self.frame, self.t = f, time.monotonic()
            else:
                time.sleep(0.05)

    def read(self):
        return None if self.frame is None or time.monotonic() - self.t > 1.0 else self.frame.copy()


class Yolo:
    def __init__(self, model="/home/ubuntu/medibot/models/yolov8n_ncnn/model.ncnn", size=320, conf=0.35, iou=0.45):
        import ncnn
        from vision.robot_eye import NAMES
        self.ncnn, self.names, self.size, self.conf, self.iou = ncnn, NAMES, size, conf, iou
        self.net = ncnn.Net()
        self.net.opt.use_vulkan_compute = False
        self.net.opt.num_threads = 2
        self.net.load_param(model + ".param")
        self.net.load_model(model + ".bin")

    def __call__(self, img):
        S = self.size
        r = S / max(img.shape[:2])
        nw, nh = int(img.shape[1] * r), int(img.shape[0] * r)
        pad = np.full((S, S, 3), 114, np.uint8)
        py = (S - nh) // 2
        pad[py:py + nh, :nw] = cv2.resize(img, (nw, nh))
        m = self.ncnn.Mat.from_pixels(pad, self.ncnn.Mat.PixelType.PIXEL_BGR2RGB, S, S)
        m.substract_mean_normalize([], [1 / 255.0] * 3)
        ex = self.net.create_extractor()
        ex.input("in0", m)
        _, out = ex.extract("out0")
        o = np.array(out)
        sc = o[4:]
        cls, conf = sc.argmax(0), sc.max(0)
        k = conf > self.conf
        if not k.any():
            return []
        cx, cy, w, h = o[0, k], o[1, k], o[2, k], o[3, k]
        boxes = np.stack([(cx - w / 2) / r, (cy - h / 2 - py) / r, w / r, h / r], 1)
        idx = cv2.dnn.NMSBoxes(boxes.tolist(), conf[k].tolist(), self.conf, self.iou)
        return [(self.names[cls[k][i]], float(conf[k][i]), boxes[i].astype(int)) for i in np.array(idx).flatten()]
