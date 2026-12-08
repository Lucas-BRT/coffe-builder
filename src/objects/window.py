from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block

SILL_HEIGHT = 0.9  # do chão até a base da moldura


@dataclass
class Window(Group):
    mount = "wall"

    width: float = 1.0
    height: float = 1.0
    depth: float = 0.14
    frame_color: Color = field(default_factory=lambda: Color(0.8, 0.64, 0.44, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.height, self.depth) <= 0:
            raise ValueError("Window sizes should be positive")

        w, h, d = self.width, self.height, self.depth
        bar = 0.06
        bar_h = h - 2 * bar
        # origem no meio da base e na face de dentro da parede (z=0); a moldura
        # entra na parede (-Z) e o peitoril sai para a sala
        z = 0.04 - d / 2

        def block(bw, bh, bd, x, y, bz) -> Block:
            return Block(width=bw, height=bh, depth=bd, transform=Transform.at(x, y, bz), color=self.frame_color)

        self.parts = [
            block(w, bar, d, 0, bar / 2, z),
            block(w, bar, d, 0, h - bar / 2, z),
            block(bar, bar_h, d, -w / 2 + bar / 2, h / 2, z),
            block(bar, bar_h, d, w / 2 - bar / 2, h / 2, z),
            block(0.025, bar_h, 0.04, 0, h / 2, -0.03),
            block(w - 2 * bar, 0.025, 0.04, 0, h / 2, -0.03),
            block(w + 0.16, 0.04, 0.12, 0, -0.02, 0.02),
        ]
        texturize(self.parts, "madeira_clara.png", 0.6, self.frame_color)
