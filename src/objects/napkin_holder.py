from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block


@dataclass
class NapkinHolder(Group):
    mount = "surface"
    prop = True

    width: float = 0.12
    height: float = 0.105
    depth: float = 0.065
    holder_color: Color = field(default_factory=lambda: Color(0.56, 0.40, 0.27, 1))
    napkin_color: Color = field(default_factory=lambda: Color(0.96, 0.93, 0.87, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.height, self.depth) <= 0:
            raise ValueError("NapkinHolder sizes should be positive")

        w, h, d = self.width, self.height, self.depth
        base_h = 0.012
        wall_t = 0.009
        wall_h = h * 0.68
        napkin_h = h - base_h

        self.parts = [
            Block(
                width=w,
                height=base_h,
                depth=d,
                transform=Transform.at(0, base_h / 2, 0),
                color=self.holder_color,
            ),
            *[
                Block(
                    width=w * 0.9,
                    height=wall_h,
                    depth=wall_t,
                    transform=Transform.at(0, base_h + wall_h / 2, z),
                    color=self.holder_color,
                )
                for z in (-d / 2 + wall_t / 2, d / 2 - wall_t / 2)
            ],
            Block(
                width=w * 0.82,
                height=napkin_h,
                depth=d - 2 * wall_t - 0.008,
                transform=Transform.at(0, base_h + napkin_h / 2, 0),
                color=self.napkin_color,
            ),
        ]
