import threading, time, math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import cv2, numpy as np, ncnn

CAM = "/dev/v4l/by-id/usb-Sonix_Technology_Co.__Ltd._USB_Camera_SN0001-video-index0"
MODEL = "/home/ubuntu/medibot/models/yolov8n_ncnn/model.ncnn"
W, H, S = 640, 480, 320
CONF, IOU = 0.35, 0.45
TARGETS = {"bottle", "cup"}
F_PX = 554.0
BOTTLE_H_MM = 100.0
PICK_DIST_MM, CENTER_TOL = 300.0, 0.12
NAMES = ["person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat", "traffic light",
         "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow", "elephant",
         "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard",
         "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle",
         "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange", "broccoli",
         "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch", "potted plant", "bed", "dining table", "toilet",
         "tv", "laptop", "mouse", "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
         "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush"]

class Yolo:
    def __init__(self):
        self.net = ncnn.Net(); self.net.opt.use_vulkan_compute = False; self.net.opt.num_threads = 2
        self.net.load_param(MODEL + ".param"); self.net.load_model(MODEL + ".bin")
    def __call__(self, img):
        r = S / max(img.shape[:2]); nw, nh = int(img.shape[1] * r), int(img.shape[0] * r)
        pad = np.full((S, S, 3), 114, np.uint8); py = (S - nh) // 2
        pad[py:py + nh, :nw] = cv2.resize(img, (nw, nh))
        m = ncnn.Mat.from_pixels(pad, ncnn.Mat.PixelType.PIXEL_BGR2RGB, S, S)
        m.substract_mean_normalize([], [1 / 255.0] * 3)
        ex = self.net.create_extractor(); ex.input("in0", m); _, out = ex.extract("out0")
        o = np.array(out)
        sc = o[4:]; cls = sc.argmax(0); conf = sc.max(0); k = conf > CONF
        if not k.any(): return []
        cx, cy, w, h = o[0, k], o[1, k], o[2, k], o[3, k]
        boxes = np.stack([(cx - w / 2) / r, (cy - h / 2 - py) / r, w / r, h / r], 1)
        idx = cv2.dnn.NMSBoxes(boxes.tolist(), conf[k].tolist(), CONF, IOU)
        return [(NAMES[cls[k][i]], float(conf[k][i]), boxes[i].astype(int)) for i in np.array(idx).flatten()]

qr = cv2.QRCodeDetector()
aruco = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), cv2.aruco.DetectorParameters())

