import json
import math
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lidar.mapper import Mapper
from lidar.rplidar import RPLidar

PAGE = b"""<!doctype html><html><head><meta charset=utf-8><title>MEDIBOT LiDAR</title>
<style>
body{background:#16181d;color:#e8e8e8;font-family:Segoe UI,sans-serif;margin:0;padding:12px}
h2{margin:4px 0 10px}
.row{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-start}
.card{background:#22252c;border-radius:10px;padding:10px}
img{display:block;image-rendering:pixelated;border-radius:6px}
#map{max-width:62vw;max-height:80vh}
#radar{width:420px;height:420px}
.near{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:8px}
.near div{background:#2c3038;border-radius:6px;padding:6px;text-align:center;font-size:13px}
.near b{display:block;font-size:22px}
.red{color:#ff5a5a}.amber{color:#ffb340}.green{color:#5ad17a}
#s{font-family:monospace;font-size:13px;color:#aab}
button{background:#3a3f4a;color:#eee;border:0;border-radius:6px;padding:6px 10px;margin:2px;cursor:pointer}
button.on{background:#3d7bd9}
.legend span{display:inline-block;margin-right:12px;font-size:13px}
.sw{display:inline-block;width:12px;height:12px;border-radius:2px;vertical-align:middle;margin-right:4px}
</style></head><body>
<h2>MEDIBOT LiDAR &mdash; live</h2>
<div id=s>connecting...</div>
<div class=row>
<div class=card><div class=legend>
<span><i class=sw style="background:#fff"></i>free</span>
<span><i class=sw style="background:#000;border:1px solid #666"></i>wall / object</span>
<span><i class=sw style="background:#808080"></i>unknown</span>
<span><i class=sw style="background:#e62828"></i>live reading now</span>
<span><i class=sw style="background:#00a000"></i>robot</span>
<span><i class=sw style="background:#008cff"></i>path</span></div>
<img id=map src=/map.png>
<div style="margin-top:6px"><button onclick="fetch('/reset')">Reset map</button>
<button onclick="fetch('/save')">Save map now</button></div></div>
<div class=card>
<div>Radar range: <span id=rb></span></div>
<img id=radar src=/radar.png>
<div class=near>
<div>FRONT<b id=front>-</b></div><div>LEFT<b id=left>-</b></div>
<div>RIGHT<b id=right>-</b></div><div>BACK<b id=back>-</b></div></div>
<div style="font-size:12px;color:#99a;margin-top:6px">nearest distance in each 40&deg; sector, live</div>
</div></div>
<script>
let R=3000;
const rb=document.getElementById('rb');
[1000,2000,3000,5000,8000].forEach(v=>{const b=document.createElement('button');b.textContent=(v/1000)+' m';
b.onclick=()=>{R=v;[...rb.children].forEach(c=>c.className='');b.className='on'};if(v==R)b.className='on';rb.appendChild(b)});
function col(v){return v<300?'red':v<700?'amber':'green'}
function load(id,url){return new Promise(r=>{const i=new Image();i.onload=()=>{document.getElementById(id).src=i.src;r()};i.onerror=r;i.src=url})}
async function radar(){await load('radar','/radar.png?r='+R+'&t='+Date.now());setTimeout(radar,120)}
async function map(){await load('map','/map.png?t='+Date.now());setTimeout(map,500)}
async function stat(){try{const j=await (await fetch('/status')).json();
document.getElementById('s').textContent=j.text;
for(const k of ['front','left','right','back']){const e=document.getElementById(k);const v=j.near[k];
e.textContent=v==null?'-':(v/1000).toFixed(2)+' m';e.className=v==null?'':col(v)}}catch(e){}
setTimeout(stat,200)}
radar();map();stat();
</script></body></html>"""

SECTORS = {"front": (340, 20), "left": (70, 110), "back": (160, 200), "right": (250, 290)}


class State:
    mapper = Mapper()
    lock = threading.Lock()
    hz = 0.0
    rejected = 0
    waiting = "starting"
    scan = (np.zeros(0), np.zeros(0))
    out = None


def nearest(a, d):
    deg = np.degrees(a) % 360.0
    res = {}
    for k, (lo, hi) in SECTORS.items():
        m = (deg >= lo) & (deg < hi) if lo < hi else (deg >= lo) | (deg < hi)
        m &= d > 60
        res[k] = float(d[m].min()) if m.any() else None
    return res


