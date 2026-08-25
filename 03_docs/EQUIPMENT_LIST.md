# Equipment list — updated against CAD v7

Status key: 🟢 confirmed · 🟡 still to select · 🔴 blocked on the motor torque calculation

Four items are now fixed by the team. Everything else keeps the status it had.
**Do not invent makes or prices to fill the gaps** — the form asks for real ones.

---

## Changes since the last version

| # | Item | Change |
|---|---|---|
| 3 | LiDAR | **RPLIDAR A1M8 (Slamtec)** — was TBD |
| 4 | Main front camera | **Raspberry Pi Camera Module 3** — was TBD |
| 5 | Medicine-bay camera | **USB webcam** — was TBD |
| 6 | Downward camera | **REMOVED** — function covered by the IR line array and front camera |
| 7 | Ultrasonic sensor | **Qty 4 → 8**, two per face on all four sides |
| 21 | Camera pan servo | **REMOVED** — camera is fixed in the fascia |
| 22 | Camera tilt servo | **REMOVED** — same |
| — | Mecanum wheels | **NEW** — 60 mm with clamp hub, ×4 |

Removing 6, 21 and 22 and adding the wheel line takes the electronics list from
42 entries to 40.

---

## A. Electronics and modules

| # | Module / Component | Exact Model | Make | Role | Qty | Status |
|---|---|---|---|---|---|---|
| 1 | Main computer | Raspberry Pi 5 8GB | Raspberry Pi | Vision, SLAM, mission planning, speech | 1 | 🟢 |
| 2 | Real-time controller | ESP32-P4-Module-DEV-KIT | XYGStudy | Motor control, sensors, actuators, safety | 1 | 🟢 |
| 3 | LiDAR | **RPLIDAR A1M8** | **Slamtec** | 360° scanning, 12 m range, scan plane 238 mm | 1 | 🟢 |
| 4 | Main front camera | **Camera Module 3** | **Raspberry Pi** | Obstacle, marker and OCR, CSI-2, autofocus | 1 | 🟢 |
| 5 | Medicine-bay camera | **USB webcam** | TBD | Payload verification inside the bay | 1 | 🟡 |
| 7 | Ultrasonic sensor | HC-SR04 class | TBD | Close-range ranging, **two per face, all four sides** | **8** | 🟡 |
| 8 | IMU | TBD | TBD | Orientation and motion estimation | 1 | 🟡 |
| 9 | Wheel encoder | TBD | TBD | Wheel speed and odometry | 4 | 🟡 |
| 10 | IR reflectance array | TBD | TBD | Marked-path and cliff detection | 1 | 🟡 |
| 11 | 4-mic far-field array | TBD | TBD | Voice capture for STT | 1 | 🟡 |
| 12 | Speaker | TBD | TBD | Voice feedback and warnings | 1 | 🟡 |
| 13 | Audio amplifier | TBD | TBD | Drives the speaker | 1 | 🟡 |
| 14 | Load cell | TBD | TBD | Payload mass, delivery confirmation | 1 | 🟡 |
| 15 | Load-cell ADC | HX711 module | TBD | Bridge interface to ESP32-P4 | 1 | 🟢 |
| 16 | Door state sensor | Limit / reed switch | TBD | Bay door open/closed interlock | 1 | 🟢 |
| 17 | Door actuator | Servo / electric lock | TBD | Locks and releases the bay door | 1 | 🟡 |
| 18 | Bay LED | TBD | TBD | Lights the bay for the inspection camera | 2 | 🟢 |
| 19 | Geared DC motor | TBD | TBD | Drives the four mecanum wheels | 4 | 🔴 |
| 20 | Motor driver | TBD | TBD | Four independent channels | 2 | 🔴 |
| 23 | 4S battery pack | ~14.8 V, capacity TBD | TBD | Main power | 1 | 🔴 |
| 24 | Battery BMS | 4S compatible | TBD | Cell protection and balancing | 1 | 🔴 |
| 25 | Pi buck converter | 5.1 V ≥5 A | TBD | Raspberry Pi supply | 1 | 🟢 |
| 26 | Servo buck converter | ~6 V high-current | TBD | Door lock servo | 1 | 🟢 |
| 27 | Logic regulator | 3.3 V | TBD | ESP32-P4 and sensor rail | 1 | 🟡 |
| 28 | Power distribution board | TBD | TBD | Protected rail distribution | 1 | 🟢 |
| 29 | Main fuse | Rating TBD | TBD | Whole-system protection | 1 + spares | 🟢 |
| 30 | Fuse holder | TBD | TBD | Holds the main fuse | 1 | 🟢 |
| 31 | Main power switch | TBD | TBD | System ON/OFF | 1 | 🟢 |
| 32 | Emergency stop | Mushroom, NC latching | TBD | Hardware break in the motor supply | 1 | 🟢 |
| 33 | Current sensor | TBD | TBD | Battery and system current | 1 | 🟡 |
| 34 | Voltage monitor | TBD | TBD | Pack voltage | 1 | 🟡 |
| 35 | Battery charger | Matches final pack | TBD | Charging | 1 | 🔴 |
| 36 | Status RGB LED | TBD | TBD | Ready / mission / warning / error | 2 | 🟢 |
| 37 | Cooling fan | 40 mm | TBD | Power-deck exhaust | 2 | 🟡 |
| 38 | Temperature sensor | TBD | TBD | Pack and electronics temperature | 2 | 🟡 |
| 39 | Power / signal connectors | XT60, XT30, JST, Dupont | TBD | Electrical connections | Set | 🟢 |
| 40 | Wiring harness | Gauges per rail, see below | TBD | Motor, power and signal wiring | Set | 🟢 |
| 41 | Terminal / distribution blocks | TBD | TBD | Clean rail distribution | Set | 🟢 |
| 42 | Powered USB hub | TBD | TBD | LiDAR and cameras to the Pi | 1 | 🟡 |

