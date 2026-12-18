# MEDIBOT X1 main program (`robot/`)

One program runs the whole robot on the Raspberry Pi 5. Every pin, port and angle lives in `settings.py`. Fill in the names in `FILL_TOMORROW`; the rest of the code does not need to change.

## Run

```bash
cd ~/medibot
./venv/bin/python robot/main.py --check
./venv/bin/python robot/main.py --fake --seconds 20
./venv/bin/python robot/main.py
```

| Option | What it does |
|---|---|
| `--check` | Reads each sensor once (4 ultrasonic, RLS-08, LiDAR) and opens each of the 3 cameras one at a time |
| `--fake` | Runs the full mission with simulated sensors and a fake ESP32, to check the logic |
| no option | Real robot |

## Flow

```text
CRUISE  (main camera)
  every loop: 4 ultrasonic + LiDAR + RLS-08 + main camera
  path priority:
    1. obstacle closer than STOP_MM   -> turn on the spot toward the freer side
    2. infection zone ahead (Mirage / red) -> steer away from it
    3. line seen on RLS-08            -> follow it
    4. no line                        -> drive on LiDAR free space, keep off walls
  medicine seen 3 frames in a row     -> STOP, pick the arm:
    left third of image -> LEFT arm, right third -> RIGHT arm, centre -> random

PICK    (that arm's camera, main camera closed)
  gripper open, base to "forward"
  centre the bottle with the base servo, lower shoulder and elbow in small steps,
  wrist keeps the bottle centred vertically, stop when the bottle is GRIP_BOX_HEIGHT_PX tall
  close gripper, lift, check the bottle is still in view, read the label (room)
  out of reach -> nudge the robot forward and try again

CARRY   (main camera again)
  same path rules, drive toward the room marker when it is seen

PLACE   base forward, lower, open gripper, home, back to CRUISE
```

## Servo limits (from the team)

| Joint | Home | Range |
|---|---|---|
| Base | 90 | 0 = forward, 180 = behind |
| Shoulder | 60 | 45 to 150 |
| Elbow | 60 | 60 to 0 |
| Wrist | 0 | 0 to 90 |
| Gripper | open 0 | 0 to 90 (closed) |

These are the left arm angles. The right arm always uses the opposite angle, 180 minus the left one, worked out in `settings.py`.

The code clamps every command to these limits before sending it to the ESP32.

## Motors

One motor driver: M1A/M1B = left side (front and rear motors together), M2A/M2B = right side. The Pi sends `DRIVE,<M1 %>,<M2 %>` (-100 to 100). If a side runs backwards, set `invert_left` or `invert_right` in `settings.py`.

## Still to do

| Item | Needs |
|---|---|
| GPIO library for ultrasonic and RLS-08 | Pi online, then `sudo apt install python3-lgpio`, then `./venv/bin/pip install lgpio` or a venv with system packages |
| HC-SR04 echo pins | 5 V echo needs a divider (1 k + 2 k) before the Pi pin |
| ESP32 firmware pins | `firmware/medibot_link/medibot_link.ino`: `M1A M1B M2A M2B` motor pins and the `CH` table of PCA9685 channels (left arm 0-4, right arm 5-9; only right base 5 is confirmed) |
| Mirage zone model | model file path in `MIRAGE_MODEL` and its output format; until then red floor colour is used |
| Medicine model | class names in `MEDICINE_CLASSES` (now COCO bottle and cup) |
