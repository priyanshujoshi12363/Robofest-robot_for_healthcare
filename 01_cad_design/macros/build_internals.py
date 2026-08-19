"""build_internals.py - full internal system build for the healthcare bot.

Places every item from the equipment list as a real, correctly-sized,
colour-coded solid inside the existing shell.  Layout follows three rules:

  1. Mass low and central   - battery sits on the chassis floor over the axles
  2. Heat rises and vents   - converters mid-deck, fans on the rear panel
  3. Short signal runs      - compute deck sits directly under the LiDAR and
                              behind the front camera; power stays in the rear bay

Volumes available inside the shell X[50,250] Y[30,270] Z[75,215]:
    REAR BAY    Y[150,268]              - power and drive electronics
    FRONT DECK  Z[158,212], Y[32,146]   - compute and sensing
    UNDER BAY   Z[68,82]                - load cell
    CHASSIS BAND Z[55,80]               - ultrasonics, IR array

Sent to the running FreeCAD session through fc_bridge.py.
"""
import Part
import FreeCAD as App

# ----------------------------------------------------------- colour system
# semantic, so the renders read without a legend
C_PCB      = (0.055, 0.330, 0.155)   # bare PCB green   - compute boards
C_PCB_BLU  = (0.090, 0.220, 0.520)   # blue PCB         - small modules
C_BATT     = (0.700, 0.105, 0.105)   # red              - battery
C_CONV     = (0.930, 0.520, 0.075)   # orange           - power conversion
C_SENSOR   = (0.090, 0.500, 0.860)   # cyan-blue        - sensors
C_ACT      = (0.400, 0.430, 0.480)   # steel            - motors, servos
C_SAFETY   = (0.900, 0.075, 0.075)   # bright red       - e-stop, fuse
C_AUDIO    = (0.520, 0.240, 0.720)   # purple           - mic, speaker
C_WIRE     = (0.140, 0.140, 0.160)   # near-black       - harness
C_ALU      = (0.720, 0.740, 0.780)   # silver           - brackets
C_HEATSINK = (0.780, 0.540, 0.220)   # copper/gold      - heatsink fins
C_GLASS    = (0.620, 0.760, 0.850)   # tinted           - door window
C_DARK     = (0.105, 0.105, 0.125)


def get(label):
    o = doc.getObject(label)
    if o is None:
        o = next((k for k in doc.Objects if k.Label == label), None)
    return o


def put(label, shape, color, transparency=0):
    """Create or replace an object by label."""
    o = get(label)
    if o is None:
        o = doc.addObject("Part::Feature", label.replace(" ", "_"))
    o.Placement = App.Placement()
    o.Shape = shape
    o.Placement = App.Placement()
    o.Label = label
    if o.ViewObject:
        o.ViewObject.ShapeColor = color
        if transparency:
            o.ViewObject.Transparency = transparency
    return o