def red_zone(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (0, 120, 70), (10, 255, 255)) | cv2.inRange(hsv, (170, 120, 70), (180, 255, 255))
    return m, float(m[H // 2:].mean() / 255)

def dark_line(img):
    strip = cv2.cvtColor(img[int(H * 0.8):], cv2.COLOR_BGR2GRAY)
    m = (strip < 60).astype(np.uint8); frac = m.mean()
    if frac < 0.03 or frac > 0.6: return None
    xs = np.nonzero(m)[1]; return (xs.mean() - W / 2) / (W / 2)

class Brain:
    def __init__(self): self.reset()
    def reset(self):
        self.state, self.t, self.lock_n, self.delivered = "SEARCH", time.time(), 0, 0
        self.label, self.room, self.mirage_crop = None, None, None
    def go(self, s): self.state, self.t = s, time.time()
    def step(self, dets, red, line, markers, frame):
        bottle = max((d for d in dets if d[0] in TARGETS), key=lambda d: d[2][3], default=None)
        info = {}
        if red > 0.08:
            return "AVOID", "Infection zone ahead (%.0f%% of floor) -> stop, turn away" % (red * 100), info
        if self.state == "SEARCH":
            if bottle: self.go("APPROACH")
            else: return "EXPLORE" if line is None else "FOLLOW LINE", "Looking for medicine bottle" + (
                "" if line is None else " | line offset %+.2f" % line), info
        if self.state == "APPROACH":
            if not bottle:
                if time.time() - self.t > 2: self.go("SEARCH")
                return "SEARCH", "Lost the bottle -> back to search", info
            x, y, w, h = bottle[2]; off = (x + w / 2 - W / 2) / (W / 2); dist = F_PX * BOTTLE_H_MM / max(h, 1)
            info.update(off=off, dist=dist, box=bottle[2])
            if self.label is None and h > 110:
                self.mirage_crop = frame[max(y, 0):y + h, max(x, 0):x + w].copy(); self.label = "(Mirage reads label here)"
                return "MIRAGE", "Bottle close: crop sent to Mirage to read the label / room", info
            if abs(off) < CENTER_TOL and dist < PICK_DIST_MM:
                self.lock_n += 1
                if self.lock_n >= 8: self.go("PICK")
                return "ALIGN", "Centred, %.0f mm - holding still (%d/8)" % (dist, self.lock_n), info
            self.lock_n = 0
            turn = "turn LEFT" if off < -CENTER_TOL else "turn RIGHT" if off > CENTER_TOL else "straight"
            return "APPROACH", "Bottle %.0f mm away, %s" % (dist, turn), info
        if self.state == "PICK":
            if time.time() - self.t > 2.5: self.go("CARRY")
            return "ARM: PICK", "IK -> reach (%.0f mm), close gripper, lift to carry pose" % PICK_DIST_MM, info
        if self.state == "CARRY":
            if markers:
                self.room = markers[0]; self.go("DELIVER")
            return "CARRY", "Holding bottle, looking for room marker (QR / ArUco)" + (
                "" if line is None else " | following line %+.2f" % line), info
        if self.state == "DELIVER":
            if time.time() - self.t > 2.5:
                self.delivered += 1; self.label = self.room = None; self.go("SEARCH")
            return "ARM: PLACE", "At room '%s' -> lower arm, open gripper" % self.room, info
        return self.state, "", info

latest_jpg, lock, cam_frame = None, threading.Lock(), [None]
brain, stats = Brain(), {"fps": 0.0, "yolo_ms": 0.0}

def camera():
    cap = cv2.VideoCapture(CAM, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, W); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
    while True:
        ok, f = cap.read()
        if ok: cam_frame[0] = f
        else: time.sleep(0.05)

def cpu_temp():
    try: return int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
    except Exception: return 0.0

def put(img, txt, xy, col=(235, 235, 235), s=0.55, t=1):
    cv2.putText(img, txt, xy, cv2.FONT_HERSHEY_SIMPLEX, s, (0, 0, 0), t + 2, cv2.LINE_AA)
    cv2.putText(img, txt, xy, cv2.FONT_HERSHEY_SIMPLEX, s, col, t, cv2.LINE_AA)

def process():
    global latest_jpg
    yolo = Yolo(); n, t0, k = 0, time.time(), 0; markers_cache = []
    while True:
        f = cam_frame[0]
        if f is None: time.sleep(0.05); continue
        f = f.copy(); k += 1
        time.sleep(max(0.0, 0.12 - (time.time() - getattr(process, 'last', 0)))); process.last = time.time()
        ty = time.time(); dets = yolo(f); stats["yolo_ms"] = (time.time() - ty) * 1000
        rmask, red = red_zone(f); line = dark_line(f)
        if k % 3 == 0:
            markers_cache = []
            txt, pts, _ = qr.detectAndDecode(f)
            if txt: markers_cache.append(("QR:" + txt, pts))
            corners, ids, _ = aruco.detectMarkers(f)
            if ids is not None:
                markers_cache += [("ARUCO:%d" % i, c) for i, c in zip(ids.flatten(), corners)]
        action, why, info = brain.step(dets, red, line, [m[0] for m in markers_cache], f)
        v = f.copy()
        v[rmask > 0] = (0.5 * v[rmask > 0] + (0, 0, 128)).astype(np.uint8)
        for name, c, (x, y, w, h) in dets:
            tgt = name in TARGETS; col = (0, 255, 0) if tgt else (200, 160, 60)
            cv2.rectangle(v, (x, y), (x + w, y + h), col, 3 if tgt else 1)
            put(v, "%s %.0f%%" % ("MEDICINE?" if tgt else name, c * 100), (x, max(y - 6, 14)), col)
        for name, pts in markers_cache:
            if pts is not None:
                p = np.array(pts).reshape(-1, 2).astype(int); cv2.polylines(v, [p], True, (255, 0, 255), 3)
                put(v, name, tuple(p[0]), (255, 0, 255))
        if line is not None:
            lx = int(W / 2 + line * W / 2); cv2.line(v, (lx, int(H * 0.8)), (lx, H), (0, 255, 255), 3)
        cv2.line(v, (W // 2, 0), (W // 2, H), (90, 90, 90), 1)
        if "dist" in info:
            put(v, "~%.0f mm" % info["dist"], (W // 2 + 8, H - 12), (0, 255, 0), 0.7, 2)
        p = np.full((H, 340, 3), 28, np.uint8)
        put(p, "MEDIBOT X1 - robot eye", (10, 26), (255, 200, 80), 0.65, 2)
        put(p, "cam %.1f fps | YOLO %.0f ms | %.0f C" % (stats["fps"], stats["yolo_ms"], cpu_temp()), (10, 50), (170, 170, 170), 0.45)
        put(p, "MISSION STATE", (10, 85), (150, 150, 150), 0.45); put(p, brain.state, (10, 112), (80, 220, 255), 0.8, 2)
        put(p, "ACTION NOW", (10, 145), (150, 150, 150), 0.45)
        acol = (80, 80, 255) if action == "AVOID" else (80, 255, 120) if action.startswith("ARM") else (255, 160, 255) if action == "MIRAGE" else (255, 255, 255)
        put(p, action, (10, 175), acol, 0.85, 2)
        words, ln, yy = why.split(), "", 205
        for w_ in words:
            if len(ln + w_) > 34: put(p, ln, (10, yy), (220, 220, 220), 0.48); yy += 20; ln = ""
            ln += w_ + " "
        put(p, ln, (10, yy), (220, 220, 220), 0.48)
        put(p, "SEES", (10, 300), (150, 150, 150), 0.45)
        put(p, "objects: " + (", ".join(sorted({d[0] for d in dets}))[:30] or "-"), (10, 322), s=0.45)
        put(p, "markers: " + (", ".join(m[0] for m in markers_cache)[:30] or "-"), (10, 342), s=0.45)
        put(p, "red floor %.0f%% | line %s" % (red * 100, "-" if line is None else "%+.2f" % line), (10, 362), s=0.45)
        put(p, "delivered (sim): %d" % brain.delivered, (10, 390), (120, 255, 120), 0.5)
        if brain.mirage_crop is not None and brain.mirage_crop.size:
            c = brain.mirage_crop; s_ = 70 / max(c.shape[:2]); c = cv2.resize(c, None, fx=s_, fy=s_)
            p[400:400 + c.shape[0], 260:260 + c.shape[1]] = c; put(p, "Mirage crop", (165, 470), (255, 160, 255), 0.4)
        put(p, "SIMULATED mission - no motors", (10, 470), (110, 110, 110), 0.4)
        ok, jpg = cv2.imencode(".jpg", np.hstack([v, p]), [cv2.IMWRITE_JPEG_QUALITY, 80])
        with lock: latest_jpg = jpg.tobytes()
        n += 1
        if time.time() - t0 >= 1: stats["fps"], n, t0 = n / (time.time() - t0), 0, time.time()

PAGE = b"""<html><body style="background:#111;color:#ddd;font-family:sans-serif;text-align:center">
<h3>MEDIBOT X1 - robot eye (debug)</h3><img src="/stream" style="max-width:98vw"><br><br>
<a href="/reset" style="color:#7cf">reset simulated mission</a></body></html>"""

class Http(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/reset":
            brain.reset(); self.send_response(302); self.send_header("Location", "/"); self.end_headers(); return
        if self.path != "/stream":
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(PAGE); return
        self.send_response(200); self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f"); self.end_headers()
        try:
            while True:
                with lock: j = latest_jpg
                if j: self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(j) + j + b"\r\n")
                time.sleep(0.06)
        except (BrokenPipeError, ConnectionResetError): pass

if __name__ == "__main__":
    threading.Thread(target=camera, daemon=True).start()
    threading.Thread(target=process, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8080), Http).serve_forever()
