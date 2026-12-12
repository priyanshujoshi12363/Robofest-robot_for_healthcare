# MEDIBOT X1 - System design

Autonomous medicine-delivery robot for Robofest. This document is the single reference for how the robot works: what each part does, how the parts talk to each other, and the order the team builds it in.

## 1. What the robot must do

| # | Requirement |
|---|---|
| R1 | Move fully on its own after one START button press. No web page, no remote control, no speech. |
| R2 | Find its way with no map: follow a floor line, a two-strip "road" or corridor walls, or explore. Build a LiDAR map while it drives and reuse it. |
| R3 | Avoid people, obstacles, stairs/edges and marked danger zones. |
| R4 | Find a medicine pack on the floor, pick it up with the arm and store it inside the body. |
| R5 | Take it to the destination marker and hand it over (door opens, load cell confirms it was taken). |
| R6 | Fit inside a 30 x 30 x 30 cm cube when parked (arm folded). |
| R7 | Run about 3 hours on one charge; protect itself (E-stop, fuses, low battery, heat). |

## 2. Hardware architecture

| Layer | Part | Role |
|---|---|---|
| Brain | **Raspberry Pi 5, 4 GB**, Ubuntu Server 24.04 LTS (no GUI), 256 GB SD, Active Cooler (fan from 40 C) | Vision, LiDAR, mapping, planning, mission decisions |
| Body | **ESP32-P4 dev kit** | Real-time control: motors, servos, sensors, safety. Keeps the robot safe if the Pi freezes |
| Drive | 4 x **Vega 12 V 200 rpm geared motors** (6 mm shaft), 2 x **Cytron MDD3A**, 4 x **70 mm rubber wheels** | **Tank (skid) steering**: forward, back, turn on the spot. No sideways motion |
| Arm | 5 servos (base, shoulder, elbow, wrist, gripper) + **PCA9685** 16-ch driver | Pick and store. Elbow needs **270 deg** (DS3218-type); MG996R only with a geared elbow |
| Door | 1 x **MG90S** on PCA9685 channel 5 | Bay door, bottom axle, tilts open 40 deg |
| Eyes | Front camera (Pi Camera Module 3, or USB webcam if CSI is awkward on Ubuntu), **arm camera** (small USB module) | Med packs, people, markers, labels, lanes |
| Range | **LiDAR** (RPLIDAR A1M8 / C1 / LD19 - open), 8 x **HC-SR04P** ultrasonic | Map, walls, obstacles, glass |
| Floor | **SmartElex RLS-08** line array (3.3 V), 4 x TCRT5000 cliff sensors (optional) | Line following, stair/edge stop |
| Body sense | IMU (BNO055 / MPU-9250), load cell + HX711, INA226 current, DS18B20 temperature | Heading, payload confirm, power and heat |
| Power | **Pro-Range 11.1 V 10 Ah 3S Li-ion** (built-in BMS), Pro-Range 12.6 V 5 A charger, XL4015 5 A buck (Pi, 5.1 V), 300 W 20 A buck (servos, 6 V) | About 3.5 h runtime |
| Safety | 15 A main fuse, branch fuses (5 A x2 motors, 10 A servos, 3 A Pi), main switch, E-stop (cuts motors + servos only) | |

## 3. Power design

| Rail | Source | Feeds | Protection |
|---|---|---|---|
| Battery 11.1-12.6 V | Pack (XT60) | Main bus | 15 A fuse, main switch |
| Motor rail | Bus, after E-stop | 2 x MDD3A, then 4 motors | 5 A fuse each, 470 uF + 100 nF per motor |
| Servo rail 6.0 V | 300 W 20 A buck, after E-stop | PCA9685 V+, 5 arm servos + door servo (via Wago power bus) | 10 A fuse, 1000 uF |
| Pi rail 5.1 V | XL4015 5 A buck | Raspberry Pi 5 | 3 A fuse, 470 uF |
| Logic 3.3 V | ESP32 regulator | IMU, INA226, line array, PCA9685 logic | |
| USB | Powered USB hub | LiDAR, arm camera | |

E-stop removes motor and servo power only; the Pi and ESP32 stay on, so the robot knows it was stopped and reports it. All grounds are common.

