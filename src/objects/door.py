from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block


@dataclass
class Door(Group):
    mount = "wall"

    width: float = 0.9
    height: float = 2.0
    depth: float = 0.07
    frame_color: Color = field(default_factory=lambda: Color(0.42, 0.26, 0.16, 1))
    leaf_color: Color = field(default_factory=lambda: Color(0.56, 0.38, 0.25, 1))
    handle_color: Color = field(default_factory=lambda: Color(0.84, 0.73, 0.46, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.height, self.depth) <= 0:
            raise ValueError("Door sizes should be positive")

        w, h, d = self.width, self.height, self.depth
        jamb = 0.055
        leaf_w = w - 2 * jamb
        leaf_h = h - jamb
        if leaf_w <= 0.2 or leaf_h <= 0.5:
            raise ValueError("Door is too small")

        leaf_d = d - 0.015
        hx = leaf_w / 2 - 0.08
        hy = h * 0.48

        # origem no chão e na face de trás (y=0, z=0), crescendo para +Y e +Z
        self.parts = [
            Block(width=jamb, height=h, depth=d, transform=Transform.at(-w / 2 + jamb / 2, h / 2, d / 2), color=self.frame_color),
            Block(width=jamb, height=h, depth=d, transform=Transform.at(w / 2 - jamb / 2, h / 2, d / 2), color=self.frame_color),
            Block(width=leaf_w, height=jamb, depth=d, transform=Transform.at(0, h - jamb / 2, d / 2), color=self.frame_color),
            Block(width=leaf_w, height=leaf_h, depth=leaf_d, transform=Transform.at(0, leaf_h / 2, leaf_d / 2), color=self.leaf_color),
            Block(width=0.024, height=0.024, depth=0.03, transform=Transform.at(hx, hy, leaf_d + 0.015), color=self.handle_color),
            Block(width=0.09, height=0.02, depth=0.018, transform=Transform.at(hx - 0.033, hy, leaf_d + 0.034), color=self.handle_color),
        ]
        texturize(self.parts, "madeira_clara.png", 0.6, self.frame_color, self.leaf_color)
