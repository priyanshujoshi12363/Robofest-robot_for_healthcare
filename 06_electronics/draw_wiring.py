import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = "D:/robo_fest/06_electronics/"
C = dict(pi="#c51a4a", esp="#1f6feb", i2c="#8250df", pwm="#d4a017", motor="#2da44e", sens="#0a7ea4", pwr="#cf222e", gnd="#333333", usb="#57606a", safe="#e36209")


def canvas(title, sub):
    fig, ax = plt.subplots(figsize=(26, 17))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 75)
    ax.axis("off")
    ax.text(50, 74.5, title, ha="center", va="top", fontsize=22, weight="bold")
    ax.text(50, 72.3, sub, ha="center", va="top", fontsize=12, color="#555")
    return fig, ax


def box(ax, x, y, w, h, title, lines, col, fs=9.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.8", fc=col + "18", ec=col, lw=2.2))
    ax.text(x + w / 2, y + h - 0.6, title, ha="center", va="top", fontsize=fs + 2.5, weight="bold", color=col)
    for i, t in enumerate(lines):
        ax.text(x + 0.6, y + h - 3.0 - i * 1.32, t, ha="left", va="top", fontsize=fs, family="monospace")


def wire(ax, pts, col, label=None, lp=None, lw=2.4, arrow=True, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle="round")
    if arrow:
        ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, mutation_scale=18))
    if label:
        if lp is None:
            a, b = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
            lp = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ax.text(lp[0], lp[1], label, ha="center", va="center", fontsize=8.8, color=col, weight="bold",
                bbox=dict(fc="white", ec=col, lw=0.8, boxstyle="round,pad=0.25"))


