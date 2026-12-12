import argparse
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from link.esp_link import LinkError, open_link

PAGE = b"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MEDIBOT ESP32 link</title><style>
body{background:#0d1117;color:#e6edf3;font-family:system-ui,sans-serif;margin:16px}
h1{font-size:20px;margin:0 0 12px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.card{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:12px}
.card h2{font-size:13px;color:#8b949e;margin:0 0 8px;text-transform:uppercase;letter-spacing:.05em}
table{width:100%;border-collapse:collapse;font-family:ui-monospace,monospace;font-size:13px}td{padding:2px 4px}td:last-child{text-align:right}
.ok{color:#3fb950}.bad{color:#f85149}.pill{display:inline-block;padding:2px 8px;border-radius:99px;margin:2px;font-size:12px;background:#21262d}
.on{background:#1f6feb}.line span{display:inline-block;width:22px;height:22px;margin:1px;border-radius:4px;background:#21262d}.line .b{background:#e6edf3}
button{background:#da3633;color:#fff;border:0;border-radius:8px;padding:10px 18px;font-size:15px;margin-right:8px}button.p{background:#238636}
</style></head><body><h1>MEDIBOT X1 &mdash; ESP32 link <span id="health"></span></h1>
<p><button onclick="post('stop')">STOP</button><button class="p" onclick="post('ping')">PING</button><span id="msg"></span></p>
<div class="grid">
<div class="card"><h2>Link health</h2><table id="h"></table></div>
<div class="card"><h2>Flags</h2><div id="flags"></div></div>
<div class="card"><h2>Line sensor RLS-08</h2><div class="line" id="line"></div></div>
<div class="card"><h2>Encoders / heading / battery</h2><table id="enc"></table></div>
<div class="card"><h2>Ultrasonic (mm)</h2><table id="us"></table></div>
<div class="card"><h2>Events</h2><table id="ev"></table></div>
</div><script>
const US=["front L","front R","right F","right R","rear R","rear L","left R","left F"];
const row=(k,v,c)=>`<tr><td>${k}</td><td class="${c||''}">${v}</td></tr>`;
async function post(p){const r=await fetch('/api/'+p,{method:'POST'});document.getElementById('msg').textContent=' '+JSON.stringify(await r.json());}
async function tick(){try{
const [t,h,e]=await Promise.all(['telemetry','health','events'].map(p=>fetch('/api/'+p).then(r=>r.json())));
document.getElementById('health').innerHTML=h.ok?'<span class="ok">&#9679; OK</span>':'<span class="bad">&#9679; '+h.problems.join(', ')+'</span>';
let s=h.status,st=s.stats;document.getElementById('h').innerHTML=row('port',s.port)+row('connected',s.connected,s.connected?'ok':'bad')+
row('telemetry age',s.telemetry_age_ms+' ms')+row('round trip',s.rtt_ms+' ms')+row('frames in / out',(st.rx_frames||0)+' / '+(st.tx_frames||0))+
row('crc errors',st.crc_errors||0,st.crc_errors?'bad':'')+row('lost ESP frames',st.esp_frames_lost||0,st.esp_frames_lost?'bad':'')+
row('retries / timeouts',(st.retries||0)+' / '+(st.ack_timeouts||0),st.ack_timeouts?'bad':'');
if(t.seq!==undefined){document.getElementById('flags').innerHTML=Object.entries(t.flags).map(([k,v])=>`<span class="pill ${v?'on':''}">${k}</span>`).join('');
document.getElementById('line').innerHTML=[...t.line].map(b=>`<span class="${b=='1'?'b':''}"></span>`).join('');
document.getElementById('enc').innerHTML=Object.entries(t.enc).map(([k,v])=>row(k,v)).join('')+row('heading',t.heading_deg+'&deg;')+row('battery',t.battery_v.toFixed(2)+' V',t.battery_v<9.9?'bad':'ok')+row('ESP time',t.t_ms+' ms');
document.getElementById('us').innerHTML=t.ultrasonic_mm.map((v,i)=>row(US[i],v||'&mdash;',v&&v<200?'bad':'')).join('');}
document.getElementById('ev').innerHTML=e.slice(-8).reverse().map(x=>row(new Date(x.time*1000).toLocaleTimeString(),x.name+' '+x.arg)).join('');
}catch(err){document.getElementById('health').innerHTML='<span class="bad">&#9679; monitor offline</span>';}}
setInterval(tick,200);tick();
</script></body></html>"""


def health(link):
    s = link.status()
    st = s["stats"]
    problems = []
    if not s["connected"]:
        problems.append("no data from ESP32")
    elif s["telemetry_age_ms"] is None or s["telemetry_age_ms"] > 100:
        problems.append("telemetry late")
    if s["rtt_ms"] is not None and s["rtt_ms"] > 20:
        problems.append("slow round trip")
    if link.tel and link.tel.flag(1 << 0):
        problems.append("E-STOP pressed")
    if link.tel and link.tel.flag(1 << 8):
        problems.append("heartbeat timeout")
    if link.tel and 0 < link.tel.battery_v < 9.9:
        problems.append("battery low")
    rx = max(st.get("rx_frames", 0), 1)
    if st.get("crc_errors", 0) / rx > 0.01:
        problems.append("crc errors > 1%")
    if st.get("ack_timeouts", 0):
        problems.append("commands lost")
    return {"ok": not problems, "problems": problems, "status": s}


def make_handler(link):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                return self.reply(200, PAGE, "text/html; charset=utf-8")
            if self.path == "/api/telemetry":
                return self.reply(200, link.tel.as_dict() if link.tel else {})
            if self.path == "/api/status":
                return self.reply(200, link.status())
            if self.path == "/api/health":
                h = health(link)
                return self.reply(200 if h["ok"] else 503, h)
            if self.path == "/api/events":
                return self.reply(200, list(link.events))
            self.reply(404, {"error": "not found"})

        def do_POST(self):
            try:
                if self.path == "/api/stop":
                    return self.reply(200, {"stop": link.stop()})
                if self.path == "/api/ping":
                    return self.reply(200, {"rtt_ms": link.ping()})
            except LinkError as e:
                return self.reply(504, {"error": str(e)})
            self.reply(404, {"error": "not found"})
    return H


def main():
    ap = argparse.ArgumentParser(description="Live ESP32 link monitor with a JSON API")
    ap.add_argument("--port", default=None, help="serial port, default: auto-detect; use 'fake' for the simulated ESP32")
    ap.add_argument("--http", type=int, default=8081)
    ap.add_argument("--check", type=float, default=0, help="run for N seconds, print the health report and exit")
    a = ap.parse_args()
    link = open_link(a.port)
    if a.check:
        time.sleep(a.check)
        try:
            link.ping()
        except LinkError:
            pass
        h = health(link)
        print(json.dumps(h, indent=2))
        link.close()
        sys.exit(0 if h["ok"] else 1)
    print("ESP32 link on %s, monitor at http://0.0.0.0:%d" % (getattr(link.t, "port", "?"), a.http))
    try:
        ThreadingHTTPServer(("0.0.0.0", a.http), make_handler(link)).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        link.close()


if __name__ == "__main__":
    main()
