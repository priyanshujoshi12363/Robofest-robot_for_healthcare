# MEDIBOT X1 — Autonomous Healthcare Delivery Robot

Robofest Gujarat 6.0 · Track A: *Robots for Healthcare*

MEDIBOT X1 drives through hospital corridors on its own, finds medicine bottles on the floor, picks them up with one of its two arms and delivers them to the right patient room while avoiding infection zones. It is fully autonomous and parks inside a 30 × 30 × 30 cm box.

![MEDIBOT X1 Floor Reach](cad/images/design_iso.png)

| Front | Right |
|---|---|
| ![front](cad/images/design_front.png) | ![right](cad/images/design_right.png) |

| Top | Rear |
|---|---|
| ![top](cad/images/design_top.png) | ![rear](cad/images/design_rear.png) |

CAD: [`cad/MEDIBOT_Floor_Reach.FCStd`](cad/MEDIBOT_Floor_Reach.FCStd) (printed parts) · [`cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd`](cad/MEDIBOT_Floor_Reach_With_Electronics.FCStd) (with servos, Pi, LiDAR, cameras, battery)

![with electronics](cad/images/robot_iso.png)

---

## The robot

| Part | What it is |
|---|---|
| **Base** | 4-wheel skid-steer deck, 4 × Vega 12 V 200 rpm gear motors in printed clamps, 70 × 20 mm wheels |
| **Tower** | Central column with an electronics shelf, LiDAR on top and the Pi Camera 3 on the front |
| **2 arms** | Left + right floor-reach arms, each 5 servos: base yaw, shoulder and elbow (MG996R), wrist and gripper (MG90S) |
| **Gripper** | V-thumb palm with a cable-driven finger and a camera; the wrist keeps the bottle level |
| **Sensors** | LiDAR, Pi Camera 3, 2 gripper cameras, 8 ultrasonic modules (2 per side), RLS-08 line sensor |

### Pick and carry

The arm unfolds forward, closes the finger on the bottle, lifts it with the palm level and carries it to the side.

| Grip | Carry |
|---|---|
| ![grip](cad/images/pick_grip.png) | ![carry](cad/images/pick_carry.png) |

Joint angles (mechanical, from a straight forward arm): park shoulder +148°, elbow −154°, wrist +6°; ready pose +75° / −115° / +40°. Upper arm 144 mm, forearm 166 mm. Animation: open `cad/anim_floor_reach.FCMacro` in FreeCAD (Macro → Macros → Execute).

---

## The arm

![left arm printed parts](cad/images/left_arm_printed_parts.png)

Print-optimised version:

- **Forearm split in 2 halves** (A inner, B outer) joined by 2 × M3 × 25 through internal bosses plus the elbow and wrist pivots. Each half prints lying flat.
- **Ball bearings on every non-motor joint side:** MR85ZZ (shoulder), MR105ZZ (elbow), MR63ZZ (wrist), pressed into seats 0.1 mm over size.
- **Printed bearing pins, snap clips and inner-race shims** instead of loose bolts. The elbow pin is glued into the forearm lug (the elbow servo sits 0.9 mm behind it).
- Every STL is saved in its best print orientation.

![left arm with pivot pins](cad/images/left_arm_with_pivot_pins.png)

![print parts](cad/images/left_arm_print_parts.png)

---

## Print files

All in [`cad/`](cad). Load STLs as they are, do not rotate, 100 % scale, PETG.

| Zip | Contents |
|---|---|
| `MEDIBOT_FINAL_LEFT_ARM.zip` | 18 STLs — left arm |
| `MEDIBOT_FINAL_RIGHT_ARM.zip` | 18 STLs — right arm (mirror of the left) |
| `MEDIBOT_FINAL_WHEEL_MOTOR_CLAMPS.zip` | 4 STLs — motor / wheel clamps |
| `PETG_Remaining_Chassis_7_STLs.zip` | Tower, shelf, top plate (+ the 4 clamps again — print them once) |
| `MEDIBOT_Floor_Reach_28_STLs.zip` | Original full set, including the base plate |

| Setting | Parts |
|---|---|
| 4 walls, 40 % infill | Structure (arm base, shoulder, plates, forearm, palm, clamps) |
| 100 % infill, 0.12 mm layers | Pins, clips, shims, cable drum |
| Brim | Upper spacers (standing tubes), palm, forearm B, pins |
| Tree supports | Arm base, yaw shoulder, forearm A/B, palm only |

---

## Hardware to buy (both arms)

| Item | Qty | Use |
|---|---|---|
| MR85ZZ bearing (5 × 8 × 2.5) | 2 | Shoulder, passive side |
| MR105ZZ bearing (5 × 10 × 4) | 2 | Elbow, passive side |
| MR63ZZ bearing (3 × 6 × 2.5) | 2 | Wrist, passive side |
| M3 × 25 bolt + nut | 4 | Forearm halves |
| MG996R servo | 6 | Base yaw, shoulder, elbow × 2 arms |
| MG90S servo | 4 | Wrist, gripper × 2 arms |
| Extension spring ≥ 61 mm eye-to-eye, ≥ 21 N | 2 | Shoulder assist (see `cad/Assembly.txt`) |

Full electronics list: `cad/Current_Electronics.txt` · assembly notes: `cad/Assembly.txt` · shopping list: `cad/RoboFest_10_Day_Shopping_List_Final.pdf`.

---

## Electronics

| Board | Job |
|---|---|
| Raspberry Pi 5 (4 GB, Ubuntu Server 24.04) | Vision, mapping, decisions |
| ESP32-P4 | Motors, servos, sensors, safety stop, watchdog |
| PCA9685 | 10 servo channels |
| 2 × Cytron MDD3A | 4 drive motors |
| 3S3P Li-ion 11.1 V 10 Ah | Power, through fuses, main switch and E-stop |
| XL4015 5.1 V / 300 W 6 V bucks | Pi supply / servo supply |

---

## Software

[`05_pi/`](05_pi) runs on the Pi at `/home/ubuntu/medibot`:

- `tools/cam_stream.py` — plain webcam stream on `http://<pi>:8080`.
- `requirements.txt` — Python packages for the Pi (`python3 -m venv venv && venv/bin/pip install -r requirements.txt`).
- `vision/robot_eye.py` — live YOLOv8n (NCNN, 320 px, ~27 ms per frame on the Pi 5), QR / ArUco room markers, red infection-zone mask, line position and a preview of the mission state machine, streamed to `http://<pi>:8080`.
- `Connect-Medibot.cmd`, `watch_medibot.ps1`, `enable_usb_ssh.sh`, `medibot-wifi` — connect to the Pi over USB, Ethernet or Wi-Fi (`ssh ubuntu@medibot.local`).
- See [`05_pi/README.md`](05_pi/README.md).

[`04_ml/`](04_ml) — PC side: export YOLO to NCNN for the Pi, later fine-tune on real bottle photos.

---

## Folder map

| Folder | Contents |
|---|---|
| `cad/` | Current design: FreeCAD files, print zips, assembly notes, split / pin / bearing scripts, animation |
| `cad/images/` | Photos of the current robot |
| `03_docs/` | Competition rules (`ViewFile.pdf`), submission checklist, reference links |
| `04_ml/` | YOLO export |
| `05_pi/` | Raspberry Pi software and connection tools |

## Open items

- Measure a real MG90S and the bottles, then confirm the gripper fit.
- Check the gripper cable route inside the forearm against the 2 internal bolt bosses.
- Fine-tune YOLO on ~300 photos of the real medicine bottles.
- Write the ESP32 firmware and the Pi ↔ ESP32 serial link.
