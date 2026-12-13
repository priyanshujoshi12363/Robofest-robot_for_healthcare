import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lidar.mapper import Mapper
from lidar.rplidar import RPLidar

PAGE = b"""<!doctype html><html><head><title>MEDIBOT map</title>
<style>body{background:#222;color:#eee;font-family:sans-serif;text-align:center}img{max-width:95vw;max-height:85vh;image-rendering:pixelated;border:1px solid #555}</style>
</head><body><h3>MEDIBOT LiDAR map</h3><div id=s></div><img id=m src=/map.png>
<script>setInterval(()=>{document.getElementById('m').src='/map.png?'+Date.now();
fetch('/status').then(r=>r.text()).then(t=>document.getElementById('s').textContent=t)},700)</script>
</body></html>"""


class State:
    mapper = Mapper()
    lock = threading.Lock()
    hz = 0.0
    rejected = 0
    waiting = "starting"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/map.png"):
            with State.lock:
                img = State.mapper.image(scale=2)
            self.send(cv2.imencode(".png", img)[1].tobytes(), "image/png")
        elif self.path.startswith("/status"):
            if State.waiting:
                self.send(State.waiting.encode(), "text/plain")
                return
            m = State.mapper
            p = m.pose
            txt = "scans %d  rejected %d  %.1f Hz  match %.2f  pose x %.0f y %.0f mm  heading %.0f deg" % (
                m.scans, State.rejected, State.hz, m.score, p[0], p[1], p[2] * 57.2958)
            self.send(txt.encode(), "text/plain")
        else:
            self.send(PAGE, "text/html")


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8090
    out = ROOT / "maps" / time.strftime("lidar_%Y%m%d_%H%M%S")
    out.parent.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("live map: http://<pi-address>:%d   Ctrl+C to stop and save" % port)
    while True:
        try:
            lid = RPLidar()
            break
        except Exception as e:
            State.waiting = "WAITING FOR LIDAR: %s" % e
            time.sleep(1.0)
    State.waiting = ""
    print("health:", lid.health())
    lid.start()
    seen, t_last, saved = 0.0, time.monotonic(), time.monotonic()
    try:
        while True:
            if lid.scan_time == seen:
                time.sleep(0.01)
                continue
            seen = lid.scan_time
            a, d = lid.scan
            t0 = time.monotonic()
            with State.lock:
                ok = State.mapper.update(a, d)
            if not ok:
                State.rejected += 1
            now = time.monotonic()
            State.hz = 0.8 * State.hz + 0.2 / max(now - t_last, 1e-3)
            t_last = now
            if now - saved > 10:
                with State.lock:
                    State.mapper.save(out)
                saved = now
            if State.mapper.scans % 20 == 0 and ok:
                print("scans %d  match %.2f  step %.0f ms" % (State.mapper.scans, State.mapper.score, (now - t0) * 1000))
    except KeyboardInterrupt:
        pass
    finally:
        lid.stop()
        with State.lock:
            State.mapper.save(out)
        server.shutdown()
        print("saved", str(out) + ".png", "and .npz")


if __name__ == "__main__":
    main()
