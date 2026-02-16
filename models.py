# models.py
import math
from dataclasses import dataclass, field
from typing import Optional, Tuple

TORPEDO_SPEED = 40

@dataclass
class Target:
    bearing: float
    distance: float
    course: float
    speed: float
    target_type: str
    id: int
    is_submerged: bool = False
    is_classified: bool = False
    wake_points: list = field(default_factory=list)

    def get_position(self) -> Tuple[float, float]:
        rad = math.radians(self.bearing - 90)
        return (self.distance * math.cos(rad), self.distance * math.sin(rad))

    def update(self, dt: float):
        x, y = self.get_position()
        course_rad = math.radians(self.course)
        dx = self.speed * 0.04 * dt * math.sin(course_rad)
        dy = self.speed * 0.04 * dt * (-math.cos(course_rad))
        x += dx
        y += dy
        self.distance = math.hypot(x, y)
        if self.distance > 0:
            self.bearing = (math.degrees(math.atan2(x, -y)) + 360) % 360
        
        self.wake_points.append((x, y))
        if len(self.wake_points) > 100:
            self.wake_points.pop(0)

@dataclass
class Torpedo:
    bearing: float
    x: float = 0.0
    y: float = 0.0
    speed: float = TORPEDO_SPEED
    target_id: Optional[int] = None
    target_type: str = ""
    phase: int = 0
    entry_point: Optional[Tuple[float, float]] = None
    approach_point: Optional[Tuple[float, float]] = None
    kiel_bearing: float = 0.0
    manual_trajectory: bool = False

    def calculate_trajectory(self, target: 'Target'):
        if not target or target.is_submerged:
            self.bearing = target.bearing
            self.phase = 2
            self.kiel_bearing = target.bearing
            return

        tx, ty = target.get_position()
        course_rad = math.radians(target.course)
        kiel_rad = course_rad + math.pi
        entry_x = tx + 1.5 * math.cos(kiel_rad)
        entry_y = ty + 1.5 * math.sin(kiel_rad)

        entry_angle = math.atan2(entry_y, entry_x)
        delta = (target.course - target.bearing) % 360
        if delta > 180:
            delta -= 360
        is_left_bow = delta < 0

        offset = math.radians(15.0)
        if is_left_bow:
            approach_angle = entry_angle - offset
        else:
            approach_angle = entry_angle + offset

        entry_dist = math.hypot(entry_x, entry_y)
        approach_dist = 0.7 * entry_dist
        approach_x = approach_dist * math.cos(approach_angle)
        approach_y = approach_dist * math.sin(approach_angle)

        launch_bearing = (math.degrees(math.atan2(approach_x, -approach_y)) + 360) % 360

        self.bearing = launch_bearing
        self.entry_point = (entry_x, entry_y)
        self.approach_point = (approach_x, approach_y)
        self.phase = 0

    def update(self, dt: float, targets: list):
        if self.manual_trajectory:
            if self.phase == 0 and self.approach_point:
                dx = self.approach_point[0] - self.x
                dy = self.approach_point[1] - self.y
                dist = math.hypot(dx, dy)
                if dist < 0.5:
                    self.phase = 1
                else:
                    rad = math.atan2(dy, dx)
                    self.x += self.speed * dt * math.cos(rad)
                    self.y += self.speed * dt * math.sin(rad)
            elif self.phase == 1 and self.entry_point:
                dx = self.entry_point[0] - self.x
                dy = self.entry_point[1] - self.y
                dist = math.hypot(dx, dy)
                if dist < 0.5:
                    self.phase = 2
                    for t in targets:
                        tx, ty = t.get_position()
                        if math.hypot(tx - self.entry_point[0], ty - self.entry_point[1]) < 1.0:
                            self.kiel_bearing = (t.course + 180) % 360
                            break
                else:
                    rad = math.atan2(dy, dx)
                    self.x += self.speed * dt * math.cos(rad)
                    self.y += self.speed * dt * math.sin(rad)
            elif self.phase == 2:
                rad = math.radians(self.kiel_bearing - 90)
                self.x += self.speed * dt * math.cos(rad)
                self.y += self.speed * dt * math.sin(rad)
        else:
            if self.phase == 2:
                rad = math.radians(self.kiel_bearing - 90)
                self.x += self.speed * dt * math.cos(rad)
                self.y += self.speed * dt * math.sin(rad)