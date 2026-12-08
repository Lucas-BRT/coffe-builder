from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block, Cylinder


@dataclass
class Painting(Group):
    mount = "wall"

    width: float = 0.75
    height: float = 0.55
    depth: float = 0.035
    frame_color: Color = field(default_factory=lambda: Color(0.42, 0.26, 0.16, 1))
    canvas_color: Color = field(default_factory=lambda: Color(0.95, 0.91, 0.83, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.height, self.depth) <= 0:
            raise ValueError("Painting sizes should be positive")

        w, h, d, t = self.width, self.height, self.depth, 0.04
        inner_w, inner_h = w - 2 * t, h - 2 * t
        if inner_w <= 0.1 or inner_h <= 0.1:
            raise ValueError("Painting is too small")

        canvas_d = d - 0.01
        art_z = canvas_d + 0.002

        # origem no centro da face de trás (z=0, y=0), crescendo para +Z
        self.parts = [
            Block(width=w, height=t, depth=d, transform=Transform.at(0, h / 2 - t / 2, d / 2), color=self.frame_color),
            Block(width=w, height=t, depth=d, transform=Transform.at(0, -h / 2 + t / 2, d / 2), color=self.frame_color),
            Block(width=t, height=inner_h, depth=d, transform=Transform.at(-w / 2 + t / 2, 0, d / 2), color=self.frame_color),
            Block(width=t, height=inner_h, depth=d, transform=Transform.at(w / 2 - t / 2, 0, d / 2), color=self.frame_color),
            Block(width=inner_w, height=inner_h, depth=canvas_d, transform=Transform.at(0, 0, canvas_d / 2), color=self.canvas_color),
            Cylinder(
                radius=min(inner_w, inner_h) * 0.24,
                height=0.004,
                segments=10,
                transform=Transform.at(-inner_w * 0.14, inner_h * 0.08, art_z, rx=90),
                color=Color(0.88, 0.74, 0.42, 1),
            ),
            Block(
                width=inner_w * 0.85,
                height=inner_h * 0.28,
                depth=0.004,
                transform=Transform.at(0, -inner_h * 0.24, art_z + 0.001),
                color=Color(0.70, 0.40, 0.32, 1),
            ),
            Block(
                width=inner_w * 0.45,
                height=inner_h * 0.16,
                depth=0.004,
                transform=Transform.at(inner_w * 0.18, -inner_h * 0.1, art_z + 0.002),
                color=Color(0.32, 0.52, 0.50, 1),
            ),
        ]
        texturize(self.parts, "madeira_clara.png", 0.3, self.frame_color)
