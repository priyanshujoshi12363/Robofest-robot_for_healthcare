# Order list - MEDIBOT X1 v12

Everything that has to be **bought** to build the v12 robot. Printed parts are not here; they are in
`01_cad_design/print/PRINT_LIST.md`.

Built from `EQUIPMENT_LIST.md` (team-confirmed items) plus every bought part placed in
`RobofestHealthcareBot_v12_FULL.FCStd`.

**Status:**
- **Fixed:** model chosen, order this.
- **Pick:** choose any part that meets the spec.
- **Change:** chosen by the drive calculation (section 10). The CAD needs a small update for it.

No prices: they change by seller. Check the spec column when ordering.

---

## 1. Compute and control

| # | Item | Spec / model | Qty | Status |
|---|---|---|---|---|
| 1 | Main computer | **Raspberry Pi 5, 4 GB** (Ubuntu Server 24.04) | 1 | Fixed |
| 2 | Pi 5 Active Cooler | official | 1 | Fixed |
| 3 | microSD | **64-256 GB A2 microSD** (no SSD needed) | 1 | Fixed |
| 4 | Real-time controller | ESP32-P4-Module-DEV-KIT (XYGStudy) | 1 | Fixed |
| 5 | Powered USB hub | 4-port, USB 3, external power | 1 | Pick |
| 6 | Servo driver | PCA9685 16-channel, I2C | 1 | Fixed |

## 2. Sensors

| # | Item | Spec / model | Qty | Status |
|---|---|---|---|---|
| 7 | LiDAR | Slamtec RPLIDAR A1M8 | 1 | Fixed |
| 8 | Front camera | Raspberry Pi Camera Module 3 (+ 200 mm Pi 5 CSI cable) | 1 | Fixed |
| 9 | Bay camera | **Not needed** (no storage) | 0 | Fixed |
| 10 | Arm camera | small USB camera module (board max 32 x 32 mm) + thin flexible USB cable ~80 cm | 1 | Pick |
| 11 | Ultrasonic sensors | **HC-SR04P** (3.3 V version): 1 front, 1 rear, 1 left, 1 right | **4** | Fixed |
| 12 | IMU | 9-DOF (e.g. MPU-9250 / BNO055 / ICM-20948) | 1 | Pick |
| 13 | Wheel encoders | built into the motors (item 25), nothing extra to buy | 0 | Fixed |
| 14 | Line sensor array | **SmartElex RLS-08** 8-channel analog + digital (run at 3.3 V) | 1 | Fixed |
| 15 | Load cell | **Not needed** (no storage) | 0 | Fixed |
| 16 | Load-cell ADC | **Not needed** (no storage) | 0 | Fixed |
| 17 | Current sensor | **INA226 module + external 10 mOhm shunt**, or **ACS758 50 A** (a plain INA219 board only reads up to 3.2 A; the robot peaks at ~14 A) | 1 | Fixed |
| 18 | Voltage monitor | divider module or INA219 bus-voltage | 1 | Pick |
| 19 | Temperature sensors | **DS18B20 waterproof probe** (taped to the battery) + 1 more for the electronics | 2 | Pick |

## 3. Audio and lights

| # | Item | Spec / model | Qty | Status |
|---|---|---|---|---|
| 20 | Microphone array | **Not needed** (no speech) | 0 | Fixed |
| 21 | Speaker | 40 mm, 3 W | 1 | Pick |
| 22 | Audio amplifier | PAM8403 / MAX98357A class | 1 | Pick |
| 23 | Bay light | **Not needed** (no storage) | 0 | Fixed |
| 24 | Status LEDs | RGB LED strip (side strips L/R) + rear indicator LEDs | 2 strips + 2 | Pick |

## 4. Drive

| # | Item | Spec / model | Qty | Status |
|---|---|---|---|---|
| 25 | Geared DC motors | **Vega 12 V 200 rpm centre-shaft geared motor** (D32 can / D37 gearbox, 6 mm shaft) | 4 | Fixed |
| 26 | Motor drivers | **Cytron MDD3A** dual-channel, 4-16 V, 3 A per channel (2 boards = 4 motors). **Connect directly to the battery** (via fuse, switch, E-stop), no buck needed | 2 | Fixed |
| 27 | Wheels | **7 x 2 cm rubber robot wheel for 6 mm shaft** (with grub screw) | 4 | Fixed |
| 28 | Suspension shocks | **Not needed** (rigid motor clamps) | 0 | Fixed |