def signals():
    fig, ax = canvas("MEDIBOT X1 — signal wiring", "Raspberry Pi 5 = brain · Waveshare ESP32-P4-Module-DEV-KIT = real-time control · all grounds common")
    box(ax, 1, 52, 21, 15, "Raspberry Pi 5 (8 GB)", [
        "USB3-1  Front webcam (Quantron)",
        "USB3-2  Powered USB hub",
        "        -> Left gripper webcam",
        "        -> Right gripper webcam",
        "USB2-1  RPLIDAR A1M8 (USB adapter)",
        "USB2-2  ESP32-P4  Type-C UART port",
        "USB-C   5V/5A PD buck (power)",
    ], C["pi"])
    box(ax, 1, 37, 21, 12, "USB devices", [
        "RPLIDAR A1M8   360 deg scan",
        "Front webcam   YOLO / QR / ArUco",
        "Gripper cams   grip check (L,R)",
        "Hub powered from 5V logic rail",
        "(Pi 5 ports limited to 1.6 A)",
    ], C["usb"])
    box(ax, 1, 21, 21, 13, "RLS-08 line sensor", [
        "VCC  5V logic rail",
        "GND  GND",
        "S1..S8 -> SN74LVC14A #2/#3",
        "        -> MCP23017 GPA0..GPA7",
        "(LVC14 inverts: 1 = line seen",
        " becomes 0, fixed in firmware)",
    ], C["sens"])
    box(ax, 1, 1.5, 21, 17, "8 x HC-SR04 ultrasonic", [
        "VCC 5V rail, GND",
        "TRIG0..7 <- 74HCT238 Y0..Y7",
        "  238: A0-A2 = GPIO2/3/4",
        "       E3 = GPIO48 (TRIG)",
        "       E1,E2 = GND, VCC 5V",
        "ECHO0..7 -> 74HCT4051 Y0..Y7",
        "  4051: S0-S2 = GPIO2/3/4",
        "        E,VEE = GND, Z -> LVC14",
        "0,1 front  2,3 right",
        "4,5 rear   6,7 left",
    ], C["sens"], fs=9)
    box(ax, 27, 21, 21, 46, "ESP32-P4 (Waveshare DEV-KIT)", [
        "GPIO7   I2C SDA  (shared bus)",
        "GPIO8   I2C SCL",
        "",
        "GPIO20  ENC FL-A    PCNT0",
        "GPIO21  ENC FL-B",
        "GPIO22  ENC RL-A    PCNT1",
        "GPIO23  ENC RL-B",
        "GPIO26  ENC FR-A    PCNT2",
        "GPIO27  ENC FR-B",
        "GPIO32  ENC RR-A    PCNT3",
        "GPIO33  ENC RR-B",
        "",
        "GPIO46  MOTOR_EN  (10k to GND)",
        "GPIO47  SERVO_OE  (10k to 3V3)",
        "",
        "GPIO2   US_SEL A0",
        "GPIO3   US_SEL A1",
        "GPIO4   US_SEL A2",
        "GPIO48  US_TRIG",
        "GPIO5   US_ECHO  (via LVC14)",
        "GPIO0   MCP23017 INTA",
        "",
        "Spare: GPIO1",
        "Do not use: 6-19, 24-25, 28-31,",
        " 34-45, 49-54 (on-board), 36 strap",
        "3V3 pin -> 3.3V logic chips",
        "Power + data: USB-C UART <- Pi",
    ], C["esp"], fs=9.2)
    box(ax, 27, 1.5, 21, 16, "SN74LVC14A x3 (3.3 V supply)", [
        "5V signals -> safe 3.3V (inverting)",
        "#1: ENC FL A/B, RL A/B, FR A/B",
        "#2: ENC RR A/B, LINE S1..S4",
        "#3: LINE S5..S8, US_ECHO,",
        "    1 spare (input to GND)",
        "VCC 3V3, 100nF on each chip",
        "Encoders -> GPIO direct",
        "Line -> MCP23017 GPA0..7",
    ], C["sens"], fs=9)
    ax.plot([52, 52], [8, 66], color=C["i2c"], lw=5)
    ax.text(52.6, 69.5, "I2C bus 400 kHz 3.3 V", ha="center", va="center", fontsize=10, color=C["i2c"], weight="bold")
    wire(ax, [(48, 64), (52, 64)], C["i2c"], arrow=False, lw=4)
    box(ax, 55, 56, 14, 11, "PCA9685 #1  0x40", ["SERVOS, 50 Hz", "VCC 3V3, V+ unused", "OE <- GPIO47", "Servo power from", "6V servo rail"], C["pwm"])
    box(ax, 55, 42, 14, 11, "PCA9685 #2  0x41", ["MOTORS, 1.5 kHz", "A0 jumper bridged", "OE -> GND", "CH0..7 -> AHCT08"], C["pwm"])
    box(ax, 55, 26, 14, 13, "MCP23017  0x20", ["VDD 3V3, RESET 3V3", "GPA0..7 <- line S1..S8", "GPB0  START btn", "GPB1  ARM btn", "GPB2  E-STOP OK", "GPB3/4 LED grn/red", "GPB5..7 spare"], C["i2c"])
    box(ax, 55, 9, 14, 14, "Other I2C", ["ADS1115   0x48", " A0 = battery /4.7", " (100k / 27k 1%)", "ICM-20948 0x68", " IMU, 3V3", "ES8311    0x18", " on-board codec"], C["i2c"])
    for y in (61.5, 47.5, 32.5, 16):
        wire(ax, [(52, y), (55, y)], C["i2c"], arrow=False, lw=3)
    box(ax, 74, 54, 25, 13.5, "10 servos", [
        "CH0  L base yaw   MG996R",
        "CH1  L shoulder   MG996R",
        "CH2  L elbow      MG996R",
        "CH3  L wrist      MG90S",
        "CH4  L gripper    MG90S",
        "CH8..CH12  same for RIGHT arm",
        "Signal only from PCA; V+/GND",
        "from 6V rail distribution board",
    ], C["pwm"], fs=9.2)
    wire(ax, [(69, 61.5), (74, 61.5)], C["pwm"], "PWM")
    box(ax, 72, 42, 10, 11, "SN74AHCT08 x2", ["8 AND gates, 5V", "A = PCA CHn", "B = MOTOR_EN", "Y -> MDD3A", "EN low = STOP"], C["safe"], fs=8.6)
    wire(ax, [(69, 47.5), (72, 47.5)], C["pwm"])
    box(ax, 85, 40, 14, 13, "2 x Cytron MDD3A", ["#1 LEFT side", " M1A/M1B <- CH0/1 FL", " M2A/M2B <- CH2/3 RL", "#2 RIGHT side", " M1A/M1B <- CH4/5 FR", " M2A/M2B <- CH6/7 RR", "VB = motor rail"], C["motor"], fs=8.8)
    wire(ax, [(82, 47.5), (85, 47.5)], C["safe"])
    wire(ax, [(48, 48.2), (50, 48.2), (50, 40.7), (77, 40.7), (77, 42)], C["safe"], "MOTOR_EN  GPIO46", (71, 40.7), lw=2)
    wire(ax, [(48, 46.8), (50.8, 46.8), (50.8, 58), (55, 58)], C["safe"], "SERVO_OE\nGPIO47", (49.6, 54), lw=2)
    box(ax, 74, 25, 25, 11, "MCP23017 side", ["START, ARM: push buttons to GND", "  (internal pull-ups)", "E-STOP OK: contactor aux NO -> 3V3,", "  10k pull-down", "LEDs: 560 ohm to GND"], C["i2c"], fs=9)
    wire(ax, [(69, 30), (74, 30)], C["i2c"])
    box(ax, 74, 4, 25, 17, "4 x Johnson RMCS-3070 + encoder", [
        "FL, RL (left)  FR, RR (right)",
        "Red/Black  motor +/- -> MDD3A",
        "Enc VCC 5V, GND",
        "Enc A, B -> SN74LVC14A #1/#2",
        "  -> GPIO20..33 (PCNT x4)",
        "Check: stall current vs MDD3A",
        "  3 A cont / 5 A peak per ch",
    ], C["motor"], fs=9)
    wire(ax, [(92, 40), (92, 21)], C["motor"], "motor power")
    wire(ax, [(74, 7), (48, 7)], C["sens"], "ENC A/B x8 (5V)")
    wire(ax, [(37.5, 17.5), (37.5, 21)], C["sens"], "8 ENC + ECHO (3.3V)", (41, 19.2))
    wire(ax, [(22, 25), (25.5, 25), (25.5, 12.5), (27, 12.5)], C["sens"], "S1..S8", (25.5, 20))
    wire(ax, [(48, 12), (53.5, 12), (53.5, 28), (55, 28)], C["sens"], arrow=True, lw=2)
    wire(ax, [(22, 5), (27, 5)], C["sens"], "ECHO (Z)")
    wire(ax, [(27, 44.2), (23.5, 44.2), (23.5, 15), (22, 15)], C["sens"], "A0-A2\nTRIG", (23.5, 38))
    wire(ax, [(11, 52), (11, 49)], C["usb"], "USB")
    wire(ax, [(22, 54), (27, 60)], C["usb"], "USB serial\n921600", (24, 57.5))
    fig.savefig(OUT + "wiring_signals.png", dpi=80, bbox_inches="tight")


