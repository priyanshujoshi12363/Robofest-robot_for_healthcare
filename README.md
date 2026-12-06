# Robofest — Autonomous Healthcare Delivery Robot

Project files for the Robofest Gujarat entry: an autonomous medicine-delivery robot
("MEDIBOT X1") that must fit inside a **300 × 300 × 300 mm** cube.

Current CAD model: **240 × 267 × 242 mm** — legal on all three axes, 102 components fitted inside, 60 mm mecanum drive.

---

## Folder map

```
robo_fest/
├── 01_cad_design/     FreeCAD + STEP models, macros, older revisions
├── 02_images/         concept sheets, workflow diagrams, CAD screenshots
└── 03_docs/           patch notes, reference PDF, source links
```

### 01_cad_design/

| File | What it is |
|---|---|
| `RobofestHealthcareBot_v12_FULL.FCStd` | **The model.** Open this one in FreeCAD. Whole robot with the arm parked: storage bay inside with a bottom-axle tilt door, 20.6 deg front slope with the inclined arm base, 5-servo arm, LiDAR on a riser. 268 x 282 x 293.7 mm parked. |
| `RobofestArm_v12.FCStd`             | The arm on its own: live arm (run `macros/play_arm_v12.FCMacro`) plus 7 stages side by side (rest, unfold, pick L/R/F, lift, drop). |
| `RobofestHealthcareBot_v12.FCStd`   | The robot with only the inclined arm base on the slope. |
| `RobofestHealthcareBot_v12_PRINT.FCStd` | Only the 3D-printable parts, hollowed and pocketed. STLs and `PRINT_LIST.md` in `print/`. |
| `RobofestHealthcareBot_v9.FCStd`    | Earlier revision: arm on a turntable on top, top-loading tray. |
| `RobofestHealthcareBot_v7.FCStd`    | Previous revision - 204 solids, mecanum drive, routed harness. |
| `RobofestHealthcareBot_v7.step`     | AP214 assembly export — 204 named, individually coloured solids. |
| `RobofestHealthcareBot_v6.FCStd`    | Previous revision — Ø120 all-terrain wheels. |
| `RobofestHealthcareBot_v5.FCStd`    | Previous revision — correct shell, empty inside. |
| `RobofestHealthcareBot_v5.step`     | Its STEP export. |
| `macros/build_v12.py`               | Builds v12 (FULL, robot, arm file, macro, renders into `02_images/v12/`). Chains `build_v11.py`, `build_v10.py` and `build_v9.py`. |
| `macros/build_v9.py`                | Builds v9 from v7: tray, arm, moved parts and cables, pose checks, renders into `02_images/v9/`. |
| `macros/make_printable.py`          | Builds the printable set and `print/PRINT_LIST.md` from the FULL model (`VERSION` at the top). |
| `print/`                            | STL per printed part (`stl/`), half-shells for 220 mm beds (`stl_split_220/`), part list. |
| `macros/fc_bridge.py`               | Opens the model in the FreeCAD GUI and starts a command bridge, so the session can be driven live from outside. |
| `macros/open_and_check.FCMacro`     | Opens the model and prints a legality report (bounding box, symmetry, wheelbase, ground clearance). |
| `macros/render_views.FCMacro`       | Saves the standard 7-view PNG set into `02_images/cad_views/`. |
| `archive/`                          | The **original imported model** — `.FCStd`, `.step` and a `.FCBak`. The source everything was derived from. Kept deliberately; the intermediate revisions (`_fixed`, v2, v3, v4) were deleted. |

Run the check macro from FreeCAD's Python console:

```python
exec(open(r"D:\robo_fest\01_cad_design\macros\open_and_check.FCMacro").read())
```

Or drive the GUI live:

```
E:\free\bin\freecad.exe "D:\robo_fest\01_cad_design\macros\fc_bridge.py"
```

### 02_images/

**`concept_sheets/`** — full design boards

| File | What it is |
|---|---|
| `01_concept_v1_compact_delivery_robot.png` | First concept: orthographic views, dimensions, key features, system architecture. |
| `02_concept_v2_medibot_x1.png`             | Current concept: MEDIBOT X1 branding, sensor placement, medicine bay, chassis, full component list. |
| `03_bill_of_materials_overview.png`        | Everything needed — computing, sensors, actuators, power, wiring, tools, software. |

**`workflows/`** — operating logic diagrams

