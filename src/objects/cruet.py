from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block, Cylinder


@dataclass
class Cruet(Group):
    mount = "surface"
    prop = True

    tray_color: Color = field(default_factory=lambda: Color(0.42, 0.26, 0.16, 1))
    metal_color: Color = field(default_factory=lambda: Color(0.74, 0.71, 0.66, 1))
    oil_color: Color = field(default_factory=lambda: Color(0.84, 0.72, 0.38, 1))
    vinegar_color: Color = field(default_factory=lambda: Color(0.56, 0.30, 0.26, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        base_h = 0.014
        bottle_h = 0.085
        neck_h = 0.032
        handle_h = 0.14

        self.parts = [
            Block(
                width=0.14,
                height=base_h,
                depth=0.08,
                transform=Transform.at(0, base_h / 2, 0),
                color=self.tray_color,
            ),
            Block(
                width=0.012,
                height=handle_h,
                depth=0.012,
                transform=Transform.at(0, base_h + handle_h / 2, 0),
                color=self.metal_color,
            ),
            Block(
                width=0.042,
                height=0.012,
                depth=0.014,
                transform=Transform.at(0, base_h + handle_h + 0.006, 0),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.024,
                height=bottle_h,
                segments=8,
                transform=Transform.at(-0.038, base_h + bottle_h / 2, 0),
                color=self.oil_color,
            ),
            Cylinder(
                radius=0.008,
                height=neck_h,
                segments=6,
                transform=Transform.at(-0.038, base_h + bottle_h + neck_h / 2, 0),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.024,
                height=bottle_h,
                segments=8,
                transform=Transform.at(0.038, base_h + bottle_h / 2, 0),
                color=self.vinegar_color,
            ),
            Cylinder(
                radius=0.008,
                height=neck_h,
                segments=6,
                transform=Transform.at(0.038, base_h + bottle_h + neck_h / 2, 0),
                color=self.metal_color,
            ),
        ]