def bx(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def cyl(r, h, base, axis=(0, 0, 1)):
    return Part.makeCylinder(r, h, App.Vector(*base), App.Vector(*axis))


def pcb(x0, y0, z0, w, d, t=1.6, holes=True):
    """A PCB with 4 mounting holes - reads as a real board, not a slab."""
    b = bx(x0, y0, z0, x0 + w, y0 + d, z0 + t)
    if holes:
        for dx, dy in ((3.5, 3.5), (w - 3.5, 3.5), (3.5, d - 3.5), (w - 3.5, d - 3.5)):
            b = b.cut(cyl(1.4, t + 2, (x0 + dx, y0 + dy, z0 - 1)))
    return b


def standoffs(x0, y0, z0, w, d, h, r=2.6):
    """M3 standoffs under a board."""
    out = []
    for dx, dy in ((3.5, 3.5), (w - 3.5, 3.5), (3.5, d - 3.5), (w - 3.5, d - 3.5)):
        out.append(cyl(r, h, (x0 + dx, y0 + dy, z0)))
    return Part.makeCompound(out)


def finned(x0, y0, z0, w, d, h, n=11):
    """Finned heatsink block."""
    fins = []
    p = float(w) / n
    for i in range(n):
        fins.append(bx(x0 + i * p, y0, z0, x0 + i * p + p * 0.45, y0 + d, z0 + h))
    fins.append(bx(x0, y0, z0, x0 + w, y0 + d, z0 + 2.0))
    return Part.makeCompound(fins)


def connector(x, y, z, w=15, d=8, h=11):
    return bx(x, y, z, x + w, y + d, z + h)


made = []


def log(label, shape, color, transparency=0):
    try:
        o = put(label, shape, color, transparency)
        b = o.Shape.BoundBox
        made.append((label, b.XLength, b.YLength, b.ZLength))
        return o
    except Exception as e:
        print("  !! %-26s %s" % (label, str(e)[:60]))
        return None


print("=" * 70)
print("  BUILDING INTERNAL SYSTEM")
print("=" * 70)

# ============================================================ 1. COMPUTE DECK
# Front upper deck, Z158-212, directly under the LiDAR and behind the camera.
print("\n[1] COMPUTE DECK  (front upper, Z 158-212)")

# --- Raspberry Pi 5 8GB : 85 x 56 x 17 over connectors
PI_X, PI_Y, PI_Z = 62.0, 40.0, 162.0
log("MountPlate_Compute", bx(56, 34, 158, 244, 146, 161), C_ALU)
log("Standoffs_Pi", standoffs(PI_X, PI_Y, 161, 85, 56, 6), C_ALU)
log("RaspberryPi5", pcb(PI_X, PI_Y, PI_Z, 85, 56), C_PCB)
# Pi ports along one edge + SoC
log("Pi5_Ports", Part.makeCompound([
    bx(PI_X + 2, PI_Y, PI_Z + 1.6, PI_X + 18, PI_Y + 16, PI_Z + 15),      # USB3
    bx(PI_X + 22, PI_Y, PI_Z + 1.6, PI_X + 38, PI_Y + 16, PI_Z + 15),     # USB2
    bx(PI_X + 44, PI_Y, PI_Z + 1.6, PI_X + 60, PI_Y + 14, PI_Z + 14),     # ethernet
]), C_ALU)
log("Pi5_GPIO", bx(PI_X + 30, PI_Y + 51, PI_Z + 1.6, PI_X + 81, PI_Y + 56, PI_Z + 10),
    C_DARK)
log("Pi5_SoC", bx(PI_X + 34, PI_Y + 22, PI_Z + 1.6, PI_X + 50, PI_Y + 38, PI_Z + 4.6),
    C_DARK)
# Active cooler with fan
log("Pi5_ActiveCooler", finned(PI_X + 4, PI_Y + 18, PI_Z + 5, 60, 34, 14), C_HEATSINK)
log("Pi5_CoolerFan", cyl(15, 8, (PI_X + 70, PI_Y + 28, PI_Z + 6)), C_DARK)
log("Pi5_SSD", bx(PI_X + 6, PI_Y + 3, PI_Z - 5.5, PI_X + 34, PI_Y + 17, PI_Z - 1.5),
    C_PCB_BLU)

# --- ESP32-P4-Module-DEV-KIT : real-time controller
ES_X, ES_Y, ES_Z = 160.0, 40.0, 162.0
log("Standoffs_ESP32", standoffs(ES_X, ES_Y, 161, 58, 30, 6), C_ALU)
log("ESP32P4_DevKit", pcb(ES_X, ES_Y, ES_Z, 58, 30), C_PCB_BLU)
log("ESP32P4_Shield", bx(ES_X + 16, ES_Y + 8, ES_Z + 1.6, ES_X + 38, ES_Y + 24, ES_Z + 4.6),
    C_ALU)
log("ESP32P4_USBC", bx(ES_X + 22, ES_Y - 1, ES_Z + 1.6, ES_X + 32, ES_Y + 4, ES_Z + 5),
    C_ALU)
log("ESP32P4_Header", Part.makeCompound([
    bx(ES_X + 2, ES_Y + 26, ES_Z + 1.6, ES_X + 56, ES_Y + 28.5, ES_Z + 9),
    bx(ES_X + 2, ES_Y + 1.5, ES_Z + 1.6, ES_X + 56, ES_Y + 4, ES_Z + 9)]), C_DARK)

# --- Powered USB hub
log("USBHub_Powered", pcb(160, 80, 162, 80, 30), C_PCB_BLU)
log("USBHub_Ports", Part.makeCompound([
    bx(162 + i * 18, 80, 163.6, 162 + i * 18 + 14, 87, 170) for i in range(4)]), C_ALU)

# --- IMU, mounted near the centre of rotation
log("IMU_9DOF", pcb(138, 118, 162, 26, 16, 1.6, False), C_SENSOR)
log("IMU_Chip", bx(146, 124, 163.6, 154, 132, 165.4), C_DARK)

# --- Audio
log("AudioAmp", pcb(205, 118, 162, 34, 22, 1.6, False), C_AUDIO)
log("MicArray_4ch", cyl(35, 6, (150, 88, 200)), C_AUDIO)
log("MicArray_Capsules", Part.makeCompound([
    cyl(3.5, 4, (150 + 26 * c, 88 + 26 * s, 205))
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1))]), C_DARK)
log("Speaker_40mm", cyl(21, 18, (206, 88, 186)), C_AUDIO)
log("Speaker_Cone", cyl(15, 4, (206, 88, 203)), C_DARK)

