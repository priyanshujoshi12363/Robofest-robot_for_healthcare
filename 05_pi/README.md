# MEDIBOT X1 on Raspberry Pi

The deployed project lives at `/home/ubuntu/medibot` on the Pi. It has two live camera tools. Start with `vision/robot_eye.py` to understand detection and the simulated mission. Start with `tools/cam_stream.py` to check the webcam by itself.

## Project layout

```text
~/medibot/
├── vision/robot_eye.py           Object detection and mission preview
├── tools/cam_stream.py           Raw webcam preview
├── models/yolov8n_ncnn/          YOLO model files
├── logs/                        Debug logs and saved camera image
├── requirements.txt             Pinned Python packages
├── .gitignore                   Git ignore patterns
├── arm/  brain/  common/  config/  firmware/  lidar/  link/  maps/  tests/
├── venv/                        Installed Pi Python environment
└── README.md
```

The empty folders reserve places for arm control (`arm/`), the mission runner (`brain/`), shared helpers (`common/`), settings (`config/`), microcontroller code (`firmware/`), LiDAR processing (`lidar/`), Pi-to-controller communications (`link/`), navigation maps (`maps/`), and tests (`tests/`). The current preview runs entirely inside `vision/robot_eye.py`.

## What each file does

| File | Purpose |
| --- | --- |
| `vision/robot_eye.py` | Captures webcam frames, runs YOLO, finds QR and ArUco markers, estimates dark-line position, flags red floor regions, and draws the mission preview. |
| `tools/cam_stream.py` | Opens the same webcam and streams raw video with an FPS overlay. Use this to check capture before testing detection. |
| `models/yolov8n_ncnn/model.ncnn.param` | Defines the NCNN model graph. The detector loads it at startup. |
| `models/yolov8n_ncnn/model.ncnn.bin` | Contains the weights used with the model graph. Keep these two files together. |
| `models/yolov8n_ncnn/metadata.yaml` | Describes the YOLOv8n export, including model input and COCO class names. The preview defines its class-name list in Python. |
| `requirements.txt` | Pins the Python environment. OpenCV, NumPy, and NCNN are the main packages used by the vision preview. |
| `.gitignore` | Excludes the virtual environment, debug output, Python caches, and selected model and map patterns. |
| `logs/cam_stream.log` | Output file from an earlier raw camera run. |
| `logs/robot_eye.log` | Output file from an earlier vision preview run. |
| `logs/webcam_test.jpg` | A saved 640 × 480 webcam test frame. |

## Follow the vision code

1. `camera()` opens the configured Sonix USB webcam through V4L2 and requests 640 × 480 MJPEG frames.
2. `process()` passes each selected frame to `Yolo`. The detector runs a 320 × 320 NCNN model on the CPU, then filters overlapping detections. Generic COCO `bottle` and `cup` detections stand in for medicine bottles.
3. `red_zone()` estimates how much red appears in the lower half of the frame. `dark_line()` measures the position of dark pixels in the bottom strip. The processing loop checks QR and ArUco markers every third frame.
4. `Brain.step()` checks the red-zone condition first, then previews `SEARCH → APPROACH → PICK → CARRY → DELIVER`. It estimates distance from apparent bottle height and assumes a 100 mm bottle. Pickup is simulated after eight qualifying checks within about 300 mm and close to the image center.
5. `Http` serves the annotated view on port 8080. `/reset` resets the simulated mission. The displayed delivery count belongs to the simulation.

The Mirage step currently saves and previews a bottle crop. Label recognition, destination matching, drive, servo motion, and LiDAR integration still need their runtime implementations. During `CARRY` the preview accepts the first visible marker as its simulated delivery location.

## Run a camera check

```bash
cd ~/medibot
ls -l /dev/v4l/by-id/
./venv/bin/python tools/cam_stream.py
```

Open `http://<pi-ip>:8080` from a device that can reach the Pi. `hostname -I` shows the Pi's addresses. Press `Ctrl+C` in the Pi terminal to stop the preview. Then run the detector with:

```bash
cd ~/medibot
./venv/bin/python vision/robot_eye.py
```

Run one viewer at a time. Both use the same camera and port 8080. If a replacement webcam has a different path, update `CAM` in the viewer you are using. The previews listen on all network interfaces, so run them on a trusted network.

