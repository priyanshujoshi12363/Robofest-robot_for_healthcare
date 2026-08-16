# RobofestHealthcareBot — v4 patch notes

**In:**  `RobofestHealthcareBot_v2.FCStd`
**Out:** `RobofestHealthcareBot_v4.FCStd` + `RobofestHealthcareBot_v4.step`
**Target:** `02_images/concept_sheets/new.png` (revised sheet) and `he.png` (detailed front render)

Object count unchanged at **52**. Nothing deleted — the parts the revised design
drops (four ultrasonics, the pan-tilt mechanism) were repurposed into the parts it adds.

---

## The blocker found along the way

The first attempt to cut the medicine bay silently did nothing. Cause:

```
BodyShellCurved:  isValid() = False   isClosed() = False   (59-face open compound)
TopCap:           isValid() = False   (2 overlapping solids, 163% of its bbox)
```

Both were broken geometry inherited from the original import. **An open shape cannot
be cut** — OpenCascade accepts the boolean and returns garbage, which is why the
"medicine bay" was never a real bay in any earlier revision: the bezel was a frame
glued to an unbroken wall, and no boolean could ever have opened it. `fix()` did not
repair either shape.

Both were rebuilt from scratch as clean filleted solids. The whole model now reports
**zero invalid shapes**.

---

## Bounding box

| Axis | v2 | v4 | Margin to 300 mm |
|---|---|---|---|
| X (width) | 285.00 | **282.00** | 18.0 mm |
| Y (length) | 276.00 | **270.77** | 29.2 mm |
| Z (height) | 268.00 | **272.00** | 28.0 mm |

Height rose 4 mm because the LiDAR was made taller to match the render. Still well
inside the box and inside the sheet's stated 24–28 cm band.

---

## Changes

**1. Real medicine bay.** A rounded-corner cavity is now cut clean through the front
shell: X[77,223], Z[80.6,154.8], 36 mm deep — **73% of the face width and 53% of its
height**, taken from the proportions in `he.png`. Verified by marching a point probe
along −Y through the face: open from Y 20 to 61, solid behind. Fitted with `BayFloor`,
`BayShelf`, `BayCeiling`, `BayBackWall`, a `BayLip` frame, plus `BayLight` and
`BayCamera` on the ceiling as the sheet specifies.

**2. Front camera in a pill-shaped stripe.** `CamStripe` is a stadium-shaped plate
58% of the face width with a circular window; `CamBarrel` protrudes through it,
carrying `CamBezel` and `CamGlass`. Flanked by two dark `CamDot_L/R` at ±15% and two
green `CamLED_L/R` at ±24% — the exact arrangement in `he.png`. A matching pocket is
cut into the shell behind so the camera is recessed rather than sticking out 26 mm.

**3. Vertical blue light strips.** `LEDStripL/R`, pill-shaped, 2.5% of face width and
64% of its height, set 9% in from each body edge. Replaces the old horizontal LED bar.

**4. Ultrasonics removed.** The revised sheet drops them from both the sensor summary
and the architecture diagram. The six parts became the light strips, the camera LEDs
and the downward pods.

**5. Downward sensor array.** `DownSensorL/R` at X 82 / 218 on the chassis band, each
a pod with a bright green ring and a **three-lens cluster**, matching the render.

**6. Knobby all-terrain tyres.** Each wheel rebuilt as carcass + rim + **14 tread lugs**
alternating either side of the centreline. Diameter unchanged at 120 mm.

**7. Chassis band dropped.** `LowerSkirt` → `ChassisBand`, moved from Z[68,98] to
Z[55,80]. At its old height it covered the bottom 17 mm of the new bay opening.

**8. LiDAR restyled.** Now black base / blue ring / tall black body, with the ring low
on the cylinder as in the render. Scan plane is the ring at Z 236–244.

**9. Rear indicators.** `PowerButton`/`PowerHousing` → `RearIndL/R`, two red lamps low
on the back panel.

**10. Track narrowed** to 282 mm so the width matches the sheet's 28 cm.

---

## Verification

- **Zero invalid shapes** anywhere in the model (was 2).
- **LiDAR blind arc 0°** — nothing intrudes into Z 236–244. Clean 360° preserved.
- **Bay is genuinely open** — probe marches through the face at Z 120 with no material
  until Y 62.
- Bay bottom Z 80.6 clears the chassis band top at Z 80.0.
- Ground clearance 48 mm; wheelbase 150 mm; tyre gap 29 mm; wheel Ø 120 mm.
- Bounding box legal on all three axes.

---

## Where it still differs from `he.png`

- **Tread pattern** is 14 rectangular lugs, not the render's curved directional tread.
  Reads as knobby at a glance but is not the same pattern.
- **Body has no top chamfer.** The render tapers the upper corners slightly; ours is a
  plain filleted box.
- **Bay interior detail** — the render shows moulded side walls and a recessed floor
  channel. Ours has a flat floor, one shelf and a ceiling.
- **No top-cap corner bumps**, and the render's small vents and fasteners are omitted.
- Still a **massing/layout model** — no fasteners, wall thicknesses or tolerances.

## Open items

- `SidePanel` is still on the right flank only, with no mirror on the left.
- `MainController` sits 2.5 mm off the centreline.
- Dropping the ultrasonics leaves nothing covering **below the LiDAR's 24 cm scan
  plane** except the two downward pods near the wheels. A low obstacle in the
  mid-height band — a trolley bar, a foot, a dropped object — is now invisible to
  every sensor. This follows the revised sheet, but it is a real robustness loss and
  worth a deliberate decision rather than an inherited one.
