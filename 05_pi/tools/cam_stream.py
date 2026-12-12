import cv2, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CAM = "/dev/v4l/by-id/usb-Sonix_Technology_Co.__Ltd._USB_Camera_SN0001-video-index0"
cap = cv2.VideoCapture(CAM, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
latest = None
lock = threading.Lock()
fps = 0.0


def grab():
    global latest, fps
    n, t = 0, time.time()
    while True:
        ok, f = cap.read()
        if not ok:
            time.sleep(0.05)
            continue
        n += 1
        if time.time() - t >= 1:
            fps, n, t = n / (time.time() - t), 0, time.time()
        cv2.putText(f, "MEDIBOT cam  %.1f fps" % fps, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        ok, jpg = cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 80])
        with lock:
            latest = jpg.tobytes()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body style=\"background:#111;color:#ddd;font-family:sans-serif;text-align:center\"><h3>MEDIBOT X1 webcam</h3><img src=\"/stream\" style=\"max-width:95vw\"></body></html>")
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
        self.end_headers()
        try:
            while True:
                with lock:
                    j = latest
                if j:
                    self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(j) + j + b"\r\n")
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError):
            pass


threading.Thread(target=grab, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