# ======================================================= 2. POWER / REAR BAY
print("\n[2] POWER BAY  (rear, Y 150-268)")

# --- 4S Li-ion pack, lowest and most central mass
log("BatteryPack_4S", bx(85, 160, 82, 215, 230, 120), C_BATT)
log("Battery_Wrap", Part.makeCompound([
    bx(85, 160, 118, 215, 230, 120), bx(85, 160, 82, 215, 230, 84)]), C_DARK)
log("Battery_XT60", connector(142, 152, 96, 16, 9, 16), (0.85, 0.30, 0.05))
log("Battery_Strap", Part.makeCompound([
    bx(108, 158, 80, 118, 232, 123), bx(182, 158, 80, 192, 232, 123)]), C_ALU)
log("BMS_4S_20A", pcb(100, 166, 122, 58, 26), C_PCB_BLU)
log("TempSensor_Batt", cyl(3, 12, (172, 172, 121), (0, 0, 1)), C_SENSOR)

# --- motor drivers, one per axle pair, on the mid deck
log("MountPlate_Power", bx(58, 156, 128, 242, 236, 131), C_ALU)
for tag, x0 in (("Front", 62.0), ("Rear", 178.0)):
    log("MotorDriver_%s" % tag, pcb(x0, 160, 132, 60, 54), C_PCB_BLU)
    log("MotorDriver_%s_HS" % tag, finned(x0 + 6, 166, 133.6, 48, 20, 16, 7), C_HEATSINK)
    log("MotorDriver_%s_Term" % tag,
        bx(x0 + 4, 212, 133.6, x0 + 56, 218, 143), C_ALU)

# --- power distribution
log("PowerDistBoard", pcb(126, 160, 132, 48, 54), C_CONV)
log("PDB_Terminals", Part.makeCompound([
    bx(129, 163 + i * 12, 133.6, 171, 171 + i * 12, 140) for i in range(4)]), C_ALU)

log("Buck_5V1_Pi", pcb(62, 224, 132, 65, 34), C_CONV)
log("Buck_5V1_Coil", cyl(9, 12, (94, 241, 133.6)), C_DARK)
log("Buck_6V_Servo", pcb(135, 224, 132, 65, 34), C_CONV)
log("Buck_6V_Coil", cyl(9, 12, (167, 241, 133.6)), C_DARK)
log("Reg_3V3_Logic", pcb(208, 224, 132, 34, 26), C_CONV)

log("CurrentSensor_INA219", pcb(126, 222, 158, 26, 20, 1.6, False), C_SENSOR)
log("VoltageMonitor", pcb(158, 222, 158, 26, 20, 1.6, False), C_SENSOR)
log("TerminalBlock", Part.makeCompound([
    bx(190, 220 + i * 11, 158, 236, 229 + i * 11, 168) for i in range(2)]), C_ALU)

