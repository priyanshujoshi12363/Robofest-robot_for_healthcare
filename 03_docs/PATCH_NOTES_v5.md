# RobofestHealthcareBot — v5 patch notes

**In:**  `RobofestHealthcareBot_v4.FCStd`
**Out:** `RobofestHealthcareBot_v5.FCStd` + `RobofestHealthcareBot_v5.step`

Object count unchanged at **52**. Overall envelope unchanged at **282 × 271 × 272 mm**.
This revision is entirely about the medicine bay.

---

## The problem

v4's bay was real but only **31 mm deep** — 336 cm³ of payload. Delivery is
**30 points per item**, the highest repeatable score in the ruleset, and 31 mm will
not accept a standing vial or a dummy injection kit. The robot could not perform its
own scoring task.

The bay was shallow for no structural reason. The body is 240 mm long and the bay
was using 31 of it.

## What was actually in the way

| Behind the bay | Starts at Y |
|---|---|
| `Shock_FL` / `Shock_FR` | **60** — but only clipping 3 mm into each side of the opening |
| `BatteryPack` | 150 |
| `MainController` | 150 |

Only the front shock absorbers were blocking, and only by 3 mm per side. Narrowing the
opening 5 mm per side clears them completely and moves the limit back to the battery
and controller at Y 150.

---

## Changes

**1. Bay deepened 31 mm → 117 mm.** Back wall moved from Y 60 to **Y 145**, stopping
2 mm short of the battery and controller. Nothing else was moved.

**2. Opening narrowed 146 → 136 mm** (X[82,218]) to clear `Shock_FL`/`Shock_FR`, which
now have 2 mm of side clearance. Height unchanged at 74.2 mm.

**3. Single compartment, not two.** The mid shelf was removed — one tall bay of
**132 W × 117 D × 63 H**. Suits one large item or a stack, rather than forcing a split.

**4. Fittings for transit and verification:**
- **Front retaining lip**, 12 mm, so items cannot slide out under braking
- **Two side rails**, 9 mm, keeping the load centred and off the walls
- **Rear back-stop**, 10 mm, so items cannot jam against the back wall
- **Two LED strips** running the full depth of the ceiling (a single front lamp would
  not reach 117 mm back)
- **Internal camera** at the front of the ceiling, looking down and back over the load
- **Servo lock** on the right-hand side of the opening

---

## Result

| | v4 | v5 |
|---|---|---|
| Clear opening | 146 × 74 mm | 130 × 68 mm |
| Depth | 31 mm | **117 mm** |
| Gross volume | 336 cm³ | **973 cm³ — 2.9×** |
| Usable (inside rails and lip) | — | **702 cm³** |

## Verification

- **Zero invalid shapes** across all 52 solids.
- Bounding box unchanged: 282 × 271 × 272 mm, legal on all three axes.
- LiDAR blind arc still **0°** — the bay work is entirely below Z 155 and the scan
  plane is Z 236–244.
- Clearances: 2.0 mm to `BatteryPack` and `MainController` behind; 2.0 mm to
  `Shock_FL` and `Shock_FR` either side.

## Notes

- Losing 10 mm of opening width bought 86 mm of depth. Worth it, but the opening is
  now 130 mm clear rather than 146.
- **117 mm is deep to reach into.** Loading is fine; a staff member retrieving an item
  at the back reaches in nearly the full depth. A sliding tray would fix this and is
  explicitly legal under the rules' workspace clause — the static envelope stays inside
  30 cm and only the deployed tray exceeds it. Not built.
- Still a massing model: no fasteners, wall thicknesses or tolerances.
- Dropping the ultrasonics in v4 still leaves nothing sensing below the LiDAR's 240 mm
  scan plane except the two downward pods at the wheels.
