from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block, Cylinder


@dataclass
class DisplayFridge(Group):
    width: float = 1.1
    depth: float = 0.6
    height: float = 1.18
    body_color: Color = field(default_factory=lambda: Color(0.52, 0.35, 0.23, 1))
    frame_color: Color = field(default_factory=lambda: Color(0.28, 0.24, 0.21, 1))
    deck_color: Color = field(default_factory=lambda: Color(0.95, 0.92, 0.86, 1))
    glass_color: Color = field(default_factory=lambda: Color(0.78, 0.88, 0.92, 0.3))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.depth, self.height) <= 0.4:
            raise ValueError("DisplayFridge is too small")

        w, d, h = self.width, self.depth, self.height
        plinth_h = 0.08
        base_h = 0.44
        deck_h = 0.03
        case_y0 = plinth_h + base_h + deck_h
        top_t = 0.028
        case_h = h - case_y0 - top_t
        if case_h <= 0.25:
            raise ValueError("DisplayFridge glass section is too short")

        post = 0.028
        glass_t = 0.012
        inner_w = w - 2 * post
        inner_d = d - 2 * post
        shelf_y1 = case_y0 + case_h * 0.36
        shelf_y2 = case_y0 + case_h * 0.68

        # prateleiras escalonadas deixam os doces visíveis de cima na câmera isométrica
        opaque: List[Entity] = [
            Block(
                width=w - 0.06,
                height=plinth_h,
                depth=d - 0.06,
                transform=Transform.at(0, plinth_h / 2, -0.01),
                color=self.frame_color,
            ),
            Block(
                width=w,
                height=base_h,
                depth=d,
                transform=Transform.at(0, plinth_h + base_h / 2, 0),
                color=self.body_color,
            ),
            Block(
                width=w + 0.02,
                height=deck_h,
                depth=d + 0.02,
                transform=Transform.at(0, plinth_h + base_h + deck_h / 2, 0),
                color=self.deck_color,
            ),
            *[
                Block(
                    width=post,
                    height=case_h,
                    depth=post,
                    transform=Transform.at(x, case_y0 + case_h / 2, z),
                    color=self.frame_color,
                )
                for x in (-w / 2 + post / 2, w / 2 - post / 2)
                for z in (-d / 2 + post / 2, d / 2 - post / 2)
            ],
            *[
                Block(
                    width=w,
                    height=top_t,
                    depth=post,
                    transform=Transform.at(0, h - top_t / 2, z),
                    color=self.frame_color,
                )
                for z in (-d / 2 + post / 2, d / 2 - post / 2)
            ],
            *[
                Block(
                    width=post,
                    height=top_t,
                    depth=inner_d,
                    transform=Transform.at(x, h - top_t / 2, 0),
                    color=self.frame_color,
                )
                for x in (-w / 2 + post / 2, w / 2 - post / 2)
            ],
            Block(
                width=inner_w,
                height=0.014,
                depth=inner_d * 0.68,
                transform=Transform.at(0, shelf_y1, -0.03),
                color=self.deck_color,
            ),
            Block(
                width=inner_w,
                height=0.014,
                depth=inner_d * 0.48,
                transform=Transform.at(0, shelf_y2, -0.08),
                color=self.deck_color,
            ),
            Cylinder(
                radius=0.105,
                height=0.075,
                segments=10,
                transform=Transform.at(-w * 0.22, case_y0 + 0.038, 0.1),
                color=Color(0.38, 0.2, 0.12, 1),
            ),
            Cylinder(
                radius=0.107,
                height=0.02,
                segments=10,
                transform=Transform.at(-w * 0.22, case_y0 + 0.085, 0.1),
                color=Color(0.96, 0.88, 0.86, 1),
            ),
            Cylinder(
                radius=0.095,
                height=0.06,
                segments=10,
                transform=Transform.at(w * 0.2, case_y0 + 0.03, 0.1),
                color=Color(0.88, 0.74, 0.42, 1),
            ),
            *[
                Cylinder(
                    radius=0.042,
                    height=0.048,
                    segments=8,
                    transform=Transform.at(x, shelf_y1 + 0.031, -0.02),
                    color=Color(0.82, 0.63, 0.40, 1),
                )
                for x in (-0.28, -0.1, 0.08, 0.26)
            ],
            *[
                Block(
                    width=0.085,
                    height=0.042,
                    depth=0.085,
                    transform=Transform.at(x, shelf_y2 + 0.028, -0.08),
                    color=c,
                )
                for x, c in (
                    (-0.24, Color(0.85, 0.55, 0.52, 1)),
                    (0.0, Color(0.88, 0.74, 0.42, 1)),
                    (0.24, Color(0.45, 0.28, 0.18, 1)),
                )
            ],
        ]

        # vidros translúcidos por último para compor sobre o interior
        glass: List[Entity] = (
            [
                Block(
                    width=inner_w,
                    height=case_h,
                    depth=glass_t,
                    transform=Transform.at(0, case_y0 + case_h / 2, z),
                    color=self.glass_color,
                    self_shadow_enabled=False,
                )
                for z in (d / 2 - post / 2, -d / 2 + post / 2)
            ]
            + [
                Block(
                    width=glass_t,
                    height=case_h,
                    depth=inner_d,
                    transform=Transform.at(x, case_y0 + case_h / 2, 0),
                    color=self.glass_color,
                    self_shadow_enabled=False,
                )
                for x in (-w / 2 + post / 2, w / 2 - post / 2)
            ]
            + [
                Block(
                    width=inner_w,
                    height=glass_t,
                    depth=inner_d,
                    transform=Transform.at(0, h - top_t / 2, 0),
                    color=self.glass_color,
                    self_shadow_enabled=False,
                )
            ]
        )

        self.parts = [*opaque, *glass]
        texturize(self.parts, "madeira_clara.png", 0.6, self.body_color)
        texturize(self.parts, "marmore.png", 0.8, self.deck_color)