# --- protection and control, rear panel
log("MainFuse_Holder", bx(62, 168, 162, 122, 190, 184), C_SAFETY)
log("MainFuse_Cap", cyl(9, 8, (92, 179, 184)), C_DARK)
log("EStop_Body", bx(196, 248, 150, 218, 268, 172), C_DARK)
log("EStop_Mushroom", cyl(15, 14, (207, 268, 161), (0, 1, 0)), C_SAFETY)
log("MainSwitch", bx(170, 262, 150, 190, 272, 166), C_SAFETY)
log("ChargePort", cyl(9, 12, (155, 264, 157), (0, 1, 0)), C_ALU)
log("ChargePort_Ring", cyl(12, 4, (155, 268, 157), (0, 1, 0)), C_DARK)

# --- thermal management, rear exhaust
for tag, x0 in (("L", 64.0), ("R", 196.0)):
    log("CoolingFan_%s" % tag, bx(x0, 256, 186, x0 + 40, 266, 208), C_DARK)
    log("CoolingFan_%s_Rotor" % tag, cyl(16, 6, (x0 + 20, 258, 197), (0, 1, 0)), C_ALU)
    log("FanGrille_%s" % tag, Part.makeCompound([
        bx(x0 + 2, 266, 188 + i * 4, x0 + 38, 268, 190 + i * 4) for i in range(5)]), C_ALU)
log("TempSensor_Elec", cyl(3, 10, (150, 240, 158)), C_SENSOR)

# ==================================================== 3. MEDICINE BAY SYSTEM
print("\n[3] MEDICINE BAY  (door, lock, weight, lighting)")

# --- the door that was missing: side-hinged, polycarbonate window
DOOR_X0, DOOR_X1 = 78.0, 222.0
DOOR_Z0, DOOR_Z1 = 77.0, 158.0
door = bx(DOOR_X0, 21.0, DOOR_Z0, DOOR_X1, 27.0, DOOR_Z1)
win = bx(DOOR_X0 + 14, 19.0, DOOR_Z0 + 12, DOOR_X1 - 14, 29.0, DOOR_Z1 - 12)
log("BayDoor_Frame", door.cut(win), (0.93, 0.93, 0.94))
log("BayDoor_Window", bx(DOOR_X0 + 14, 22.0, DOOR_Z0 + 12, DOOR_X1 - 14, 26.0,
                         DOOR_Z1 - 12), C_GLASS, 62)
log("BayDoor_Handle", bx(DOOR_X0 + 4, 15.0, 105.0, DOOR_X0 + 12, 21.0, 130.0), C_ALU)
log("BayDoor_Hinges", Part.makeCompound([
    cyl(4.5, 22, (DOOR_X1 - 2, 24, 88)), cyl(4.5, 22, (DOOR_X1 - 2, 24, 138))]), C_ALU)
log("BayDoor_Seal", bx(DOOR_X0 + 1, 27.0, DOOR_Z0 + 1, DOOR_X1 - 1, 28.5, DOOR_Z1 - 1)
    .cut(bx(DOOR_X0 + 5, 26, DOOR_Z0 + 5, DOOR_X1 - 5, 30, DOOR_Z1 - 5)), C_DARK)

# --- servo lock and door state switch
log("DoorLock_Servo", bx(84, 30, 108, 124, 50, 128), C_ACT)
log("DoorLock_Horn", cyl(5, 22, (86, 40, 118), (-1, 0, 0)), C_ALU)
log("DoorLock_Bolt", bx(72, 36, 114, 86, 44, 122), C_ALU)
log("DoorSwitch_Limit", bx(206, 30, 140, 218, 42, 148), C_SENSOR)
log("DoorSwitch_Lever", bx(204, 29, 143, 218, 31, 145), C_ALU)

# --- weight sensing under the bay floor
log("LoadCell_Bar", bx(110, 78, 68, 190, 91, 81), C_ALU)
log("LoadCell_Gauge", bx(140, 79, 74, 160, 90, 76), C_SENSOR)
log("LoadCell_Mounts", Part.makeCompound([
    cyl(5, 14, (118, 84, 66)), cyl(5, 14, (182, 84, 66))]), C_ACT)
log("HX711_ADC", pcb(198, 78, 70, 34, 21, 1.6, False), C_PCB_BLU)

# --- bay lighting and inspection camera already exist; add drivers
log("BayLED_Driver", pcb(96, 120, 150, 30, 20, 1.6, False), C_CONV)

