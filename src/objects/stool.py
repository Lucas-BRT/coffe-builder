from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block, Cylinder


@dataclass
class Stool(Group):
    seat_radius: float = 0.19
    seat_height: float = 0.68
    leg_thickness: float = 0.035
    frame_color: Color = field(default_factory=lambda: Color(0.42, 0.26, 0.16, 1))
    seat_color: Color = field(default_factory=lambda: Color(0.88, 0.74, 0.42, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.seat_radius, self.seat_height, self.leg_thickness) <= 0:
            raise ValueError("Stool sizes should be positive")

        t = self.leg_thickness
        seat_t = 0.045
        base_t = 0.03
        leg_h = self.seat_height - seat_t - base_t
        if leg_h <= 0.15:
            raise ValueError("Stool is too short")

        corner = self.seat_radius * 0.62
        span = 2 * corner
        low_back_h = 0.11

        legs: List[Entity] = [
            Block(
                width=t,
                height=leg_h,
                depth=t,
                transform=Transform.at(x, leg_h / 2, z),
                color=self.frame_color,
            )
            for x in (-corner, corner)
            for z in (-corner, corner)
        ]

        # apoio de pés mais alto na frente (+Z) e encosto baixo atrás (-Z)
        rungs: List[Entity] = [
            Block(
                width=span,
                height=0.022,
                depth=0.022,
                transform=Transform.at(0, leg_h * 0.38, corner),
                color=self.frame_color,
            ),
            Block(
                width=span,
                height=0.022,
                depth=0.022,
                transform=Transform.at(0, leg_h * 0.3, -corner),
                color=self.frame_color,
            ),
            *[
                Block(
                    width=0.022,
                    height=0.022,
                    depth=span,
                    transform=Transform.at(x, leg_h * 0.3, 0),
                    color=self.frame_color,
                )
                for x in (-corner, corner)
            ],
        ]

        back_z = -self.seat_radius + 0.02
        self.parts = [
            *legs,
            *rungs,
            Cylinder(
                radius=self.seat_radius * 0.93,
                height=base_t,
                segments=10,
                transform=Transform.at(0, leg_h + base_t / 2, 0),
                color=self.frame_color,
            ),
            Cylinder(
                radius=self.seat_radius,
                height=seat_t,
                segments=10,
                transform=Transform.at(0, leg_h + base_t + seat_t / 2, 0),
                color=self.seat_color,
            ),
            *[
                Block(
                    width=0.025,
                    height=low_back_h,
                    depth=0.025,
                    transform=Transform.at(
                        x, self.seat_height + low_back_h / 2 - 0.01, back_z
                    ),
                    color=self.frame_color,
                )
                for x in (-corner * 0.75, corner * 0.75)
            ],
            Block(
                width=span * 1.05,
                height=0.045,
                depth=0.03,
                transform=Transform.at(0, self.seat_height + low_back_h, back_z),
                color=self.frame_color,
            ),
        ]

        texturize(self.parts, "madeira_clara.png", 0.3, self.frame_color)
        texturize(self.parts, "tecido.png", 0.2, self.seat_color)
