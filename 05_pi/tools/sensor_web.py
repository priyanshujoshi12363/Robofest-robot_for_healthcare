import json
import math
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2

from robot import settings as S
from robot.hw import Gpio, LineSensor, Ultrasonic

PORT = int(os.environ.get("PORT", "8080"))
LINE_WIRED = os.environ.get("LINE", "0") == "1"
state = {"us": {}, "us_hz": 0.0, "line": None, "lidar": [], "lidar_hz": 0.0, "lidar_err": "", "cam": {}, "t0": time.time()}
frames = {}


def us_loop():
    g = Gpio()
    us = Ultrasonic(g)
    line = LineSensor(g, fake=not LINE_WIRED)
    n, t = 0, time.time()
    while True:
        state["us"] = us.read()
        state["line"] = line.read()
        n += 1
        if time.time() - t > 2:
            state["us_hz"], n, t = n / (time.time() - t), 0, time.time()


def lidar_loop():
    while True:
        try:
            from lidar.rplidar import RPLidar
            l = RPLidar(S.LIDAR_PORT).start()
            state["lidar_err"] = ""
            last, t = 0, time.time()
            while True:
                time.sleep(0.1)
                if l.scan is not None:
                    a, r = l.scan
                    state["lidar"] = [[round(math.degrees(x), 1), int(d)] for x, d in zip(a, r)]
                if time.time() - t > 2:
                    state["lidar_hz"], last, t = (l.revs - last) / (time.time() - t), l.revs, time.time()
        except Exception as e:
            state["lidar_err"] = str(e)
            time.sleep(2)