# ================================================ 4. DRIVE AND WHEEL SENSING
print("\n[4] DRIVE  (encoders, brackets)")
MOTORS = {"FL": (60.0, 58.0), "FR": (205.0, 58.0),
          "RL": (60.0, 208.0), "RR": (205.0, 208.0)}
for tag, (mx, my) in MOTORS.items():
    xc = mx + 17.5
    log("Encoder_%s" % tag, cyl(13, 7, (xc, my + 24, 60), (0, 1, 0)), C_SENSOR)
    log("Encoder_%s_Disc" % tag, cyl(11, 2, (xc, my + 26, 60), (0, 1, 0)), C_DARK)
    log("MotorBracket_%s" % tag, Part.makeCompound([
        bx(mx - 4, my - 3, 44, mx + 39, my + 3, 76),
        bx(mx - 4, my + 21, 44, mx + 39, my + 27, 76)]), C_ALU)

# ============================================== 5. EXTERNAL SENSING (rebuilt)
print("\n[5] EXTERNAL SENSORS  (ultrasonic ring, IR array)")
# Four ultrasonics on the chassis band - this also closes the low blind band
# under the LiDAR scan plane that dropping them had opened up.
US = {"FL": (58.0, 26.0), "FR": (197.0, 26.0),
      "RL": (58.0, 259.0), "RR": (197.0, 259.0)}
for tag, (ux, uy) in US.items():
    face = -1 if tag[0] == "F" else 1
    yb = uy if face < 0 else uy + 15
    log("Ultrasonic_%s" % tag, bx(ux, uy, 58, ux + 45, uy + 15, 73), C_PCB_BLU)
    log("Ultrasonic_%s_Cans" % tag, Part.makeCompound([
        cyl(8, 6, (ux + 11, yb, 65.5), (0, face, 0)),
        cyl(8, 6, (ux + 34, yb, 65.5), (0, face, 0))]), C_ALU)
log("IRArray_Line", bx(118, 34, 55, 182, 50, 60), C_PCB_BLU)
log("IRArray_Emitters", Part.makeCompound([
    cyl(2.5, 4, (124 + i * 11, 42, 52)) for i in range(6)]), C_SENSOR)

# ================================================================ 6. HARNESS
print("\n[6] WIRING HARNESS")


def loom(pts, r=4.5):
    sp = Part.BSplineCurve()
    sp.interpolate([App.Vector(*p) for p in pts])
    e = sp.toShape()
    prof = Part.Wire([Part.Circle(App.Vector(*pts[0]),
                                  e.tangentAt(e.FirstParameter), r).toShape()])
    return Part.Wire([e]).makePipeShell([prof], True, True)


LOOMS = [
    ("Harness_Power_Main", [(150, 152, 100), (150, 168, 126), (150, 190, 131)], 6.0),
    ("Harness_Drive_L", [(92, 200, 132), (78, 190, 110), (72, 120, 84), (77, 82, 66)], 5.0),
    ("Harness_Drive_R", [(208, 200, 132), (222, 190, 110), (228, 120, 84), (223, 82, 66)], 5.0),
    ("Harness_Compute", [(150, 200, 140), (170, 190, 165), (196, 150, 168),
                         (180, 100, 166), (150, 70, 166)], 4.5),
    ("Harness_Sensor_Front", [(150, 60, 165), (150, 46, 150), (150, 40, 120)], 4.0),
]
for name, pts, r in LOOMS:
    try:
        log(name, loom(pts, r), C_WIRE)
    except Exception as e:
        print("  !! %-26s loom failed: %s" % (name, str(e)[:50]))

doc.recompute()

# ================================================================== SUMMARY
print("\n" + "=" * 70)
print("  BUILT %d COMPONENTS" % len(made))
print("=" * 70)
for label, w, d, h in made:
    print("  %-26s %7.1f x %7.1f x %7.1f mm" % (label, w, d, h))

report()
bad = [o.Label for o in solids() if not o.Shape.isValid()]
print("  invalid shapes: %s" % (", ".join(bad) if bad else "none"))
print("  total objects in document: %d" % len(doc.Objects))
