from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block


@dataclass
class Fridge(Group):
    width: float = 0.72
    depth: float = 0.65
    height: float = 1.82
    body_color: Color = field(default_factory=lambda: Color(0.86, 0.88, 0.87, 1))
    door_color: Color = field(default_factory=lambda: Color(0.92, 0.94, 0.93, 1))
    trim_color: Color = field(default_factory=lambda: Color(0.24, 0.26, 0.28, 1))
    handle_color: Color = field(default_factory=lambda: Color(0.68, 0.71, 0.75, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.depth, self.height) <= 0.4:
            raise ValueError("Fridge is too small")

        w, d, h = self.width, self.depth, self.height
        foot_h = 0.04
        door_t = 0.035
        cabinet_d = d - door_t
        cabinet_z = -door_t / 2
        door_z = d / 2 - door_t / 2
        split_y = h * 0.68
        gap = 0.02

        lower_y0 = foot_h + 0.02
        lower_h = split_y - gap / 2 - lower_y0
        upper_y0 = split_y + gap / 2
        upper_h = h - 0.02 - upper_y0
        handle_x = -w / 2 + 0.09
        handle_z = d / 2 + 0.022

        self.parts = [
            *[
                Block(
                    width=0.07,
                    height=foot_h,
                    depth=0.07,
                    transform=Transform.at(x, foot_h / 2, z),
                    color=self.trim_color,
                )
                for x in (-w / 2 + 0.08, w / 2 - 0.08)
                for z in (-d / 2 + 0.08, d / 2 - 0.1)
            ],
            Block(
                width=w,
                height=h - foot_h,
                depth=cabinet_d,
                transform=Transform.at(0, foot_h + (h - foot_h) / 2, cabinet_z),
                color=self.body_color,
            ),
            Block(
                width=w - 0.02,
                height=gap,
                depth=door_t,
                transform=Transform.at(0, split_y, door_z - 0.005),
                color=self.trim_color,
            ),
            Block(
                width=w - 0.015,
                height=lower_h,
                depth=door_t,
                transform=Transform.at(0, lower_y0 + lower_h / 2, door_z),
                color=self.door_color,
            ),
            Block(
                width=w - 0.015,
                height=upper_h,
                depth=door_t,
                transform=Transform.at(0, upper_y0 + upper_h / 2, door_z),
                color=self.door_color,
            ),
            Block(
                width=0.022,
                height=0.34,
                depth=0.028,
                transform=Transform.at(handle_x, lower_y0 + lower_h * 0.72, handle_z),
                color=self.handle_color,
            ),
            Block(
                width=0.022,
                height=0.22,
                depth=0.028,
                transform=Transform.at(handle_x, upper_y0 + upper_h * 0.45, handle_z),
                color=self.handle_color,
            ),
            Block(
                width=0.11,
                height=0.032,
                depth=0.008,
                transform=Transform.at(0, upper_y0 + upper_h * 0.72, d / 2 + 0.004),
                color=self.trim_color,
            ),
        ]