| File | What it is |
|---|---|
| `workflow_00_overview_navigation_and_delivery.jpeg` | Both main workflows side by side. |
| `workflow_01_navigation.jpeg`          | Marked-path navigation with LiDAR + vision. |
| `workflow_02_medicine_verification.jpeg` | Medication bay item verification. |
| `workflow_03_medicine_delivery.jpeg`   | Deliver item to a room end to end. |
| `workflow_04_infection_detection.jpeg` | Infection-zone detection and avoidance. |

**`cad_views/`**

| File | What it is |
|---|---|
| `v5_*.png`                  | Exterior — 7 standard views plus a bay close-up. |
| `lidar_coverage_top.png`    | The **original** coverage, kept as evidence: a 32.5° blind wedge pointing dead ahead. The current model scans a clean 360°. |

**`system_sheets/`** — how the robot works

| File | What it is |
|---|---|
| `robot_system_sheets.pdf` | **7 annotated A3 sheets.** Internal layout, plan, sectioned assembly, medicine bay, rear panel, external sensing, power & signal architecture. Callouts are projected from real 3D positions. |
| `sheet_01..07.png`        | The same sheets as images. |

**`system/`** — raw renders

| File | What it is |
|---|---|
| `01_hero`, `02_ghost`     | Assembled, and with the shell made transparent. |
| `03..06_internals_*`      | Shell removed: iso, plan, elevation, front. |
| `07_cutaway`              | Longitudinal section on the centreline. |
| `08_bay_open`             | Medicine bay with the door swung open. |
| `10_exploded`             | Vertical explode of the deck stack. |

### 03_docs/

| File | What it is |
|---|---|
| `PATCH_NOTES.md`      | The 9 fixes applied to the CAD model, before/after bounding box, verification run, and what is still outstanding. |
| `PATCH_NOTES_v2.md`   | The camera relocation: why the LiDAR was 9% blind, what moved, and verification. |
| `PATCH_NOTES_v4.md`   | Rebuild to the revised concept sheets — and the broken-geometry blocker that had made a real medicine bay impossible in every earlier revision. |
| `PATCH_NOTES_v5.md`   | Bay deepened 31 → 117 mm; what was actually blocking it and what it cost. |
| `PATCH_NOTES_v6.md`   | The full internal build: 102 components fitted, deck layout logic, bay door and load cell added. |
| `PATCH_NOTES_v12.md`  | v10-v12: front slope, bay door on a bottom axle, inclined arm base, separate arm file, checks. |
| `PATCH_NOTES_v7.md`   | Mecanum wheel conversion: the 30 mm drop, ground clearance cost, wheel arches and the wheelbase change. |
| `ViewFile.pdf`        | Reference document. |
| `reference_links.txt` | Scribd links: Robofest Gujarat competition doc + ideation document. |

---

## Quick facts

| | |
|---|---|
| Size limit | 300 × 300 × 300 mm (static; workspace may exceed it) |
| Current model | **240 × 267 × 242 mm** — legal, smallest margin 33 mm |
| LiDAR coverage | clean 360°, scan plane 240 mm above ground |
| Medicine bay | 132 × 117 × 63 mm, **973 cm³**, sealed door + load cell |
| Components fitted | **102** placed inside the shell, 0 clashes |
| Est. mass | ~17 kg dry, ~18.6 kg with payload |
| Drive | **Ø60 mm mecanum ×4**, 190 mm wheelbase, 240 mm track, 16 mm ground clearance |
| Compute | Raspberry Pi 5 (8 GB) + ESP32-P4 module |
| Sensing | 360° LiDAR, 4× ultrasonic, IMU, IR line array, wheel encoders, 4× camera |
| Power | 4S Li-ion 14.8 V 8 Ah, BMS, e-stop |

## Known open items

See `03_docs/PATCH_NOTES_v6.md` for the full list. The big ones:

- **Pan and tilt servos are not fitted.** Equipment-list items 21 and 22 are marked
  "if retained / CAD check". They are not retained — the front camera is fixed in the
  fascia, and that is the decision that removed the 32.5° LiDAR blind wedge. Drop them
  from the list.
- **Motor selection is not done**, so items 19, 20, 23, 24 and 35 (motors, driver,
  battery, BMS, charger) are representative sizes only. The torque calculation drives
  all of them and has not been run.
- **Estimated mass ~17 kg dry** is heavy for this size class, driven by a steel-density
  assumption on four gear motors. Recheck once real motors are chosen.
- **The bay is 117 mm deep**, a long reach for a staff member retrieving an item at the
  back. A sliding tray would fix it and is legal under the rules' workspace clause.
- Speaker and mic array assume acoustic ports through the top cap that are not yet cut.
- The model is a **layout/massing model** — no fasteners, wall thicknesses, or tolerances.
