# Robofest — Autonomous Healthcare Delivery Robot

Project files for the Robofest Gujarat entry: an autonomous medicine-delivery robot
("MEDIBOT X1") that must fit inside a **300 × 300 × 300 mm** cube.

Current CAD model: **285 × 270 × 288 mm** — legal on all three axes.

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
| `RobofestHealthcareBot_v5.FCStd`    | **The model.** Open this one in FreeCAD. |
| `RobofestHealthcareBot_v5.step`     | AP214 assembly export — 52 named, individually coloured solids. |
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
| `v5_*.png`                  | The model — 7 standard views plus a bay close-up. |
| `lidar_coverage_top.png`    | The **original** coverage, kept as evidence: a 32.5° blind wedge pointing dead ahead. The current model scans a clean 360°. |

### 03_docs/

| File | What it is |
|---|---|
| `PATCH_NOTES.md`      | The 9 fixes applied to the CAD model, before/after bounding box, verification run, and what is still outstanding. |
| `PATCH_NOTES_v2.md`   | The camera relocation: why the LiDAR was 9% blind, what moved, and verification. |
| `PATCH_NOTES_v4.md`   | Rebuild to the revised concept sheets — and the broken-geometry blocker that had made a real medicine bay impossible in every earlier revision. |
| `PATCH_NOTES_v5.md`   | Bay deepened 31 → 117 mm; what was actually blocking it and what it cost. |
| `ViewFile.pdf`        | Reference document. |
| `reference_links.txt` | Scribd links: Robofest Gujarat competition doc + ideation document. |

---

## Quick facts

| | |
|---|---|
| Size limit | 300 × 300 × 300 mm (static; workspace may exceed it) |
| Current model | **282 × 271 × 272 mm** — legal, smallest margin 18 mm |
| LiDAR coverage | clean 360°, scan plane 240 mm above ground |
| Medicine bay | 132 × 117 × 63 mm, **973 cm³** |
| Drive | Ø120 mm wheels, 150 mm wheelbase, 48 mm ground clearance |
| Wheelbase | 150 mm, 30 mm tyre-to-tyre gap |
| Ground clearance | 48 mm |
| Compute | Raspberry Pi 5 (8 GB) + ESP32-P4 module |
| Sensing | 360° LiDAR, 4× ultrasonic, IMU, IR line array, wheel encoders, 4× camera |
| Power | 4S Li-ion 14.8 V 8 Ah, BMS, e-stop |

## Known open items

See `03_docs/PATCH_NOTES_v5.md` for the full list. The big ones:

- **Nothing senses below the LiDAR's 240 mm scan plane** except the two downward pods
  at the wheels. The revised concept sheet dropped the ultrasonics, so a low obstacle
  at mid-height — a trolley bar, a foot, a dropped object — is invisible to every
  sensor. This followed the sheet; it deserves a deliberate decision.
- **The bay is 117 mm deep**, which is a long reach for a staff member retrieving an
  item at the back. A sliding tray would fix it and is legal under the rules' workspace
  clause (static envelope stays under 30 cm; only the deployed tray exceeds it).
- `SidePanel` is on the right flank only, with no mirror on the left.
- `MainController` sits 2.5 mm off the centreline.
- The model is a **massing/layout model** — blocks and cylinders, not manufacturing-ready
  parts. No fasteners, wall thicknesses, or tolerances.