## 4. Who does what: Pi vs ESP32

| | Raspberry Pi 5 (decides) | ESP32-P4 (acts and protects) |
|---|---|---|
| Speed of reaction | 50-200 ms | 1-20 ms |
| Jobs | Camera AI, LiDAR mapping, path planning, mission logic, arm pick planning | Motor speed control, servo motion (smooth), reading all sensors, E-stop, cliff/obstacle emergency stop, battery and heat limits |
| If it crashes | ESP32 stops the robot after 0.5 s without messages | Pi sees no telemetry and stops sending commands |

Rule: anything that must react in milliseconds lives on the ESP32.

## 5. Pi software (Python, no ROS)

Four programs, each a systemd service (auto-start, auto-restart). They exchange messages with ZeroMQ.

| Program | Inputs | Does | Publishes |
|---|---|---|---|
| vision.py | Front + arm camera | YOLO-nano (NCNN) med pack + person, ArUco markers, red-tape danger zones, lane strips; Mirage on demand for labels | detections, lane offset, marker IDs |
| lidar.py | LiDAR | BreezySLAM map + pose, wall distances, free-space gaps, nearest obstacle | pose, map, walls, obstacles |
| brain.py | All of the above + ESP32 telemetry | Navigation mode choice, danger map, A* planning, mission state machine, pick sequence | drive and arm commands |
| link.py | brain commands | Serial (USB) to ESP32, 20 Hz heartbeat, logs everything | ESP32 telemetry |

Folder layout on the Pi: /home/ubuntu/medibot with config/ (yaml settings), common/ (messages, logging), vision/, lidar/, brain/, link/, models/ (YOLO), maps/, logs/, tools/ (calibration, tests).

## 6. ESP32 firmware (Arduino or PlatformIO, FreeRTOS tasks)

| Task | Rate | Does |
|---|---|---|
| comms | 50 Hz | Parse Pi commands, send telemetry, watchdog (0.5 s) |
| drive | 100 Hz | Tank drive from (speed, turn), ramping, current/stall check, emergency stop |
| servos | 50 Hz | Smooth S-curve moves, calibration table, joint limits, safe power-on (PCA9685 OE) |
| sensors | 20-100 Hz | Ultrasonics (staggered), line array, cliff, IMU, load cell, INA226, temperature |
| safety | 100 Hz | E-stop, cliff, obstacle under 15 cm, battery under 9.9 V, heat over limit: stop and report |

## 7. Pi to ESP32 messages (serial over USB, 921600 baud, one line per message)

| Direction | Message | Example | Meaning |
|---|---|---|---|
| Pi to ESP32 | DRV v w | DRV 0.30 -0.20 | Forward m/s, turn rad/s |
| Pi to ESP32 | ARM j1 j2 j3 j4 g t | ARM 0 4 176 15 3 1200 | Joint angles, gripper mm, move time ms |
| Pi to ESP32 | DOOR a t | DOOR 40 600 | Door angle, time |
| Pi to ESP32 | HB | HB | Heartbeat every 50 ms |
| ESP32 to Pi | TEL ... | TEL us=.. line=.. cliff=.. imu=.. load=.. vbat=.. amps=.. temp=.. estop=.. | Telemetry 20 Hz |
| ESP32 to Pi | EVT code | EVT CLIFF_FRONT, EVT ARM_DONE, EVT ESTOP | Events |
| ESP32 to Pi | ERR code | ERR LIMIT_J3 | Refused command |

## 8. Navigation (no map needed)

Checked every cycle (10 Hz), first match wins:

| Priority | Sees | Mode | Sensor |
|---|---|---|---|
| 1 | Two floor strips | Lane following (keep centre) | Front camera |
| 2 | One line | Line following (PID) | RLS-08 |
| 3 | Corridor walls | Wall / corridor following | LiDAR |
| 4 | Saved map + goal | A* path | LiDAR SLAM |
| 5 | Nothing known | Explore: drive toward the most open direction, build the map | LiDAR + ultrasonics |
| Always | Med pack | Interrupt: go and pick it | Camera |
| Always | Danger | Stop / slow / avoid (see section 10) | ESP32 + camera |