def power():
    fig, ax = canvas("MEDIBOT X1 — power wiring", "One 3S3P Li-ion pack (9.0–12.6 V) · every branch fused · E-stop cuts motors and servos, the Pi keeps running")
    box(ax, 1, 50, 16, 16, "Battery 3S3P", ["Molicel P42A", "10.8 V nom, 12.6 V full", "12.6 Ah, built-in BMS", "XT60 out", "12 AWG"], C["pwr"])
    box(ax, 20, 54, 12, 9, "Master isolator", ["DC rated", "robot ON/OFF"], C["pwr"])
    box(ax, 35, 54, 11, 9, "Main fuse", ["40 A", "in holder"], C["pwr"])
    box(ax, 49, 52, 9, 13, "+ busbar", ["12 AWG in", "branches out", "- busbar =", "star ground"], C["pwr"])
    wire(ax, [(17, 58.5), (20, 58.5)], C["pwr"], lw=4)
    wire(ax, [(32, 58.5), (35, 58.5)], C["pwr"], lw=4)
    wire(ax, [(46, 58.5), (49, 58.5)], C["pwr"], lw=4)
    box(ax, 63, 58, 18, 9, "F1 5 A -> Pi supply", ["DC-DC USB-C PD", "5 V / 5 A", "-> Pi 5 USB-C"], C["pi"])
    box(ax, 84, 58, 15, 9, "Raspberry Pi 5", ["powers ESP32-P4", "over USB data cable", "(ESP 5V header unused)"], C["pi"])
    wire(ax, [(58, 62.5), (63, 62.5)], C["pwr"], lw=3)
    wire(ax, [(81, 62.5), (84, 62.5)], C["pi"], lw=3)
    box(ax, 63, 45, 18, 11, "F2 3 A -> 5 V logic", ["Pololu D36V50F5", "5 V / 5.5 A", "22 AWG branches"], C["sens"])
    box(ax, 84, 40, 15, 16, "5 V logic loads", ["8 x HC-SR04", "RLS-08", "4 encoders", "74HCT238, 4051", "2 x AHCT08", "Powered USB hub", "(cams, LiDAR power)"], C["sens"], fs=9)
    wire(ax, [(58, 55), (60, 55), (60, 50.5), (63, 50.5)], C["pwr"], lw=3)
    wire(ax, [(81, 50.5), (84, 50.5)], C["sens"], lw=3)
    box(ax, 63, 31, 18, 11, "3.3 V logic", ["from ESP32-P4 3V3 pin", "PCA9685 x2 VCC, MCP23017", "ADS1115, ICM-20948", "LVC14 x3  (< 50 mA)"], C["esp"], fs=9)
    box(ax, 22, 27, 18, 19, "Safety chain", ["E-STOP 22 mm, NC, latching", "in series with contactor coil", "", "Coil: + bus -> F7 1 A ->", " E-STOP NC -> coil -> GND", " flyback diode across coil", "Aux NO -> MCP23017 GPB2", "  (ESP sees E-STOP)"], C["safe"], fs=9)
    box(ax, 44, 30, 14, 13, "Contactor", ["NO main contacts", "12 V coil", "closed = drive +", "servos powered"], C["safe"])
    wire(ax, [(53.5, 52), (53.5, 43)], C["pwr"], "+12 V", lw=4)
    wire(ax, [(40, 36.5), (44, 36.5)], C["safe"], "coil")
    wire(ax, [(51, 30), (51, 26)], C["safe"], "switched +", lw=4)
    ax.plot([8, 95], [26, 26], color=C["safe"], lw=5)
    for x, t, l in ((3, "F3 10 A", ["MDD3A #1 VB", "left motors", "1000 uF 35V", "16 AWG"]),
                    (26, "F4 10 A", ["MDD3A #2 VB", "right motors", "1000 uF 35V", "16 AWG"]),
                    (49, "F5 15 A", ["6 V servo buck", "300 W / 20 A", "set 6.0 V, 470 uF", "-> servo board"]),
                    (72, "F6 3 A", ["spare branch", "(fan / lights)", "", ""])):
        box(ax, x, 9, 19, 13, t, l, C["motor"] if x < 49 else C["pwm"] if x == 49 else C["gnd"])
        wire(ax, [(x + 9.5, 26), (x + 9.5, 22)], C["safe"], lw=3)
    box(ax, 49, 0.5, 50, 6.5, "6 V servo distribution", ["14 AWG trunk -> 2 x 5-way blocks (L arm, R arm) -> servo V+/GND,  signals from PCA9685 #1", "Each MG996R stall ~2.5 A: never power servos from the PCA9685 V+ screw terminal"], C["pwm"], fs=9)
    wire(ax, [(58.5, 9), (58.5, 7)], C["pwm"], lw=3)
    box(ax, 1, 30, 16, 16, "Battery monitor", ["+ bus -> 100k -> node", "node -> 27k -> GND", "node -> ADS1115 A0", "12.6 V -> 2.68 V", "100 nF node to GND", "low batt < 9.9 V"], C["esp"], fs=9)
    box(ax, 1, 0.5, 45, 6.5, "Grounds", ["All GND to the - busbar: battery -, drivers, bucks, Pi, ESP, sensors", "One star point, no ground loops, 12 AWG battery - to busbar"], C["gnd"], fs=9)
    fig.savefig(OUT + "wiring_power.png", dpi=80, bbox_inches="tight")


signals()
power()
