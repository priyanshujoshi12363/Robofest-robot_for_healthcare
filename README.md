# MEDIBOT X1 — Autonomous Healthcare Delivery Robot

Robofest Gujarat 6.0 · Track A: *Robots for Healthcare*

MEDIBOT X1 drives through hospital corridors on its own, finds medicine bottles on the floor, picks them up with one of its two arms and delivers them to the right patient room while avoiding infection zones. It is fully autonomous and parks inside a 30 × 30 × 30 cm box.

![MEDIBOT X1](cad/images/design_iso.png)

| Front | Right |
|---|---|
| ![front](cad/images/design_front.png) | ![right](cad/images/design_right.png) |

| Top | Rear |
|---|---|
| ![top](cad/images/design_top.png) | ![rear](cad/images/design_rear.png) |

---

## CAD

| File | What it is |
|---|---|
| [`cad/MEDIBOT_Floor_Reach.FCStd`](cad/MEDIBOT_Floor_Reach.FCStd) | The design — all printed parts, assembled |
| [`cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd`](cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd) | Same, with servos, Raspberry Pi, ESP32, LiDAR, cameras, battery, motors and wheels |

Open in FreeCAD 1.x.

![with electronics](cad/images/robot_iso.png)

---

## The robot

| Part | What it is |
|---|---|
| **Base** | Deck with 4 × Vega 12 V 200 rpm gear motors in printed clamps, 4 wheels, skid steering |
| **Tower** | Central column with an electronics shelf, LiDAR on top and the Pi Camera 3 on the front |
| **2 arms** | Left + right floor-reach arms, 5 servos each: base yaw, shoulder, elbow (MG996R), wrist, gripper (MG90S) |
| **Gripper** | V-thumb palm with a cable-driven finger and a camera; the wrist keeps the bottle level |
| **Sensors** | LiDAR, Pi Camera 3, 2 gripper cameras, 8 ultrasonic modules, RLS-08 line sensor |

### Pick and carry

The arm unfolds forward, closes the finger on the bottle, lifts it with the palm level and carries it to the side.

| Grip | Carry |
|---|---|
| ![grip](cad/images/pick_grip.png) | ![carry](cad/images/pick_carry.png) |

Joint angles (mechanical, from a straight forward arm): park shoulder +148°, elbow −154°, wrist +6°; ready pose +75° / −115° / +40°. Upper arm 144 mm, forearm 166 mm.

---

## The arm

![left arm](cad/images/left_arm_printed_parts.png)

- **Forearm in 2 halves** (A inner, B outer) bolted with 2 × M3 × 25 through internal bosses, so each half prints flat.
- **Ball bearings on every non-motor joint:** MR85ZZ shoulder, MR105ZZ elbow, MR63ZZ wrist.
- **Printed bearing pins, snap clips and inner-race shims.** The elbow pin is glued into the forearm lug.

![arm with pins](cad/images/left_arm_with_pivot_pins.png)

---

## Print files

Load as they are, do not rotate, 100 % scale, PETG.

| Zip | Contents |
|---|---|
| [`cad/MEDIBOT_FINAL_LEFT_ARM.zip`](cad/MEDIBOT_FINAL_LEFT_ARM.zip) | 18 STLs — left arm |
| [`cad/MEDIBOT_FINAL_RIGHT_ARM.zip`](cad/MEDIBOT_FINAL_RIGHT_ARM.zip) | 18 STLs — right arm |
| [`cad/MEDIBOT_FINAL_BODY.zip`](cad/MEDIBOT_FINAL_BODY.zip) | Base plate, tower, shelf, tower top plate |
| [`cad/MEDIBOT_FINAL_WHEEL_MOTOR_CLAMPS.zip`](cad/MEDIBOT_FINAL_WHEEL_MOTOR_CLAMPS.zip) | 4 motor / wheel clamps |

![print parts](cad/images/left_arm_print_parts.png)

| Setting | Parts |
|---|---|
| 4 walls, 40 % infill | Structure: base, tower, arm base, shoulder, plates, forearm, palm, clamps |
| 100 % infill, 0.12 mm layers | Pins, clips, shims, cable drum |
| Brim | Upper spacers, palm, forearm B, pins |
| Tree supports | Arm base, yaw shoulder, forearm A/B, palm |

---

## Hardware

| Item | Qty |
|---|---|
| MG996R servo | 6 |
| MG90S servo | 4 |
| MR85ZZ bearing (5 × 8 × 2.5) | 2 |
| MR105ZZ bearing (5 × 10 × 4) | 2 |
| MR63ZZ bearing (3 × 6 × 2.5) | 2 |
| M3 × 25 bolt + nut | 4 |
| Extension spring ≥ 61 mm eye-to-eye, ≥ 21 N | 2 |
| Raspberry Pi 5, ESP32-P4, PCA9685, 2 × Cytron MDD3A, 3S3P Li-ion pack, buck converters, LiDAR, Pi Camera 3, 8 ultrasonics, RLS-08 | 1 set |

Details: [`cad/Assembly.txt`](cad/Assembly.txt) · [`cad/Current_Electronics.txt`](cad/Current_Electronics.txt)

---

## Wiring

Full pin map: [`06_electronics/PIN_MAP.md`](06_electronics/PIN_MAP.md) · firmware pins: [`06_electronics/esp32/pins.h`](06_electronics/esp32/pins.h)

![signal wiring](06_electronics/wiring_signals.png)

![power wiring](06_electronics/wiring_power.png)

---

## Raspberry Pi code

[`05_pi/`](05_pi) runs on the Pi (Ubuntu Server 24.04) at `/home/ubuntu/medibot`.

| File | Job |
|---|---|
| `vision/robot_eye.py` | YOLOv8n (NCNN, ~27 ms per frame), QR / ArUco room markers, red infection zones, line position and the mission state preview, streamed to `http://<pi>:8080` |
| `tools/cam_stream.py` | Plain webcam stream on `http://<pi>:8080` |
| `requirements.txt` | Python packages: `python3 -m venv venv && venv/bin/pip install -r requirements.txt` |
| `Connect-Medibot.cmd`, `watch_medibot.ps1`, `enable_usb_ssh.sh`, `enable_windows_pi_sharing.ps1`, `medibot-wifi` | Connect to the Pi over USB, Ethernet or Wi-Fi (`ssh ubuntu@medibot.local`) |

More: [`05_pi/README.md`](05_pi/README.md)