Wire gauge by rail, from the circuit sheets: 14.8 V main 12 AWG · 5.1 V 16 AWG ·
6 V 18 AWG · 3.3 V 22 AWG · signal 24–28 AWG.

## B. Mechanical — now defined by the CAD

| # | Component | Spec from the model | Qty | Status |
|---|---|---|---|---|
| M1 | **Mecanum wheel, clamp hub** | **60 mm, medium, 9 rollers at 45°, 26 mm wide** | 4 | 🟢 |
| M2 | Wheel handedness | 2 right-hand (FL, RR), 2 left-hand (FR, RL) | — | 🟢 |
| M3 | Motor shaft | Ø6 mm to suit the clamp hub | 4 | 🔴 |
| M4 | Motor mount bracket | 43 × 30 × 28 mm, flush with the motor body | 4 | 🟢 |
| M5 | Body shell | 200 × 240 × 140 mm, four wheel arches | 1 | 🟢 |
| M6 | Top cap | 204 × 244 × 14 mm | 1 | 🟢 |
| M7 | Chassis band | 210 × 250 × 25 mm, carries all 8 ultrasonics | 1 | 🟢 |
| M8 | Bay door | 144 × 6 × 81 mm, polycarbonate window, side-hinged | 1 | 🟢 |
| M9 | Bay shelving | Floor, ceiling, 2 side rails, front lip, back stop | 1 set | 🟢 |
| M10 | Deck plates | Compute 188 × 112, power 184 × 80 | 2 | 🟢 |

## C. GUJCOST four-group mapping (form item 4)

Their bucket definitions are unusual — **batteries and motors go under Structure**.

| Group | Items |
|---|---|
| **(a) Structure** | 19, 23, 39, 40, 41 + M1, M3, M4, M5, M6, M7, M10 |
| **(b) Motion** | 17 + M2, M8 hinge and stopper, wheel-to-shaft drivetrain |
| **(c) Electronics** | 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 42 |
| **(d) Other accessories** | Shell panels, top cap trim, bay lip, LED diffusers, door window, livery |

## D. Still blocking

**The motor torque calculation.** Items 19, 20, 23, 24, 35 and M3 all depend on
it. Nothing else on this list can be finalised until it is done.

It matters more now than before. Mecanum wheels lose roughly 30–40 % of the
tractive effort of plain wheels of the same size, because only the roller
contact patch aligned with the direction of travel does useful work. Dropping
from Ø120 to Ø60 also halves the torque needed for a given force — those two
effects partly cancel, and only the calculation will tell you where you land.

**The mass question is now urgent.** Medium 60 mm mecanum wheels are typically
rated around 3 kg each, so ~12 kg for the set. The volume-based estimate from
the model is ~17 kg; the concept sheet claims 3.5–4.5 kg. Those cannot all be
right, and the wheel choice depends on the answer.
