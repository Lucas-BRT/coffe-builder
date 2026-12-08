from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Cylinder, Sphere


@dataclass
class Plant(Group):
    height: float = 0.85
    pot_color: Color = field(default_factory=lambda: Color(0.74, 0.38, 0.22, 1))
    soil_color: Color = field(default_factory=lambda: Color(0.24, 0.15, 0.09, 1))
    stem_color: Color = field(default_factory=lambda: Color(0.38, 0.24, 0.13, 1))
    leaf_color: Color = field(default_factory=lambda: Color(0.22, 0.55, 0.26, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if self.height <= 0.4:
            raise ValueError("Plant is too short")

        pot_low_h = 0.14
        pot_up_h = 0.15
        rim_h = 0.035
        pot_top = pot_low_h + pot_up_h + rim_h
        stem_h = self.height - pot_top - 0.16
        light_leaf = Color(
            min(1.0, self.leaf_color.r * 1.25),
            min(1.0, self.leaf_color.g * 1.2),
            min(1.0, self.leaf_color.b * 1.2),
            1,
        )

        self.parts = [
            Cylinder(
                radius=0.125,
                height=pot_low_h,
                segments=8,
                transform=Transform.at(0, pot_low_h / 2, 0),
                color=self.pot_color,
            ),
            Cylinder(
                radius=0.145,
                height=pot_up_h,
                segments=8,
                transform=Transform.at(0, pot_low_h + pot_up_h / 2, 0),
                color=self.pot_color,
            ),
            Cylinder(
                radius=0.16,
                height=rim_h,
                segments=8,
                transform=Transform.at(0, pot_low_h + pot_up_h + rim_h / 2, 0),
                color=self.pot_color,
            ),
            Cylinder(
                radius=0.14,
                height=0.015,
                segments=8,
                transform=Transform.at(0, pot_top - 0.01, 0),
                color=self.soil_color,
            ),
            Cylinder(
                radius=0.02,
                height=stem_h,
                segments=6,
                transform=Transform.at(0, pot_top + stem_h / 2 - 0.01, 0),
                color=self.stem_color,
            ),
            Sphere(
                radius=0.19,
                stacks=5,
                sectors=8,
                transform=Transform.at(0, self.height - 0.19, 0),
                color=self.leaf_color,
            ),
            Sphere(
                radius=0.13,
                stacks=5,
                sectors=8,
                transform=Transform.at(-0.09, self.height - 0.27, 0.06),
                color=light_leaf,
            ),
            Sphere(
                radius=0.125,
                stacks=5,
                sectors=8,
                transform=Transform.at(0.1, self.height - 0.25, -0.05),
                color=light_leaf,
            ),
        ]
