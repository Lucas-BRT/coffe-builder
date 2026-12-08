from dataclasses import dataclass, field
from typing import List

from src.objects import COLORS, Color, Entity, Group, Transform
from src.objects.components import Block, Cylinder


@dataclass
class WallClock(Group):
    mount = "wall"

    radius: float = 0.22
    depth: float = 0.045
    rim_color: Color = field(default_factory=lambda: Color(0.42, 0.26, 0.16, 1))
    face_color: Color = field(default_factory=lambda: Color(0.96, 0.93, 0.87, 1))
    hand_color: Color = field(default_factory=lambda: Color(0.28, 0.22, 0.18, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.radius, self.depth) <= 0:
            raise ValueError("WallClock sizes should be positive")

        r, d = self.radius, self.depth
        face_r = r * 0.84
        front_z = d + 0.003
        tick_r = face_r * 0.8

        # origem no centro da face de trás (z=0, y=0), crescendo para +Z
        self.parts = [
            Cylinder(
                radius=r,
                height=d,
                segments=12,
                transform=Transform.at(0, 0, d / 2, rx=90),
                color=self.rim_color,
            ),
            Cylinder(
                radius=face_r,
                height=0.004,
                segments=12,
                transform=Transform.at(0, 0, d + 0.001, rx=90),
                color=self.face_color,
            ),
            Block(width=0.014, height=0.032, depth=0.005, transform=Transform.at(0, tick_r, front_z), color=self.hand_color),
            Block(width=0.014, height=0.032, depth=0.005, transform=Transform.at(0, -tick_r, front_z), color=self.hand_color),
            Block(width=0.032, height=0.014, depth=0.005, transform=Transform.at(tick_r, 0, front_z), color=self.hand_color),
            Block(width=0.032, height=0.014, depth=0.005, transform=Transform.at(-tick_r, 0, front_z), color=self.hand_color),
            Block(
                width=0.014,
                height=face_r * 0.62,
                depth=0.006,
                transform=Transform.at(0, face_r * 0.26, front_z + 0.002),
                color=self.hand_color,
            ),
            Block(
                width=face_r * 0.46,
                height=0.016,
                depth=0.006,
                transform=Transform.at(face_r * 0.18, 0, front_z + 0.002),
                color=self.hand_color,
            ),
            Cylinder(
                radius=0.015,
                height=0.01,
                segments=6,
                transform=Transform.at(0, 0, front_z + 0.004, rx=90),
                color=Color(0.70, 0.40, 0.32, 1),
            ),
        ]
