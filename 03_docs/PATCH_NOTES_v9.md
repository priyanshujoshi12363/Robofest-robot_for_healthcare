# Patch notes - v9: top half rebuilt around a 5-DOF arm

v9 starts from v7. The bottom half is unchanged: mecanum chassis, motors,
battery, power deck, the front medicine bay with its door, and the sensors.
The top half was redesigned so the arm can pick meds off the floor on **either
side** and put them in a tray. (The v8 swing arm is superseded.)

## Layout

| Zone | v9 |
|---|---|
| Front-top | **Top-loading tray**: 96 x 70 x 36 mm inside, long axis front-to-back, ribbed floor. Flip-up lid hinged at the front edge, which the arm opens. |
| Centre-top | **Arm turntable**. The J1 MG996R hangs under the top cap with its shaft up through it. |
| Rear-top | **LiDAR**, 72 mm further back and 30 mm higher on a hollow printed riser. Scan plane is now Z 263-273. |
| Under the cap | Mic array moved to rear-right, speaker to front-left (both with cap grilles). New: PCA9685 servo driver, 6 V / 10 A arm buck (rear-left). |
| Left side | Front ultrasonic moved up over the front wheel; rear one moved 8 mm back. This clears the parked arm. |

## Arm: 5 x MG996R

| Joint | Range used |
|---|---|
| J1 base yaw | -180 (left) to -90 (front, tray) to 0 (right) |
| J2 shoulder | +2 to +116 |
| J3 elbow | -84 to -136 |
| J4 wrist pitch | 0 to -78 |
| J5 gripper | gear-coupled jaws, 6 to 32 mm opening, TPU pads |

Links: upper arm 130 mm, forearm 120 mm, wrist to grip centre 94 mm. The gripper
carries a 25 x 24 mm camera, and its body is turned 90 deg so the wide side runs
along the robot when the arm hangs there.

**Reach:** the floor 30-35 mm beyond either side (grip centre X 5 / X 295,
Z 15), and the tray.

**Park:** turned left, upper arm raised 11 deg over the cap, forearm and gripper
hanging down the left side between the wheels. Gripper bottom is 30 mm above
the ground.

## Checks

- Full cycle swept in 11 steps per move with the tray lid open, 31 moves:
  park, pick left, tray, pick right, tray, park. **Collision-free.** The check
  covers the arm against every robot part and arm part against arm part.
  Joint-space waypoints take the gripper up and over the cap edge.
- Moved parts and the re-run cables (LiDAR USB, mic, speaker, left ultrasonics,
  encoder FL) touch nothing they didn't touch in v7.
- Parked envelope: **267.6 x 268.0 x 287.7 mm**, inside the 300 mm cube. The
  cube applies parked only; the arm reaches outside it while working.
- LiDAR scan plane: clear over the full 360 deg when parked. The arm blocks
  part of it while working; the robot is stationary then.
- Invalid shapes: none. 249 solids.

## Things to know

- **Shoulder torque:** worst case is the arm stretched horizontal, holding a
  30 g pack: about 7 kg-cm. An MG996R gives about 11 kg-cm at 6 V, so there is
  1.5x margin there, and more in the real pick poses (arm mostly vertical).
  Run the servos at 6 V, not 4.8 V.
- **Power:** five MG996Rs can pull 10 A+ at stall, so they get their own
  6 V / 10 A buck (`Buck_6V_Arm`), not the 3 A servo buck.
- **Tray lid:** there is no lid motor. The arm flips it open with the gripper
  and pushes it shut.
- Pack size the gripper is set up for: 18 x 22 x 40 mm, 30 g.

## Files

- `01_cad_design/RobofestHealthcareBot_v9.FCStd` / `.step`
- `01_cad_design/RobofestHealthcareBot_v9_PRINT.FCStd` / `.step` and
  `01_cad_design/print/`: 44 STLs plus half-shells for 220 mm beds; all 50
  watertight. See `print/PRINT_LIST.md`.
- `01_cad_design/macros/build_v9.py` and `macros/make_printable.py`
- Renders: `02_images/v9/`
