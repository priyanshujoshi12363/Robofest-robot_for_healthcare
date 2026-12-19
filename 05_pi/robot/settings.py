FILL_TOMORROW = [
    "CAMERAS L/R", "ULTRASONIC which side", "LINE_SENSOR_PINS", "ESP32_PORT",
    "SERVO", "MOTOR", "MEDICINE_CLASSES", "MIRAGE_MODEL", "GRIP_BOX_HEIGHT_PX",
]

CAMERAS = {
    "main": "/dev/video0",
    "L": "/dev/video2",
    "R": "/dev/video4",
}
CAM_SIZE = (640, 480)
CAM_FLIP = {"main": -1, "L": None, "R": None}


def fix_frame(name, f):
    code = CAM_FLIP.get(name)
    if f is None or code is None:
        return f
    import cv2
    return cv2.flip(f, code)

GPIO_CHIP = "/dev/gpiochip4"
ULTRASONIC = {
    "front": {"name": "US1", "trig": 17, "echo": 27},
    "back": {"name": "US2", "trig": 22, "echo": 23},
    "left": {"name": "US3", "trig": 24, "echo": 25},
    "right": {"name": "US4", "trig": 12, "echo": 18},
}
ULTRASONIC_MAX_MM = 3000

LINE_SENSOR_PINS = [5, 6, 13, 19, 26, 20, 21, 4]
LINE_DARK_IS_1 = True

ESP32_PORT = None
LIDAR_PORT = None
LIDAR_X_MM = -80.0

LEFT_SERVO = {
    "base": {"home": 90, "forward": 0, "behind": 180, "min": 0, "max": 180},
    "shoulder": {"home": 60, "min": 45, "max": 150, "down": 150},
    "elbow": {"home": 60, "min": 0, "max": 60, "down": 0},
    "wrist": {"home": 0, "min": 0, "max": 90},
    "grip": {"open": 0, "closed": 90, "min": 0, "max": 90},
}


def mirror(joint):
    m = {k: 180 - v for k, v in joint.items()}
    m["min"], m["max"] = m["max"], m["min"]
    return m


SERVO = {"L": LEFT_SERVO, "R": {name: mirror(joint) for name, joint in LEFT_SERVO.items()}}
SERVO_MOVE_MS = 600
SERVO_STEP_DEG = 2

MOTOR = {
    "left": "M1",
    "right": "M2",
    "invert_left": False,
    "invert_right": False,
    "cruise": 45,
    "slow": 28,
    "turn": 40,
    "line_kp": 35,
}

STOP_MM = 250
SLOW_MM = 450
SIDE_CLEAR_MM = 180

MEDICINE_CLASSES = ["bottle", "cup"]
MEDICINE_CONF = 0.40
CENTER_BAND = 0.15
MEDICINE_SEEN_FRAMES = 3

MIRAGE_MODEL = None
ZONE_MIN_FRACTION = 0.04

GRIP_BOX_HEIGHT_PX = 260
ARM_CENTER_TOL_PX = 30
PICK_TRIES = 2
NUDGE_FORWARD_S = 0.4

DELIVERY_ROOM = None
