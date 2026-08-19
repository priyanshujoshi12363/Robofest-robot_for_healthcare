# RobofestHealthcareBot — v6 patch notes

**In:**  `RobofestHealthcareBot_v5.FCStd` (50 solids, empty shell)
**Out:** `RobofestHealthcareBot_v6.FCStd` + `.step` (152 solids, fully fitted)

v5 was a correct *outside*. v6 is the *inside*: every item on the equipment list
that occupies physical volume is now placed as a real, correctly-sized,
colour-coded solid.

---

## What changed

**102 components added.** Envelope unchanged at **282 × 271 × 272 mm**, still
legal, still zero invalid shapes.

| Subsystem | Solids |
|---|---|
| Sensing | 32 |
| Drive | 30 |
| Structure | 28 |
| Medicine bay | 27 |
| Power | 19 |
| Compute | 16 |
| **Total** | **152** |

Components are modelled at real datasheet sizes — Raspberry Pi 5 at 85 × 56 mm
with its port bank, GPIO header, active cooler and NVMe; ESP32-P4 DevKit at
58 × 30 mm; HX711 at 34 × 21 mm; HC-SR04-style ultrasonics at 45 × 20 × 15 mm.

---

## Layout logic

Three rules drove the placement, and the model can be defended on them:

**1. Mass low and central.** The 4S pack (130 × 70 × 38 mm) sits on the chassis
floor at Z 82–120, between the axles, directly under the LiDAR rotation axis.
Keeping the centre of gravity there means pitch and roll during acceleration
don't shift the scan origin, which is what would otherwise degrade scan matching.

**2. Short signal runs.** Compute sits forward on Deck 2 (Z 158–190), directly
under the LiDAR and behind the front camera. Power stays aft (Y 150–268). The
high-current motor loop never crosses the signal deck.

**3. Heat rises and vents.** Converters and driver heatsinks sit on the mid deck;
two 40 mm fans exhaust rearward through grilles on the back panel.

### Deck stack

| Deck | Z range | Contents |
|---|---|---|
| 0 | 82–120 | Battery, straps, BMS, pack temperature sensor |
| 1 | 132–160 | 2 × motor driver + heatsinks, PDB, 3 converters, INA219, voltage monitor |
| 2 | 158–190 | Raspberry Pi 5 + active cooler + NVMe, ESP32-P4, USB hub, IMU |
| top | 198–208 | 4-mic array under the cap, speaker |

---

## Two gaps from earlier revisions, now closed

**The medicine bay door.** Every previous revision listed a hinge, stopper and
door limit switch in the BOM while the CAD showed a permanently open bay — a
contradiction a judge would have found. v6 fits a side-hinged door with a
polycarbonate window, perimeter seal, servo-thrown bolt and a separate limit
switch. The window means the bay can be inspected without breaking the seal, and
the seal is what lets the robot carry an enclosed payload across a marked
infection zone.

**Weight-based delivery confirmation.** The load cell and HX711 were on the
equipment list and in the workflow diagram but absent from the model. v6 mounts
an 80 mm bar load cell on two posts under the bay floor, reading the whole floor
as one platform, with the HX711 alongside. Delivery is now confirmed two ways —
camera and mass — so a single sensor failure cannot fake a completed mission.

**Ultrasonics restored.** v4 dropped them to follow the revised concept sheet,
which left nothing sensing below the LiDAR's 240 mm plane. v6 puts four back on
the chassis band at Z 58–73, deliberately covering the low band the LiDAR cannot
see: trolley bars, feet, dropped objects.

---

## Verification

- **Zero invalid shapes** across all 152 solids.
- **No internal component projects outside the shell envelope** — checked every
  non-structural solid against X[50,250] Y[30,270] Z[75,215].
- **Payload volume clear.** The only intrusions into the 132 × 117 × 63 mm bay
  cavity are the door latch bolt and horn, which engage the door by design.
- **LiDAR scan plane still clean** — nothing intrudes into Z 236–244. Full 360°.
- Two superseded v5 placeholder blocks (`BatteryPack`, `MainController`) were
  removed rather than left to double up with the detailed builds.

Rough mass estimate from solid volumes and material densities: **~17 kg dry,
~18.6 kg with a 1.5 kg payload.** That is heavy for this size class and is driven
by the steel-density assumption on four gear motors; worth checking against real
motor masses once they are selected.

---

## Deliverables

`02_images/system_sheets/robot_system_sheets.pdf` — 7 annotated A3 sheets:

1. Internal system layout (three-quarter, colour key)
2. Component layout — plan
3. Sectioned assembly (centreline cut)
4. Medicine bay subsystem (door open)
5. Rear service panel
6. External sensing
7. Power and signal architecture (block diagram)

Callout leader lines are computed from the actual 3D positions via the view's
screen projection, so they land on the real part rather than being placed by eye.

`02_images/system/` holds the raw renders including hero, ghost, cutaway and
exploded views.

---

## Still open

- **Pan and tilt servos are not fitted.** The equipment list marks them "if
  retained / CAD check". They are not retained — the front camera is fixed in the
  fascia, and that is precisely the decision that removed the 32.5° LiDAR blind
  wedge. The list should be updated to drop items 21 and 22.
- Motor, battery capacity and driver selection are still open, so their sizes are
  representative rather than final. Items 19, 20, 23, 24 and 35 on the list are
  all flagged as depending on the motor torque calculation, which has not been done.
- The model remains a **layout/massing model**: no fasteners, wall thicknesses,
  tolerances or manufacturing detail.
- Speaker and mic array positions assume acoustic ports through the top cap that
  are not yet cut.
