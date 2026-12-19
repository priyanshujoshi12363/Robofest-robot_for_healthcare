import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

sys.path.insert(0, __file__.rsplit("tools", 1)[0] + "robot")
import settings as S

NAMES = {"none": "normal", "-1": "rotate 180", "0": "upside down", "1": "mirror"}
src = sys.argv[1] if len(sys.argv) > 1 else "0"
src = int(src) if src.isdigit() else src
port = int(sys.argv[2]) if len(sys.argv) > 2 else 8090
flip = {"code": S.CAM_FLIP.get("main")}
latest = {"jpg": None, "fps": 0.0, "size": ""}


def grab():
    if isinstance(src, int) and sys.platform == "win32":
        cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(src, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, S.CAM_SIZE[0])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, S.CAM_SIZE[1])
    n, t = 0, time.time()
    while True:
        ok, f = cap.read()
        if not ok:
            time.sleep(0.2)
            continue
        if flip["code"] is not None:
            f = cv2.flip(f, flip["code"])
        h, w = f.shape[:2]
        cv2.arrowedLine(f, (w - 40, 90), (w - 40, 40), (0, 0, 255), 3, tipLength=0.4)
        cv2.putText(f, "UP", (w - 55, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        cv2.putText(f, "LEFT", (10, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        latest["jpg"] = cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 75])[1].tobytes()
        latest["size"] = f"{w}x{h}"
        n += 1
        if time.time() - t >= 1:
            latest["fps"], n, t = n / (time.time() - t), 0, time.time()


PAGE = """<!doctype html><meta name=viewport content="width=device-width"><title>Main camera</title>
<body style="background:#111;color:#eee;font-family:sans-serif;text-align:center">
<h2>MEDIBOT main camera</h2><img src="/stream" style="max-width:100%;border:2px solid #444">
<p id=s></p><p>Flip:
<a style="color:#6cf" href="/set?f=none">normal</a> |
<a style="color:#6cf" href="/set?f=-1">rotate 180</a> |
<a style="color:#6cf" href="/set?f=0">upside down</a> |
<a style="color:#6cf" href="/set?f=1">mirror</a></p>
<script>setInterval(()=>fetch('/info').then(r=>r.text()).then(t=>s.textContent=t),1000)</script>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/set"):
            v = self.path.split("f=")[-1]
            flip["code"] = None if v == "none" else int(v)
            print("flip:", NAMES[v], "-> settings.py CAM_FLIP main =", flip["code"], flush=True)
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
        elif self.path == "/info":
            k = "none" if flip["code"] is None else str(flip["code"])
            self._send(f"{latest['size']}  {latest['fps']:.0f} fps  flip: {NAMES[k]}".encode(), "text/plain")
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
            self.end_headers()
            try:
                while True:
                    j = latest["jpg"]
                    if j:
                        self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + j + b"\r\n")
                    time.sleep(0.04)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        else:
            self._send(PAGE.encode(), "text/html")

    def _send(self, b, t):
        self.send_response(200)
        self.send_header("Content-Type", t)
        self.end_headers()
        self.wfile.write(b)


threading.Thread(target=grab, daemon=True).start()
print(f"open http://localhost:{port}", flush=True)
ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