def cam_loop(name, dev):
    while True:
        cap = cv2.VideoCapture(dev, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, S.CAM_SIZE[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, S.CAM_SIZE[1])
        n, t = 0, time.time()
        while cap.isOpened():
            ok, f = cap.read()
            if not ok:
                break
            f = S.fix_frame(name, f)
            frames[name] = cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes()
            n += 1
            if time.time() - t > 2:
                state["cam"][name] = {"dev": dev, "fps": round(n / (time.time() - t), 1)}
                n, t = 0, time.time()
        cap.release()
        frames.pop(name, None)
        state["cam"][name] = {"dev": dev, "fps": 0, "err": "not connected"}
        time.sleep(3)


PAGE = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>MEDIBOT sensor check</title><style>
body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:12px}
h1{font-size:20px;margin:0 0 10px}.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:12px}
.c{background:#1d1d1d;border-radius:10px;padding:12px}.c h2{font-size:15px;margin:0 0 8px;color:#9cf}
.us{display:grid;grid-template-columns:1fr 1fr;gap:8px}.u{background:#262626;border-radius:8px;padding:10px;text-align:center}
.u b{display:block;font-size:28px}.ok{color:#6e6}.warn{color:#fb4}.bad{color:#f66}
.bits{display:flex;gap:6px;margin:8px 0}.bit{flex:1;height:38px;border-radius:6px;background:#333;text-align:center;line-height:38px}
.bit.on{background:#eee;color:#000}img{width:100%;border-radius:8px;background:#000;min-height:120px}small{color:#999}
</style></head><body><h1>MEDIBOT X1 - live sensor check</h1><div class=g>
<div class=c><h2>Ultrasonic (4) <small id=ushz></small></h2><div class=us id=us></div></div>
<div class=c><h2>LiDAR <small id=lhz></small></h2><canvas id=ld width=420 height=420 style="width:100%;background:#000;border-radius:8px"></canvas><div id=lsum></div></div>
<div class=c><h2>Line array (RLS-08)</h2><div class=bits id=bits></div><div id=lsay></div></div>
<div id=cams class=c><h2>Cameras</h2><div id=camlist></div></div>
</div><script>
const C=%s;
let built=false;
function col(mm){return mm<250?'bad':mm<450?'warn':'ok'}
async function tick(){
 let d;try{d=await (await fetch('/data')).json()}catch(e){setTimeout(tick,1000);return}
 let h='';for(const k of ['front','back','left','right']){const v=d.us[k];const nm=(C.us[k]||{}).name||'';
  h+=`<div class=u>${k.toUpperCase()} <small>${nm}</small><b class=${v>=3000?'warn':col(v)}>${v==null?'-':v>=3000?'no echo':(v/10).toFixed(1)+' cm'}</b></div>`}
 us.innerHTML=h;ushz.textContent=d.us_hz.toFixed(1)+' reads/s';
 const L=d.line;bits.innerHTML=(L?L.bits:[0,0,0,0,0,0,0,0]).map(b=>`<div class="bit ${b?'on':''}">${b}</div>`).join('');
 lsay.innerHTML=!C.line_wired?'<span class=warn>Not wired yet (start with LINE=1 when connected)</span>':L.seen?`line seen, offset ${L.offset.toFixed(2)}${L.junction?' JUNCTION':''}`:'<span class=warn>no line under sensor</span>';
 const g=ld.getContext('2d'),W=420,R=W/2,sc=R/3000;g.fillStyle='#000';g.fillRect(0,0,W,W);
 g.strokeStyle='#333';for(const m of [500,1000,2000,3000]){g.beginPath();g.arc(R,R,m*sc,0,7);g.stroke();g.fillStyle='#555';g.fillText(m/1000+' m',R+3,R-m*sc+12)}
 g.strokeStyle='#244';g.beginPath();g.moveTo(R,0);g.lineTo(R,W);g.moveTo(0,R);g.lineTo(W,R);g.stroke();
 let n=0,near=1e9;for(const [a,r] of d.lidar){if(r<=0)continue;n++;near=Math.min(near,r);const t=a*Math.PI/180;
  const x=R-Math.sin(t)*r*sc,y=R-Math.cos(t)*r*sc;g.fillStyle=r<250?'#f55':r<450?'#fb4':'#4f8';g.fillRect(x-2,y-2,4,4)}
 g.fillStyle='#9cf';g.beginPath();g.moveTo(R,R-10);g.lineTo(R-6,R+6);g.lineTo(R+6,R+6);g.fill();g.fillText('front',R-12,14);
 lhz.textContent=d.lidar_hz.toFixed(1)+' scans/s';
 lsum.innerHTML=d.lidar_err?`<span class=bad>${d.lidar_err}</span>`:`${n} points this scan, nearest ${near<1e9?(near/10).toFixed(0)+' cm':'-'}`+(n<120?' <span class=warn>(few points: check lens film / blocked view)</span>':'');
 if(!built){camlist.innerHTML=Object.keys(C.cams).map(k=>`<p><b>${k}</b> <small>${C.cams[k]}</small> <span id=f_${k}></span><br><img src="/cam/${k}"></p>`).join('');built=true}
 for(const k of Object.keys(C.cams)){const s=d.cam[k]||{};const e=document.getElementById('f_'+k);if(e)e.innerHTML=s.err?`<span class=bad>${s.err}</span>`:s.fps?`<span class=ok>${s.fps} fps</span>`:'starting'}
 setTimeout(tick,150)}
tick();
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/":
            cfg = {"us": S.ULTRASONIC, "cams": S.CAMERAS, "line_wired": LINE_WIRED}
            body = (PAGE % json.dumps(cfg)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/data":
            body = json.dumps(state).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/cam/"):
            name = self.path[5:]
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
            self.end_headers()
            try:
                while True:
                    f = frames.get(name)
                    if f:
                        self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(f) + f + b"\r\n")
                    time.sleep(0.07)
            except Exception:
                pass
        else:
            self.send_error(404)


if __name__ == "__main__":
    threading.Thread(target=us_loop, daemon=True).start()
    threading.Thread(target=lidar_loop, daemon=True).start()
    for name, dev in S.CAMERAS.items():
        threading.Thread(target=cam_loop, args=(name, dev), daemon=True).start()
    print("open http://medibot.local:%d" % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