## 5. Arm and door (new in v12)

| # | Item | Spec / model | Qty | Status |
|---|---|---|---|---|
| 29 | Servo, all 5 arm joints | **MG996R** (metal gear); the elbow uses printed 24T/16T gears for 270 deg | 5 | Fixed |
| 30 | Servo, elbow 270 deg | **Not needed** (geared MG996R instead) | 0 | Fixed |
| 31 | Servo, bay door | **Not needed** (no storage) | 0 | Fixed |
| 32 | Spare servo | MG996R | 1 | Recommended |
| 33 | Aluminium servo horns | 25T round, for MG996R | 5 | Fixed |
| 34 | Thrust bearing (optional) | 40 mm, for the turntable (or print `Arm_ThrustRing`) | 1 | Optional |
| 35 | Flanged bearings (optional) | 10 mm OD, for the shoulder and wrist idlers (or print `Arm_Idler2/4`) | 2 | Optional |
| 36 | Servo extension leads | 30 cm, JR/Futaba | 6 | Pick |

## 6. Power

| # | Item | Spec / model | Qty | Status |
|---|---|---|---|---|
| 37 | Battery | **Pro-Range A Grade NMC N18650CP 11.1 V 10000 mAh 3C Li-ion pack** (Robu SKU 1000164): 12.6 V max charge, **built-in BMS**, XT60 output. About 3.5 h runtime | 1 | Fixed |
| 38 | BMS | **Not needed**: built into the battery pack. Check its rating is 15 A or more; only if the robot cuts out under load, have a shop fit a Daly Li-ion 3S 30 A BMS | 0 | Fixed |
| 39 | Charger | **Pro-Range 3S Li-ion charger, 12.6 V 5 A, DC 5.5 x 2.5 mm plug** (team choice; about 2.5-3 h for a full charge) | 1 | Fixed |
| 40 | Buck converter, Raspberry Pi | **XL4015 5A DC-DC Step Down Buck Converter Module CC CV with Heatsink**. Set to **5.1 V**, current limit ~4 A | 1 | Fixed |
| 41 | Buck converter, servo driver (PCA9685: arm + door servos) | **300W 20A DC-DC Step Down Buck Converter Module CC CV** (in 6-40 V, out 1.2-36 V). Set to **6.0 V**, current limit ~12 A | 1 | Fixed |
| 42 | Servo rail capacitor | **1000 uF, 16 V** electrolytic, across the PCA9685 servo power terminals (the door servo now shares the 6 V servo buck, so no separate door buck) | 1 | Fixed |
| 43 | Regulator, logic | 3.3 V | 1 | Pick |
| 44 | Power distribution board | with screw terminals | 1 | Pick |
| 45 | Fuses + holders | Blade (ATC) fuses: **15 A x1** (main), **10 A x2** (charge line, servo buck), **7.5 A x2** (motor drivers), **3 A x1** (Pi buck) + **6 inline holders** (30 A, 14-16 AWG) + 1 assortment kit of spares | 6 + 6 + kit | Fixed |
| 46 | Main power switch | rocker, 20 A | 1 | Pick |
| 47 | Emergency stop | mushroom head, NC, latching | 1 | Fixed |
| 48 | Charge port | **Panel-mount DC jack, 5.5 x 2.5 mm (NOT 2.1 mm), rated 5 A or more**, threaded metal type. Centre pin = + (check the charger label with a multimeter), via a 10 A fuse to BMS P+ | 1 | Fixed |
| 49 | Cooling fans | 40 mm, 5 V or 12 V | 2 | Pick |

## 7. Wiring and connectors

| # | Item | Spec | Qty |
|---|---|---|---|
| 50 | Silicone wire | 12 AWG (main 11.1 V battery), 16 AWG (5.1 V), 18 AWG (6 V servo rails), 22 AWG (3.3 V) | ~2 m each |
| 51 | Signal wire / jumpers | 24-28 AWG, Dupont jumpers M-M, M-F, F-F | 1 set |
| 52 | Connectors | **XT60 pairs x3** (battery lead), XT30 pairs, JST-XH kit, Dupont crimp kit | 1 set each |
| 53 | Terminal blocks | 2-4 way | 4 |
| 54 | Heat-shrink, cable ties, spiral wrap | assorted | 1 set |

## 8. Mechanical hardware

