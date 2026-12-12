# MEDIBOT X1 — Pin map and wiring

Hardware: Raspberry Pi 5 · Waveshare ESP32-P4-Module-DEV-KIT (P4 + C6) · 4 × Johnson RMCS-3070 encoder motors · 2 × Cytron MDD3A · 6 × MG996R + 4 × MG90S · 2 × PCA9685 · MCP23017 · ADS1115 · ICM-20948 · RLS-08 · 8 × HC-SR04 · RPLIDAR A1M8 · 3 × USB webcams · 3S3P Li-ion.

![signals](wiring_signals.png)

![power](wiring_power.png)

Firmware constants: [`esp32/pins.h`](esp32/pins.h). Redraw the diagrams with `python draw_wiring.py`.

---

## Who does what

| Board | Job |
|---|---|
| Raspberry Pi 5 | Cameras, YOLO, QR / ArUco, red zones, LiDAR, mission state machine, arm angles |
| ESP32-P4 | Wheel PWM + encoders + speed PID, line following, servos, ultrasonics, IMU, battery, buttons, E-stop sense, watchdog |
| ESP32-C6 | Wi-Fi for the P4 (phone status page and phone stop) |

Pi ↔ ESP32: USB cable from a Pi USB2 port to the ESP32 **Type-C UART** port. 921600 baud. It also powers the ESP32. If the ESP hears nothing from the Pi for 300 ms it drops `MOTOR_EN`.

---

## ESP32-P4 GPIO

| GPIO | Signal | Goes to | Notes |
|---|---|---|---|
| 7 | I2C SDA | PCA9685 ×2, MCP23017, ADS1115, ICM-20948 | Shared with the on-board codec (0x18), no address clash |
| 8 | I2C SCL | same | 400 kHz |
| 20 / 21 | ENC FL A / B | LVC14 #1 | PCNT unit 0 |
| 22 / 23 | ENC RL A / B | LVC14 #1 | PCNT unit 1 |
| 26 / 27 | ENC FR A / B | LVC14 #1 | PCNT unit 2 |
| 32 / 33 | ENC RR A / B | LVC14 #2 | PCNT unit 3 |
| 46 | MOTOR_EN | AHCT08 ×2, all 8 B inputs | 10 k to GND: motors stop if the ESP resets |
| 47 | SERVO_OE | PCA9685 #1 OE | 10 k to 3V3: servos limp until the ESP enables them |
| 2 / 3 / 4 | US_SEL A0 / A1 / A2 | 74HCT238 A0–A2 and 74HCT4051 S0–S2 | Picks one of 8 ultrasonics |
| 48 | US_TRIG | 74HCT238 E3 | 10 µs pulse |
| 5 | US_ECHO | LVC14 #3 ← 4051 Z | Inverted: measure the LOW pulse |
| 0 | MCP_INTA | MCP23017 INTA | Line / button change interrupt |
| 1 | spare | — | |

**Do not use:** 6, 9–19 (C6 link, audio), 24–25 (USB), 28–31, 34, 49–52 (Ethernet), 35 (BOOT), 36 (strap), 37–38 (UART0 console), 39–45 (SD card), 53–54.

Check every GPIO against the silkscreen on your board's 40-pin header before soldering.

---

## I2C devices

| Address | Chip | Power | Job |
|---|---|---|---|
| 0x40 | PCA9685 #1 | VCC 3V3 | 10 servo signals, 50 Hz |
| 0x41 | PCA9685 #2 (A0 bridged) | VCC 3V3, OE to GND | 8 motor PWM, 1.5 kHz |
| 0x20 | MCP23017 | VDD 3V3, RESET to 3V3, A0–A2 to GND | Line sensor + buttons + LEDs |
| 0x48 | ADS1115 | 3V3, ADDR to GND | Battery voltage |
| 0x68 | ICM-20948 | 3V3 | Heading for turns |
| 0x18 | ES8311 | on board | Board audio codec |

## PCA9685 #1 — servos (signal only)

| CH | Left arm | CH | Right arm |
|---|---|---|---|
| 0 | Base yaw MG996R | 8 | Base yaw MG996R |
| 1 | Shoulder MG996R | 9 | Shoulder MG996R |
| 2 | Elbow MG996R | 10 | Elbow MG996R |
| 3 | Wrist MG90S | 11 | Wrist MG90S |
| 4 | Gripper MG90S | 12 | Gripper MG90S |

Servo V+ / GND come from the 6 V distribution blocks, **not** from the PCA9685 screw terminal.