## Connect from Windows

Double-click `Connect-Medibot.cmd`. It finds the Pi over the USB-C cable or Wi-Fi by itself and opens the Pi terminal.

| Run | What it does |
|---|---|
| `Connect-Medibot.cmd` | Tries USB-C, then `medibot.local` on Wi-Fi, for 90 s |
| `Connect-Medibot.cmd 10.42.0.23` | Also tries that IP (from the phone hotspot's device list) |
| `Connect-Medibot.cmd --check` | Only checks the connection and the Pi's identity |

The Pi's host key is pinned, so the script refuses to talk to a different device. If `%USERPROFILE%\.ssh\medibot_ed25519` exists, it logs in with the key; otherwise it asks for the password.

For `medibot.local` to work over Wi-Fi, install mDNS on the Pi once: `sudo apt install avahi-daemon`.

## Change Wi-Fi on the Pi

| Command | What it does |
|---|---|
| `sudo medibot-wifi` | Add a network or change its password. Earlier networks stay saved. |
| `sudo medibot-wifi --list` | Show saved networks |
| `sudo medibot-wifi --forget` | Remove a saved network |

Run it from the USB-C connection, because changing Wi-Fi drops a Wi-Fi SSH session. If `netplan apply` fails, the old settings come back.

## Pi ↔ ESP32 link

USB cable from the Pi to the ESP32 **Type-C UART** port, 921600 baud. Every message is one text line with a checksum:

```
$VEL,42,250,-500*1A2B
 type seq fields  CRC-16/CCITT
```

| Pi → ESP32 | Meaning |
|---|---|
| `HB` | Heartbeat every 100 ms. No heartbeat for 300 ms → ESP32 cuts the motors |
| `PING t` | Round-trip time check |
| `STOP` | Stop driving |
| `MOTOR 0/1`, `SERVO 0/1` | Enable drive motors / servos |
| `VEL v w` | Drive: mm/s and mrad/s |
| `FOLLOW speed` | Line following on the ESP32 |
| `TURN deg×10 speed` | Exact turn using the IMU |
| `ARM L/R yaw sh el wr grip ms` | Arm angles in deg×10, move time in ms |
| `ZERO` | Reset encoders and heading |

| ESP32 → Pi | Meaning |
|---|---|
| `ACK seq code` | 0 OK · 1 bad args · 2 unknown · 3 busy · 4 E-stop · 5 disabled |
| `TEL` (50 Hz) | Time, 4 encoders, line bits, heading, 8 ultrasonics, battery, flags, last heartbeat |
| `EVT name arg` | `BOOT`, `HB_TIMEOUT`, `HB_OK`, `ESTOP`, `TURN_DONE`, `ARM_DONE` |
| `PONG` | Answer to `PING` |

Every command gets an ACK; without one the Pi resends the same seq up to 3 times. The ESP32 runs a repeated seq only once. Lost telemetry is counted from seq gaps.

| File | Job |
|---|---|
| `link/protocol.py` | Frame encode / decode, checksum, telemetry parsing |
| `link/esp_link.py` | `EspLink`: serial port, heartbeat, ACK + retry, stats, events; `FakeEsp` simulates the ESP32 |
| `firmware/medibot_link/` | ESP32 side: `link_core.h` (same protocol in C++), `medibot_link.ino` |
| `tools/link_monitor.py` | Live dashboard + JSON API |
| `tests/test_link.py` | 11 tests, including the C++ firmware code compiled and checked against Python |

```
venv/bin/python tools/link_monitor.py               # real ESP32, dashboard on http://medibot.local:8081
venv/bin/python tools/link_monitor.py --port fake   # simulated ESP32
venv/bin/python tools/link_monitor.py --check 3     # health report, exit code 0 = healthy
venv/bin/python -m pytest -q tests/test_link.py
```

| Endpoint | Returns |
|---|---|
| `GET /` | Live dashboard: health, flags, line sensor, encoders, ultrasonics, battery, events, STOP button |
| `GET /api/telemetry` | Latest ESP32 data |
| `GET /api/health` | `ok` + list of problems (200 healthy, 503 not) |
| `GET /api/status` | Port, round trip, frame and error counters |
| `GET /api/events` | Last 200 events |
| `POST /api/stop`, `POST /api/ping` | Stop the robot / measure round trip |
