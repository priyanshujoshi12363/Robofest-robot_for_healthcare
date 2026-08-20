# RobofestHealthcareBot — v7 patch notes

**In:**  `RobofestHealthcareBot_v6.FCStd` — Ø120 mm all-terrain wheels
**Out:** `RobofestHealthcareBot_v7.FCStd` + `.step` — Ø60 mm mecanum wheels

Wheel change requested: **60 mm mecanum wheel with clamp hub, medium
omnidirectional**. This is a capability upgrade — the robot can now strafe
sideways, which matters for squaring up to a doorway — but halving the wheel
diameter has consequences that had to be worked through, not ignored.

---

## What was built

Each wheel is modelled properly rather than as a cylinder:

| Feature | Value |
|---|---|
| Diameter over rollers | 59.5 mm |
| Width | 26.0 mm |
| Rollers | 9, barrel profile, axes at 45° |
| Hub | Ø26 clamp collar, split slot, Ø6 shaft bore, 2 clamp screws |
| Side plates | 2 per wheel, carrying the roller pins |

**Roller handedness alternates**, which is what makes a mecanum drive work at
all: FL and RR are right-hand, FR and RL are left-hand. Get this wrong and the
robot cannot strafe — it just fights itself. The plan view shows the correct
X-pattern.

---

## Consequences that had to be handled

**1. The whole robot dropped 30 mm.** The wheels carry the vehicle, so halving
the radius (60 → 30 mm) drops the axle centre by 30 mm. The motors are coaxial
with the wheels via the clamp hub, so every chassis-mounted part came down with
them. 192 parts were translated.

**2. Ground clearance fell from 48 mm to 16 mm.** This is the real cost of the
change and it is not recoverable without a geared or belted offset drive. The
lowest parts are now the motor brackets, which were trimmed flush with the motor
bodies to claw back 4 mm. Mecanum wheels cannot climb thresholds anyway, so a
flat arena is already assumed — but a cable, a ramp lip or a door threshold will
now ground the robot out.

**3. Wheel arches had to be cut.** The wheels were intersecting `BodyShell` and
`ChassisBand`. Checking properly showed **this clash pre-dated the mecanum
change** — the old Ø120 wheels overlapped the chassis band by about 10 mm and it
had never been caught, because no wheel-clash check existed until now.

The first cut used a plain box at 3 mm clearance, which removed the clash but
left the tyre looking welded to the bodyside. The arches were re-cut as proper
wheel wells: a cylinder on the axle line opened downward by a box, giving
**10 mm radial clearance over the tyre and 10 mm of inboard daylight**. Measured
result:

| Gap | FL | FR | RL | RR |
|---|---|---|---|---|
| Tyre to bodywork | 10.7 | 10.7 | 10.2 | 10.2 |
| Tyre to chassis band | 10.3 | 10.3 | 9.3 | 9.3 |

The motor bracket is now visible inside each well, which is what you would
expect to see on a real vehicle.

**4. Wheelbase widened 150 → 190 mm.** A mecanum drive wants a roughly square
footprint so that translation and rotation authority are balanced. At the new
240 mm track the original 150 mm wheelbase gave a ratio of 1.60, which is poor.
Moving each axle 20 mm outboard brings it to **1.26**. Closer to 1.00 would be
better still, but the body length caps it.

---

## Envelope

| Axis | v6 | v7 | Margin to 300 |
|---|---|---|---|
| Width | 282.0 | **240.0** | 60.0 |
| Length | 272.4 | **267.0** | 33.0 |
| Height | 272.0 | **241.7** | 58.3 |

The narrower wheels and lower stance free up a lot of the box. 204 solids, zero
invalid shapes, no wheel clashes.

---

## Open questions this raises

- **Load rating.** Medium 60 mm mecanum wheels are typically rated around 3 kg
  each, so roughly 12 kg for the set. The volume-based mass estimate is ~17 kg,
  and the concept spec sheet claims 3.5–4.5 kg. Those three numbers cannot all be
  right, and the wheel choice now depends on which is. Resolve the mass before
  ordering wheels.
- **16 mm ground clearance** is a deliberate trade, not an oversight. If the
  arena has any lip at all, this is the first thing that will fail.
- Mecanum rollers give poor odometry compared with plain wheels — they slip
  laterally by design. The wheel encoders will need fusing with the IMU rather
  than being trusted on their own.
- The suspension shocks are still fitted. Mecanum wheels are usually rigidly
  mounted, because suspension travel changes the roller contact geometry. Worth
  deciding whether to keep them.

---

## Sensor selection fitted (same revision)

Generic placeholders replaced with the parts actually chosen, at real
datasheet dimensions.

| Part | Modelled as | Notes |
|---|---|---|
| **RPLIDAR A1M8** | 70 × 98.5 mm rounded base + Ø70 rotating head, 55 mm tall | Long axis fore-aft. Motor pod and cable connector modelled. Scan plane now **Z 237 mm** above ground. |
| **Pi Camera Module 3** | 25 × 24 mm PCB, lens stack 8 mm, CSI-2 FPC tail | Sits behind the front fascia, lens centre **Z 151.4 mm**. |
| **USB webcam** | 30 × 26 × 18 mm body, Ø14 lens facing down | Hung under the bay ceiling, looking down over the payload. |
| **HC-SR04 × 8** | 45 × 20 × 15 mm board, two Ø16 transducers | **Two per face, all four sides**, on the chassis band at Z 30–45. |

**The downward sensor pods are gone.** They were deleted as requested.

**Why eight rather than four.** With a mecanum drive the robot can strafe in any
direction, so a fore-and-aft-only ranging ring leaves it blind exactly where it
is about to move. Two per face on all four sides covers every direction of
travel. The eight cables were routed individually to the ESP32-P4 through the
wall and over-bay corridors, none of them entering the sealed bay.

The IR line array was narrowed to X[128,172] so it clears the new front
ultrasonic pair.

### Envelope after the sensor change

| Axis | Size | Margin to 300 |
|---|---|---|
| Width | 240.0 | 60.0 |
| Length | 268.0 | 32.0 |
| Height | **252.7** | 47.3 |

Height rose 11 mm because the A1 is a taller unit than the placeholder puck.
The scan plane is verified clear over the full 360°.

216 solids, 44 cable runs, zero invalid shapes.

### One thing to check before ordering

An RPLIDAR A1 needs a clear optical path all the way round at **Z 237 mm**.
Nothing on the robot intrudes — but the unit is 98.5 mm long against a 200 mm
wide body, so it dominates the roof. If the mic array or any future antenna has
to go up there, it must stay below Z 232 or it will clip the scan.