## PCA9685 #2 → SN74AHCT08 → MDD3A

| PCA CH | AHCT08 gate | MDD3A pin | Motor |
|---|---|---|---|
| 0 / 1 | chip 1 gate 1 / 2 | #1 M1A / M1B | Front left |
| 2 / 3 | chip 1 gate 3 / 4 | #1 M2A / M2B | Rear left |
| 4 / 5 | chip 2 gate 1 / 2 | #2 M1A / M1B | Front right |
| 6 / 7 | chip 2 gate 3 / 4 | #2 M2A / M2B | Rear right |

Each gate: A = PCA channel, B = MOTOR_EN, Y = MDD3A input. MDD3A: A high = forward, B high = reverse, both low = brake/stop. AHCT08 VCC = 5 V, 100 nF on each chip.

## MCP23017

| Pin | Signal |
|---|---|
| GPA0–GPA7 | RLS-08 S1–S8 through LVC14 #2 / #3 (inverted) |
| GPB0 | START button to GND (pull-up on) |
| GPB1 | ARM button to GND (pull-up on) |
| GPB2 | E-STOP OK: contactor aux NO → 3V3, 10 k to GND |
| GPB3 | Green LED, 560 Ω |
| GPB4 | Red LED, 560 Ω |
| GPB5–GPB7 | spare |

## SN74LVC14A ×3 (VCC 3V3)

| Chip | Inputs (5 V) | Outputs (3.3 V) |
|---|---|---|
| #1 | ENC FL A/B, RL A/B, FR A/B | GPIO 20, 21, 22, 23, 26, 27 |
| #2 | ENC RR A/B, LINE S1–S4 | GPIO 32, 33, MCP GPA0–GPA3 |
| #3 | LINE S5–S8, 4051 Z (echo), spare input → GND | MCP GPA4–GPA7, GPIO 5 |

## Ultrasonics

| Index | Position |
|---|---|
| 0 / 1 | Front left / front right |
| 2 / 3 | Right front / right rear |
| 4 / 5 | Rear right / rear left |
| 6 / 7 | Left rear / left front |

74HCT238: A0–A2 = GPIO 2/3/4, E3 = GPIO 48, E1 + E2 = GND, VCC 5 V, Y0–Y7 → TRIG 0–7.
74HCT4051: S0–S2 = GPIO 2/3/4, E + VEE = GND, VCC 5 V, Y0–Y7 ← ECHO 0–7, Z → LVC14 #3.
Fire one sensor every 30 ms (full ring in 240 ms).

## Raspberry Pi 5 USB

| Port | Device |
|---|---|
| USB3 (blue) 1 | Front webcam |
| USB3 (blue) 2 | Powered USB hub → left + right gripper webcams |
| USB2 1 | RPLIDAR A1M8 |
| USB2 2 | ESP32-P4 Type-C UART port |

---

## Power

| Branch | Fuse | Feeds | Wire |
|---|---|---|---|
| Main | 40 A | Isolator → busbar | 12 AWG |
| F1 | 5 A | USB-C PD buck 5 V / 5 A → Pi 5 (→ ESP32 over USB) | 18 AWG |
| F2 | 3 A | Pololu D36V50F5 5 V → sensors, encoders, logic chips, USB hub | 18 AWG, 22 AWG branches |
| F3 | 10 A | via contactor → MDD3A #1 VB (1000 µF across) | 16 AWG |
| F4 | 10 A | via contactor → MDD3A #2 VB (1000 µF across) | 16 AWG |
| F5 | 15 A | via contactor → 6 V 300 W buck → servo blocks (470 µF) | 14 AWG |
| F6 | 3 A | spare | — |
| F7 | 1 A | contactor coil through E-stop NC | 22 AWG |

3.3 V for the logic chips comes from the ESP32-P4 3V3 header pin (< 50 mA total).
Battery sense: + bus → 100 k → node → 27 k → GND, node → ADS1115 A0, 100 nF node to GND. 12.6 V reads 2.68 V. Warn at 9.9 V, stop at 9.3 V.

**E-stop** opens the contactor: drive motors and servos lose power, the Pi and ESP32 keep running and report it.

## Check before wiring

- Johnson RMCS-3070 stall current vs MDD3A (3 A continuous, 5 A peak per channel). If stall is higher, limit PWM in firmware or swap to MDD10A.
- Encoder supply voltage on your motor's label (5 V assumed).
- RLS-08 output: digital 5 V assumed.
- Waveshare header silkscreen for every GPIO above.
- All grounds to one star point on the − busbar.
