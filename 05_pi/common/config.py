import json
import os
from dataclasses import asdict, dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Camera:
    width: int = 640
    height: int = 480
    f_px: float = 554.0
    x_mm: float = 125.0
    y_mm: float = 0.0
    z_mm: float = 230.0
    tilt_deg: float = 38.0


@dataclass
class Robot:
    half_width_mm: float = 140.0
    front_mm: float = 125.0
    rear_mm: float = 145.0
    enc_ticks_per_mm: float = 2.0
    cruise_mm_s: float = 180.0
    slow_mm_s: float = 90.0


@dataclass
class Lanes:
    line_dark: bool = True
    dark_threshold: int = 70
    line_width_mm: tuple = (12.0, 60.0)
    road_width_mm: tuple = (220.0, 900.0)
    look_mm: tuple = (300.0, 420.0, 560.0, 700.0)


@dataclass
class Zones:
    min_area_px: int = 350
    margin_mm: float = 70.0
    look_ahead_mm: float = 700.0


@dataclass
class Lidar:
    x_mm: float = -80.0
    stop_mm: float = 260.0
    slow_mm: float = 450.0
    wall_target_mm: float = 300.0


@dataclass
class Config:
    camera: Camera = field(default_factory=Camera)
    robot: Robot = field(default_factory=Robot)
    lanes: Lanes = field(default_factory=Lanes)
    zones: Zones = field(default_factory=Zones)
    lidar: Lidar = field(default_factory=Lidar)

    def as_dict(self):
        return asdict(self)


def load(path=None):
    cfg = Config()
    path = path or os.path.join(ROOT, "config", "robot.json")
    if os.path.exists(path):
        data = json.load(open(path))
        for section, values in data.items():
            obj = getattr(cfg, section, None)
            if obj is None:
                continue
            for k, v in values.items():
                if hasattr(obj, k):
                    setattr(obj, k, tuple(v) if isinstance(getattr(obj, k), tuple) else v)
    return cfg