def radar_image(a, d, rmax, size=420):
    img = np.full((size, size, 3), (30, 26, 22), np.uint8)
    c = size // 2
    k = (size / 2 - 12) / rmax
    step = 250 if rmax <= 1000 else 500 if rmax <= 3000 else 1000
    for r in range(step, int(rmax) + 1, step):
        cv2.circle(img, (c, c), int(r * k), (70, 64, 58), 1, cv2.LINE_AA)
        cv2.putText(img, "%.1fm" % (r / 1000), (c + 3, c - int(r * k) + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35,
                    (150, 140, 130), 1, cv2.LINE_AA)
    cv2.line(img, (c, 0), (c, size), (55, 50, 45), 1)
    cv2.line(img, (0, c), (size, c), (55, 50, 45), 1)
    for name, (lo, hi) in SECTORS.items():
        for edge in (lo, hi):
            t = math.radians(edge)
            cv2.line(img, (c, c), (int(c - math.sin(t) * size), int(c - math.cos(t) * size)), (48, 44, 40), 1)
    if len(d):
        x = (c - d * np.sin(a) * k).round().astype(int)
        y = (c - d * np.cos(a) * k).round().astype(int)
        inside = d <= rmax
        for xi, yi, di in zip(x[inside], y[inside], d[inside]):
            colr = (60, 60, 255) if di < 300 else (40, 170, 255) if di < 700 else (90, 210, 90)
            cv2.line(img, (c, c), (int(xi), int(yi)), (50, 46, 42), 1)
            cv2.circle(img, (int(xi), int(yi)), 3, colr, -1, cv2.LINE_AA)
    w, h = max(4, int(150 * k)), max(4, int(150 * k))
    cv2.rectangle(img, (c - w, c - h), (c + w, c + h), (0, 160, 0), 2)
    cv2.arrowedLine(img, (c, c), (c, c - max(16, int(250 * k))), (0, 200, 0), 2, tipLength=0.3)
    cv2.putText(img, "FRONT", (c - 22, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
    return img


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def png(self, img):
        self.send(cv2.imencode(".png", img)[1].tobytes(), "image/png")

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/map.png":
            with State.lock:
                img = State.mapper.image(scale=2)
            self.png(img)
        elif url.path == "/radar.png":
            r = float(parse_qs(url.query).get("r", ["3000"])[0])
            a, d = State.scan
            self.png(radar_image(a, d, min(max(r, 500.0), 12000.0)))
        elif url.path == "/status":
            if State.waiting:
                body = {"text": State.waiting, "near": {k: None for k in SECTORS}}
            else:
                m = State.mapper
                p = m.pose
                a, d = State.scan
                body = {"text": "scans %d | rejected %d | %.1f Hz | %d points | match %.2f | x %.0f y %.0f mm | heading %.0f deg" % (
                    m.scans, State.rejected, State.hz, len(d), m.score, p[0], p[1], math.degrees(p[2])),
                    "near": nearest(a, d)}
            self.send(json.dumps(body).encode(), "application/json")
        elif url.path == "/reset":
            with State.lock:
                State.mapper = Mapper()
                State.rejected = 0
            self.send(b"ok", "text/plain")
        elif url.path == "/save":
            with State.lock:
                State.mapper.save(State.out)
            self.send(b"ok", "text/plain")
        else:
            self.send(PAGE, "text/html; charset=utf-8")


def interrupt(*_):
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGTERM, interrupt)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8090
    State.out = ROOT / "maps" / time.strftime("lidar_%Y%m%d_%H%M%S")
    State.out.parent.mkdir(exist_ok=True)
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
    print("health:", lid.health())
    lid.start()
    State.waiting = ""
    seen, t_last, saved = 0.0, time.monotonic(), time.monotonic()
    try:
        while True:
            if lid.scan_time == seen:
                time.sleep(0.005)
                continue
            seen = lid.scan_time
            a, d = lid.scan
            State.scan = (a, d)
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
                    State.mapper.save(State.out)
                saved = now
            if State.mapper.scans % 50 == 0 and ok:
                print("scans %d  match %.2f  step %.0f ms" % (State.mapper.scans, State.mapper.score, (now - t0) * 1000))
    except KeyboardInterrupt:
        pass
    finally:
        lid.stop()
        with State.lock:
            State.mapper.save(State.out)
        server.shutdown()
        print("saved", str(State.out) + ".png", "and .npz")


if __name__ == "__main__":
    main()