Odometry: the Vega motors may not have encoders. Position then comes from LiDAR scan matching plus the IMU heading. Encoders can be added later for better accuracy.

## 9. Picking and storing

1. Front camera YOLO finds the pack; floor calibration (checkerboard, done once) turns pixels into a floor position.
2. Tank steering turns and drives until the pack is at the front pick point (about 9 cm ahead); the arm base (J1) corrects the last few cm left/right.
3. Arm goes to the tested "above pack" pose; the arm camera centres the pack (2-4 small corrections).
4. Lower, close gripper, lift; arm camera confirms the pack is in the jaws (retry once).
5. Door opens 40 deg; arm moves to the fixed drop pose; gripper opens; pack slides in; door closes.
6. **Load cell confirms** the weight went up. If not: LEDs red, snapshot saved, retry or move on.
Delivery: at the destination marker the door opens; the load cell confirms the pack was taken; the door closes. (The arm cannot reach back into the bay - see open decisions.)

## 10. Safety layers

| Layer | Trigger | Action | Where |
|---|---|---|---|
| Hardware | E-stop pressed | Motor + servo power cut | Wiring |
| Hardware | Short / overload | Fuse blows | Wiring |
| Hardware | Cell over/under voltage | BMS cuts the battery | Pack |
| Firmware | Cliff, obstacle under 15 cm, Pi silent 0.5 s | Motors stop at once | ESP32 |
| Firmware | Battery 10.5 V / 9.9 V | Go home / shut down | ESP32 + Pi |
| Firmware | Arm command outside tested limits | Refused | ESP32 |
| Software | Person within 1 m / 0.5 m | Slow / stop and wait | Pi |
| Software | Red tape or no-go marker | Area added to danger map, never planned through | Pi |
| Software | Blocked 30 s | Re-plan another route | Pi |

## 11. Mission state machine

IDLE (wait for START) -> EXPLORE / NAVIGATE -> (pack seen) APPROACH -> PICK -> STORE -> NAVIGATE to destination -> DELIVER -> RETURN or next pack. From any state: SAFE_STOP on danger or E-stop; LOW_BATTERY -> go home. Status LEDs: green working, blue picking, yellow waiting, red problem.

## 12. Build plan

| Phase | Goal | Done when |
|---|---|---|
| 0 Foundation | Pi set up (done: Ubuntu, SSH key, fan); Python venv, Git repo, folders; ESP32 toolchain; message format | Pi and ESP32 exchange messages |
| 1 Bring-up | Power wiring; motors; servos calibrated; each sensor; LiDAR and cameras on the Pi | Drive and move the arm from the laptop keyboard |
| 2 Moving | Obstacle stop, line following, wall following, explore, LiDAR map | Drives a corridor / line alone without hitting anything |
| 3 Picking | 300 photos, YOLO trained, pick + store sequence | 8 of 10 picks succeed |
| 4 Mission | State machine, danger zones, delivery, low battery | Whole task from the START button |

Test every part on the bench before mounting it. Print and test the arm early; it is the highest-risk part.

## 13. Open decisions

| # | Decision | Options | Blocks |
|---|---|---|---|
| D1 | Elbow servo | 270 deg servo (search other names) or MG996R with 1:1.5 printed gears | Arm printing / rest pose |
| D2 | LiDAR model | A1M8 (fits CAD) / C1 (best value) / LD19 (cheapest) | lidar.py driver, riser adapter |
| D3 | Front camera | Pi Camera Module 3 (test on Ubuntu) or USB webcam | vision.py |
| D4 | Motor encoders | Check the Vega motors; add encoders later if missing | Odometry accuracy |
| D5 | Getting meds out of the bay | Person takes them at the door (simplest) / pusher servo / top-opening storage | Delivery design |
| D6 | CAD updates | Motor brackets for the real Vega motors, 70 mm wheel arches, J1 servo cradle, door servo bracket, line-sensor drop bracket | Printing the chassis |
| D7 | ESP32 pin budget | About 45 GPIO needed (8 ultrasonics with a shared trigger saves 7) | Wiring plan |
