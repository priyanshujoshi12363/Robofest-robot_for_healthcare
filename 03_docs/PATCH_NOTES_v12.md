# Patch notes - v10 to v12: slope arm, bay door on a bottom axle, separate arm file

v12 is the current model. It is built from v7 by `macros/build_v12.py`, which
chains `build_v11.py`, `build_v10.py` and `build_v9.py`.

## Files

| File | What it is |
|---|---|
| `RobofestHealthcareBot_v12_FULL.FCStd` / `.step` | **The whole robot**, arm parked. Open this one. |
| `RobofestHealthcareBot_v12.FCStd` / `.step` | The robot with only the inclined arm base on the slope (no arm). |
| `RobofestArm_v12.FCStd` / `.step` | The arm on its own. `Arm_Live` is the arm on a ghost of the robot. `Stage_1` to `Stage_7` show rest, unfold, pick L/R/F, lift and drop, side by side. |
| `macros/play_arm_v12.FCMacro` | Open the arm file, then run this. `Arm_Live` plays the full pick-and-store cycle. |
| `RobofestHealthcareBot_v12_PRINT.FCStd` / `.step` | Only the printed parts, hollowed and pocketed. |
| `print/stl/`, `print/stl_split_220/`, `print/PRINT_LIST.md` | STLs (all watertight) and the part list. |
| `RobofestHealthcareBot_v11_LITE.FCStd` | Light file (outer printed parts only) for slow PCs. |

## What changed

### v10: front slope
- The top-front corner of the body is cut to a 20.6 deg slope. The arm base sits in it.
- The front camera is recessed into the face just under the slope.
- The front storage was a clear cage sticking out of the front. **It was rejected and removed in v11.**

### v11: storage back inside the body
- The medicine bay is the v7 bay again: inside the body, with a clear window, load cell and bay camera.
- **The door now hinges on a bottom axle.** An MG90S on the right end of the axle tilts the top of the door out 40 deg.
- The arm drops the pack onto the tilted door. The pack slides down to the bay floor and tips in when the door closes.
- The old side hinges, handle, lock servo and door switch are removed. The servo holds the door shut.
- The door is 6 mm narrower on the right, which makes room for the servo clear of the front wheel.

### v12: inclined arm base, separate arm file
- **Base:** a ring set into the slope, its face parallel to the slope. The J1 MG996R axis is square to the slope, so the arm turns on the incline.
- **Rest:** the arm parks folded to the **right**, lying flat over the top. Folded to the left, the tilt swung the forearm down the slope and out of the cube.
- **Gripper:** points straight down for every floor pick. On side picks it leans about 20 deg front-to-back, because the base is tilted and there is no wrist-roll joint. For the bay drop it is tipped toward the open door.
- **Forearm:** the cranked forearm holds the elbow from the horn side only, so it can fold flat beside the upper arm.
  - The horn plate is now 5 mm thick and r12, with 4 x M3 holes for a 25T aluminium horn.
  - The web is wider.
  - The unused elbow idler bush (`Arm_Idler3`) is removed.
- **Arm structure upgrade (arm only; base, slope and body untouched):**
  - Upper arm and forearm are **closed box sections**: 2.5 mm top and bottom walls between the side plates. The walls start 21 mm from the near joint, outside the swing circle of that servo's tabs.
  - The side plates are **X-braced** (3 mm ribs) instead of open windows.
  - **Gussets** fill the inside corners of every servo clamp's end web.
  - Outer size is unchanged, so the fold, rest pose and cube fit are the same.
  - Weight: upper arm 23.6 -> 31.7 cm3, forearm 26.6 -> 49.0 cm3 of PETG.
  - Shoulder and wrist were already double-shear (plates both sides). The elbow stays single-sided so the arm can fold flat; it uses the 5 mm plate and alu horn instead.
- **Front camera fascia is printed.** The v7 strip was two halves with an open gap at the camera.
  - It is now one piece with a square lens window (bezel + 0.3 mm) and the two LED holes.
  - 4 x M2 standoffs on the back take the Pi Camera Module 3 board (21 x 12.5 mm hole pattern).

## Arm: 4 x MG996R + DS3218MG (elbow, 270 deg)

| Joint | Range used | Limit |
|---|---|---|
| J1 base (on the slope) | -175.8 .. 0 | 180 |
| J2 shoulder | 0 .. 70 | 180 |
| J3 elbow (DS3218MG) | -92 .. 176 | 270 |
| J4 wrist | -108.5 .. 15 | 180 |
| J5 gripper | gear-coupled jaws, TPU pads | |

Links: upper arm 95 mm, forearm 140 mm (57 mm crank), wrist to grip 94 mm.

### Pick points (grip centre, Z 15 mm above the floor)

| Pick | Position |
|---|---|
| Left | 45 mm out from the left wheels |
| Right | 60 mm out, behind the front-right wheel |
| Front | 84 mm in front of the bumper |

Drop point: over the open door.

## Still to add

- **J1 base servo mount.** The servo sits in a clearance pocket under the slope; nothing clamps its tabs. It needs a printed cradle under the slope.
- **Door servo (MG90S) mount.** It sits in a pocket in the front face; nothing clamps it. It needs a small printed bracket.

Both are on the base/body, which was left unchanged on purpose in this round.

## Checks (v12)

- **Parked size:** 268.0 x 282.0 x 293.7 mm, inside the 30 cm cube.
- **LiDAR:** scan plane Z 269-279 is clear all round when parked.
- **Collisions:** full cycle (park > unfold > pick L/R/F > lift > drop in bay, x3 > park), 33 moves x 11 steps = 363 poses, swept with the door open. **0 clashes**: arm vs robot, and arm vs itself.
- **Static checks:** no clashes between moved parts, re-run cables or new parts. No invalid shapes.
- **Print set:** 43 STL files, 0 invalid, all watertight.
