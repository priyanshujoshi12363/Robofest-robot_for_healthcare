# RobofestHealthcareBot — v2 patch notes

**In:**  `RobofestHealthcareBot_fixed.FCStd` (285 × 270 × 288 mm)
**Out:** `RobofestHealthcareBot_v2.FCStd` + `RobofestHealthcareBot_v2.step`

Object count unchanged at **52**. Nothing deleted — the green cross was
repurposed into the camera mount plate, same as the stray camera was repurposed
in the previous round.

---

## The problem this fixes

The pan-tilt camera stood on the top plate directly in front of the LiDAR, and
six of its parts sat inside the scan plane (Z 242–262):

| Part | Blocked bearing |
|---|---|
| `YokeBridge` | −16.1° … +16.0° |
| `CameraBody` | −13.7° … +13.7° |
| `PanServoBase` | −13.1° … +13.1° |
| `TiltYokeL` / `TiltYokeR` | ±10–16° |
| `CamLensRing` | −2.7° … +2.7° |

Net: a **32.5° blind wedge pointing dead ahead**, so the LiDAR scanned 327° of
360°. Because the wedge is fixed to the chassis it never sweeps — an obstacle
directly in front stays invisible for the whole approach. The gap is 583 mm wide
at 1 m and 1166 mm at 2 m, i.e. wide enough to lose a person or a doorway.

---

## Bounding box: before → after

| Axis | Before | After | Margin to 300 mm |
|---|---|---|---|
| X (width) | 285.00 | **285.00** | 15.0 mm |
| Y (length) | 269.98 | **276.00** | 24.0 mm |
| Z (height) | 288.00 | **268.00** | **32.0 mm** (was 12.0) |

Height margin nearly tripled and the robot now sits inside Concept v1's stated
240–280 mm band. Length grew 6 mm as the camera now protrudes from the front face.

---

## Changes

**1. Camera moved off the roof onto the front face.** The ten head parts
(`PanHorn`, `YokeBridge`, `TiltYokeL/R`, `TiltAxle`, `TiltGear`, `TiltServo`,
`CameraBody`, `CamLens`, `CamLensRing`) translated (0, −42, −84) into the slot the
green cross used to occupy. The camera now sits at X[132,168], Z[172,204], looking
forward, recessed 10 mm into the front shell and standing 24 mm proud of it.

**2. `PanServoBase` rebuilt as a front bracket.** Was a 16 mm pedestal on the top
plate; now a 40 × 24 × 12 mm shelf at X[130,170], Y[10,34], Z[148,160], sitting
directly on top of the medicine-bay bezel.

**3. Green cross removed → camera mount plate.** `MedicalCross` reshaped to a
48 × 4 × 55 mm plate at X[126,174], Z[149,204] and recoloured dark grey
(`#2e2e33`). Tree label is now **CamMountPlate**. This also brings the front face
in line with Concept v1, which has no cross.

**4. LiDAR untouched.** It was already correctly placed — dead centre at
X 150 / Y 150, scan origin on the rotation axis. The obstruction was never the
LiDAR's position, so it did not move.

---

## Verification

- **Scan plane Z 242–262 contains no parts at all.** Blind arc **0°** — a clean
  360° scan. Confirmed by re-testing every solid's Z overlap against the rotor.
- Bounding box **285 × 276 × 268 mm** — legal on all three axes.
- Roof is now LiDAR-only: tallest parts are `LidarTop` 268, `LidarRotor` 262,
  `LidarBase` 242, then `TopCap` at 228.
- Camera slot clearances: 1.0 mm to the LED bar above, 0.0 mm (flush seating) to
  the bay bezel below, 38.0 mm to each ultrasonic housing either side.
- Interference sweep on all moved parts: only `CameraBody` ↔ `BodyShellCurved`
  (1056 mm³, the intended recess) and `CamMountPlate` ↔ `BodyShellCurved`
  (20 mm³, the plate seating against the shell's corner radius). Nothing else.

---

## Trade-offs accepted

- **The camera can no longer look backwards.** Concept v1 describes it as an
  "upward & 360° camera". Front-face mounted, it keeps tilt and roughly ±90° of
  pan. Every scored task is in front of the robot, so this was judged worth the
  clean LiDAR scan.
- **The camera is now the front-most part** at Y 4, about 6 mm ahead of the front
  tyres. It is exposed in a head-on collision. A bumper or a deeper recess would
  fix this if it matters.
- Camera height dropped 288 → 204 mm. For reading a door sign at 1.5 m from 1 m
  away this changes the up-tilt from 50.5° to 52.8° — negligible.

## Still outstanding (not touched in this round)

- **The medicine bay is still fake.** `StorageBezel` is a flat frame on a solid,
  unbroken front face; `StorageBackWall` and the three `SlotDivider`s are sealed
  inside the body, unreachable. Nothing can be loaded or delivered. This is the
  30 pts/item task and is the single most important thing left to fix.
- No medicine slots or vials modelled.
- Wheels are 120 mm smooth spoked cartwheels standing 42.5 mm proud of the shell
  each side — they alone set the 285 mm width. Concept v1 shows knobby all-terrain
  tyres tucked close to the body.
- Six parts remain unpaired about the centreline: `SidePanel` (right flank only),
  `PowerButton` / `PowerHousing` (rear, off-centre), `TiltServo` / `TiltGear`
  (offset 23 mm — mechanically correct for a real pan-tilt), `MainController`
  (2.5 mm).
- `DownCamera2` is buried at Z 76–88 behind the front face and cannot see the floor.
- Still a massing/layout model — blocks and cylinders, no fasteners, wall
  thicknesses or tolerances.
