from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block


@dataclass
class Sofa(Group):
    width: float = 1.45
    depth: float = 0.68
    seat_height: float = 0.36
    frame_color: Color = field(default_factory=lambda: Color(0.42, 0.26, 0.16, 1))
    fabric_color: Color = field(default_factory=lambda: Color(0.32, 0.52, 0.50, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.depth) <= 0.5:
            raise ValueError("Sofa is too small")

        w, d = self.width, self.depth
        foot_h = 0.06
        arm_w = 0.11
        arm_h = 0.5
        back_t = 0.11
        back_h = 0.68
        cushion_h = 0.1
        seat_base_h = self.seat_height - foot_h - cushion_h
        if seat_base_h <= 0.05:
            raise ValueError("Sofa seat_height is too low")

        inner_w = w - 2 * arm_w
        seat_d = d - back_t
        seat_z = back_t / 2
        cushion_w = (inner_w - 0.02) / 2
        cushion_xs = (-cushion_w / 2 - 0.005, cushion_w / 2 + 0.005)

        def lighter(c: Color, k: float = 1.15) -> Color:
            return Color(min(1.0, c.r * k), min(1.0, c.g * k), min(1.0, c.b * k), 1)

        cushion_color = lighter(self.fabric_color)

        feet: List[Entity] = [
            Block(
                width=0.06,
                height=foot_h,
                depth=0.06,
                transform=Transform.at(x, foot_h / 2, z),
                color=self.frame_color,
            )
            for x in (-w / 2 + 0.07, w / 2 - 0.07)
            for z in (-d / 2 + 0.07, d / 2 - 0.07)
        ]

        self.parts = [
            *feet,
            *[
                Block(
                    width=arm_w,
                    height=arm_h,
                    depth=d,
                    transform=Transform.at(x, foot_h + arm_h / 2, 0),
                    color=self.fabric_color,
                )
                for x in (-w / 2 + arm_w / 2, w / 2 - arm_w / 2)
            ],
            Block(
                width=inner_w,
                height=back_h,
                depth=back_t,
                transform=Transform.at(0, foot_h + back_h / 2, -d / 2 + back_t / 2),
                color=self.fabric_color,
            ),
            Block(
                width=inner_w,
                height=seat_base_h,
                depth=seat_d,
                transform=Transform.at(0, foot_h + seat_base_h / 2, seat_z),
                color=self.fabric_color,
            ),
            *[
                Block(
                    width=cushion_w,
                    height=cushion_h,
                    depth=seat_d,
                    transform=Transform.at(
                        cx, foot_h + seat_base_h + cushion_h / 2, seat_z
                    ),
                    color=cushion_color,
                )
                for cx in cushion_xs
            ],
            *[
                Block(
                    width=cushion_w * 0.92,
                    height=0.3,
                    depth=0.07,
                    transform=Transform.at(
                        cx,
                        self.seat_height + 0.15,
                        -d / 2 + back_t + 0.035,
                    ),
                    color=cushion_color,
                )
                for cx in cushion_xs
            ],
        ]

        texturize(self.parts, "tecido.png", 0.3)
        texturize(self.parts, "madeira_clara.png", 0.3, self.frame_color)
