# RobofestHealthcareBot — patch notes

**In:**  `RobofestHealthcareBot.FCStd` (285 × 250 × 296 mm, 8 defects)
**Out:** `RobofestHealthcareBot_fixed.FCStd` + `RobofestHealthcareBot_fixed.step`

Object count unchanged at **52**. All 17 material colours preserved. Nothing was
deleted — the stray camera was repurposed rather than removed, so the document
structure is identical and nothing else could break.

---

## Bounding box: before → after

| Axis | Before | After | Margin to 300 mm |
|---|---|---|---|
| X (width) | 285.00 | **285.00** | 15.0 mm |
| Y (length) | 250.00 | **270.00** | 30.0 mm |
| Z (height) | 296.00 | **288.00** | **12.0 mm** (was 4.0) |

Height margin tripled. Length grew 20 mm as the price of separating the tyres —
still 30 mm inside the cube.

---

## Changes

**1. LiDAR centred.** `LidarBase` / `LidarRotor` / `LidarTop` moved −40 mm in X.
Stack centre is now exactly X = 150, so the scan origin sits on the rotation axis.

**2. Stray camera repurposed → green medical cross.** `DownCamera` was floating in
open air off the right flank. Its shape was replaced with a 48 × 48 mm cross (16 mm
arms) centred at X = 150, Z = 177, standing 4 mm proud of the front face, and its
material swapped to the same green (`#33a640`) already used on the sensor rings.
Its tree label is now **MedicalCross**.

**3. Front down-camera centred.** `DownCamera2` moved (−20, 0, −22) → X[138, 162],
Z[76, 88]. On the centreline, and clear of the storage bay below it.

**4. Front ultrasonics repositioned.** Both housings and sensors moved ±4 mm in X
and −5 mm in Z so they flank the cross at matching height and no longer clip the
storage bezel. `USHousingL` X[58, 94] mirrors `USHousingR` X[206, 242] exactly.

**5. Power button moved to the rear.** It was the only unpaired object on the front
face. Moved +238 mm in Y onto the back panel, bottom right. The front is now
symmetric with no exceptions.

**6. LED bar lifted.** Rebuilt at X[95, 205], Z[205, 213] — above the cross, below
the top cap, no longer intersecting the bezel.

**7. Storage bay rebuilt.** Bezel is now a proper 7 mm frame at X[85, 215], Z[90, 148];
back wall X[88, 212]; three dividers trimmed to **Y[34, 60]** so they sit *inside*
the bay instead of passing 32 mm through the back wall. Four compartments of roughly
30 × 48 × 26 mm.

**8. Wheelbase opened up.** Front axle group (wheels, motors, shocks) −15 mm in Y,
rear axle group +15 mm. Wheelbase 120 → **150 mm**, tyre-to-tyre gap **0 → 30 mm**.
Wheels stay 120 mm; ground clearance stays 48 mm.

**9. Camera head lowered 8 mm.** `CameraBody`, `CamLens`, `CamLensRing`, `TiltAxle`,
`TiltGear`, `TiltServo` dropped 8 mm; the tilt yokes were rebuilt to Z[248, 284] to
match. Top of the robot 296 → 288 mm.

---

## Verification run on the packaged file

The checks below were run by unzipping the finished `.FCStd` again and re-reading
every BREP from scratch — not on the in-memory model.

- Bounding box **285 × 270 × 288 mm** — legal on all three axes.
- Front face: every part is either centred on X = 150 or has an exact mirror twin.
- LiDAR, camera, cross, LED bar, storage bay, down-camera all at X-centre 150.00.
- Tyre gap 30.0 mm; wheelbase 150 mm; ground clearance 48 mm (gear motors).
- Interference sweep across all patched parts: the only remaining intersections are
  **intended seatings** — sensor inside its housing, lens inside the camera body,
  servo inside the yoke, button inside its housing. The bay, dividers, bezel, cross
  and LED bar interfere with nothing.

## Note on the STEP file

The old `.step` was one unnamed product. The new one is a proper **AP214 assembly:
52 named, individually coloured solids**. It will open in SolidWorks, Fusion, Onshape
or KiCad with the part tree intact. That is why it is larger (2.1 MB vs 0.8 MB).

## Still outstanding (not touched)

- The model remains a **massing/layout model** — blocks and cylinders, not
  manufacturing-ready parts. No fasteners, wall thicknesses, or tolerances.
- `LowerSkirt` is 5 mm wider than the body shell on each side and clips the tyres
  slightly. This reads as a fender, so it was left alone — say the word if you want
  it narrowed to X[53, 247].
- The front wheels now sit 15 mm ahead of the skirt. If you would rather keep the
  nose flush, the alternative is moving the rear axle back 30 mm instead; same total
  length, same tyre gap.