| # | Item | Spec | Qty |
|---|---|---|---|
| 55 | Clear acrylic sheet | **Not needed** (solid front cover) | 0 | Fixed |
| 56 | Elbow pivot | **M5 x 70 mm bolt + nut** (optional 2 x 625 bearings) | 1 | Fixed |
| 57 | M3 screws + nuts | 6-20 mm assorted (servo clamps, horns, brackets, shell joins) | 1 kit (~200) |
| 58 | M2 screws + nuts | 6-10 mm (Pi Camera board, small modules) | 1 kit |
| 59 | M2.5 standoffs + screws | Pi 5 mounting | 1 kit |
| 60 | M3 brass standoffs | 10-20 mm (decks, boards) | 1 kit |
| 61 | M3 heat-set inserts | for printed parts | 50 |
| 62 | Double-sided foam tape, Velcro straps | battery strap, sensors | 1 each |

## 9. 3D-printing material

| # | Item | Spec | Qty |
|---|---|---|---|
| 63 | PETG filament | 1.75 mm (about 850 g used) | **1 kg**; buy 2 kg for reprints |
| 64 | TPU 95A filament | 1.75 mm (about 5 g used: door seal, grip pads) | small spool / sample |
| 65 | Epoxy or CA glue | for joining split shells on a 220 mm bed | 1 |

---

## Count summary

| Group | Items | Pieces (approx.) |
|---|---|---|
| Compute and control | 6 | 6 |
| Sensors | 13 | 22 |
| Audio and lights | 5 | 7 |
| Drive | 4 | 16 |
| Arm and door | 8 | 21 |
| Power | 13 | 15 |
| Wiring | 5 | sets |
| Hardware | 8 | kits |
| Print material | 3 | 3 |

## 10. Drive calculation (why these motors and battery)

**Mass:**
- Estimate: printed parts 0.85 kg, motors + wheels 0.7 kg, battery 0.6 kg, servos 0.35 kg, LiDAR + Pi + electronics + wiring 1.2 kg, meds 0.2 kg. Total **about 3.9 kg**.
- Designed for **5 kg** to leave a margin.

**Drive force:**
- Targets: 0.5 m/s top speed, 0.5 m/s2 acceleration, a 5 deg ramp, rolling resistance 0.05.
- Mecanum rollers lose about 30 %, so the efficiency used is 0.7.
- F = 5 x (0.5 + 9.81 sin 5 deg + 0.05 x 9.81) / 0.7 = **13.2 N** total, which is **3.3 N per wheel**.

**Per wheel (60 mm wheel, r = 30 mm):**
- Torque: 3.3 N x 0.03 m = 0.10 N.m, which is **1.0 kg.cm**. With a 2x margin that is **2 kg.cm**.
- Speed: 0.5 / (2 pi x 0.03) x 60 = **160 rpm**.

**Motor:**
- JGA25-370, 12 V, 200 rpm: rated about 2 kg.cm, stall about 6 kg.cm, with a built-in encoder.
- Run at about 80 % PWM for 160 rpm.

**Battery:**
- The motors are 12 V, so a **3S pack (11.1 V, 12.6 V full)** drives them directly.
- The MDD3A drivers (max 16 V) also suit 3S, and the 5.1 V and 6 V bucks run happily from it.
- 4S (16.8 V full) would over-volt both the motors and the drivers.
- Average draw is about 30 W (Pi 8 W, LiDAR 2.5 W, sensors 3 W, driving about 12 W, servos about 5 W).
- The Pro-Range 10 Ah pack (about 111 Wh) gives **about 3.5 h**.

**CAD change needed:**
- The JGA25-370 with encoder is about 70 mm long. The CAD motor block is 35 mm.
- On the front axle the longer motors reach the front ultrasonic sensors.
- The motor brackets and the front ultrasonic positions need a small update before the chassis is printed.

## 11. Battery notes (3S4P, 12 Ah)

- **Cells (if building the pack):** 3000-3500 mAh 18650 rated 8 A or more (e.g. Samsung 30Q / 35E, LG MJ1). At the ~14 A peak each cell carries about 3.5 A. Avoid no-name "9900 mAh" cells.
- **Voltages for the ESP32 code:** full 12.6 V, **go home at 10.5 V**, **shut down at 9.9 V** (3.3 V per cell). Never discharge below 9.0 V.
- Unchanged by the bigger pack: 15 A main fuse, 20 A switch, 12 AWG battery wiring, buck converters, motor drivers.
- Strap the 0.6 kg pack down with two Velcro straps.

## Before printing the chassis

Update the CAD for the JGA25-370 motor length (section 10). Everything on this list can be ordered now.
