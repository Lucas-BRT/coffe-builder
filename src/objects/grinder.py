from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block, Cylinder


@dataclass
class Grinder(Group):
    mount = "surface"
    prop = True

    width: float = 0.18
    depth: float = 0.24
    height: float = 0.42
    body_color: Color = field(default_factory=lambda: Color(0.28, 0.25, 0.23, 1))
    steel_color: Color = field(default_factory=lambda: Color(0.74, 0.73, 0.71, 1))
    hopper_color: Color = field(default_factory=lambda: Color(0.82, 0.88, 0.91, 0.5))
    bean_color: Color = field(default_factory=lambda: Color(0.34, 0.21, 0.13, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.depth, self.height) <= 0.1:
            raise ValueError("Grinder sizes should be positive")

        base_h = 0.025
        hopper_h = 0.14
        lid_h = 0.015
        body_h = self.height - base_h - hopper_h - lid_h
        if body_h <= 0.1:
            raise ValueError("Grinder is too short")

        body_r = min(self.width, self.depth) * 0.42
        body_z = -0.02
        front_z = body_z + body_r
        hopper_y = base_h + body_h

        # grãos opacos vêm antes da cúpula translúcida para compor o alpha
        self.parts = [
            Block(
                width=self.width,
                height=base_h,
                depth=self.depth,
                transform=Transform.at(0, base_h / 2, 0),
                color=self.body_color,
            ),
            Cylinder(
                radius=self.width * 0.34,
                height=0.008,
                segments=8,
                transform=Transform.at(0, base_h + 0.004, 0.055),
                color=self.steel_color,
            ),
            Cylinder(
                radius=body_r,
                height=body_h,
                segments=10,
                transform=Transform.at(0, base_h + body_h / 2, body_z),
                color=self.body_color,
            ),
            Cylinder(
                radius=body_r * 1.06,
                height=0.025,
                segments=10,
                transform=Transform.at(0, hopper_y - 0.012, body_z),
                color=self.steel_color,
            ),
            Block(
                width=0.055,
                height=0.09,
                depth=0.06,
                transform=Transform.at(0, base_h + body_h * 0.62, front_z + 0.02),
                color=self.steel_color,
            ),
            Block(
                width=0.075,
                height=0.012,
                depth=0.055,
                transform=Transform.at(0, base_h + 0.08, front_z + 0.025),
                color=self.steel_color,
            ),
            Cylinder(
                radius=0.018,
                height=0.02,
                segments=8,
                transform=Transform.at(body_r + 0.006, base_h + body_h * 0.5, body_z, rz=90),
                color=Color(0.70, 0.40, 0.32, 1),
            ),
            Cylinder(
                radius=body_r * 0.88,
                height=hopper_h * 0.45,
                segments=10,
                transform=Transform.at(0, hopper_y + hopper_h * 0.225, body_z),
                color=self.bean_color,
            ),
            Cylinder(
                radius=body_r * 0.98,
                height=hopper_h,
                segments=10,
                transform=Transform.at(0, hopper_y + hopper_h / 2, body_z),
                color=self.hopper_color,
                self_shadow_enabled=False,
            ),
            Cylinder(
                radius=body_r * 1.02,
                height=lid_h,
                segments=10,
                transform=Transform.at(0, hopper_y + hopper_h + lid_h / 2, body_z),
                color=self.body_color,
            ),
        ]
