from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform, texturize
from src.objects.components import Block

BOOK_COLORS = (
    Color(0.70, 0.40, 0.32, 1),
    Color(0.45, 0.58, 0.72, 1),
    Color(0.88, 0.74, 0.42, 1),
    Color(0.55, 0.68, 0.52, 1),
    Color(0.93, 0.87, 0.76, 1),
    Color(0.32, 0.52, 0.50, 1),
)


@dataclass
class Bookshelf(Group):
    width: float = 0.9
    height: float = 1.75
    depth: float = 0.32
    wood_color: Color = field(default_factory=lambda: Color(0.52, 0.35, 0.23, 1))
    back_color: Color = field(default_factory=lambda: Color(0.40, 0.26, 0.17, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if min(self.width, self.height, self.depth) <= 0.2:
            raise ValueError("Bookshelf is too small")

        w, h, d = self.width, self.height, self.depth
        side_t = 0.035
        shelf_t = 0.028
        back_t = 0.02
        plinth_h = 0.07
        inner_w = w - 2 * side_t
        inner_d = d - back_t
        shelf_z = back_t / 2

        parts: List[Entity] = [
            Block(
                width=w,
                height=plinth_h,
                depth=d - 0.02,
                transform=Transform.at(0, plinth_h / 2, -0.01),
                color=self.wood_color,
            ),
            Block(
                width=w,
                height=side_t,
                depth=d,
                transform=Transform.at(0, h - side_t / 2, 0),
                color=self.wood_color,
            ),
            Block(
                width=w - 0.02,
                height=h - plinth_h,
                depth=back_t,
                transform=Transform.at(0, plinth_h + (h - plinth_h) / 2, -d / 2 + back_t / 2),
                color=self.back_color,
            ),
            *[
                Block(
                    width=side_t,
                    height=h - plinth_h - side_t,
                    depth=d,
                    transform=Transform.at(x, plinth_h + (h - plinth_h - side_t) / 2, 0),
                    color=self.wood_color,
                )
                for x in (-w / 2 + side_t / 2, w / 2 - side_t / 2)
            ],
        ]

        usable_h = h - plinth_h - side_t
        bay_h = usable_h / 4
        shelf_tops: List[float] = [plinth_h]
        for i in range(1, 4):
            sy = plinth_h + i * bay_h
            parts.append(
                Block(
                    width=inner_w,
                    height=shelf_t,
                    depth=inner_d,
                    transform=Transform.at(0, sy - shelf_t / 2, shelf_z),
                    color=self.wood_color,
                )
            )
            shelf_tops.append(sy)

        # fileiras determinísticas de livros com larguras e alturas variadas
        layouts = (
            ((0.045, 0.26), (0.038, 0.24), (0.05, 0.27), (0.035, 0.22), (0.042, 0.25), (0.048, 0.26)),
            ((0.04, 0.23), (0.052, 0.27), (0.036, 0.24), (0.044, 0.26), (0.038, 0.21)),
            ((0.05, 0.25), (0.036, 0.22), (0.042, 0.26), (0.048, 0.24), (0.035, 0.23), (0.044, 0.27)),
            ((0.044, 0.24), (0.038, 0.22), (0.05, 0.25), (0.04, 0.21)),
        )
        color_idx = 0
        for shelf_idx, (base_y, row) in enumerate(zip(shelf_tops, layouts)):
            cursor_x = -inner_w / 2 + 0.03 + (0.12 if shelf_idx == 1 else 0.0)
            for bw, bh in row:
                if cursor_x + bw > inner_w / 2 - 0.03:
                    break
                book_h = min(bh, bay_h - shelf_t - 0.03)
                book_d = inner_d * (0.74 if color_idx % 2 == 0 else 0.82)
                parts.append(
                    Block(
                        width=bw,
                        height=book_h,
                        depth=book_d,
                        transform=Transform.at(
                            cursor_x + bw / 2,
                            base_y + book_h / 2,
                            -d / 2 + back_t + book_d / 2 + 0.01,
                        ),
                        color=BOOK_COLORS[color_idx % len(BOOK_COLORS)],
                    )
                )
                cursor_x += bw + 0.006
                color_idx += 1

            # pilha deitada no espaço livre de duas prateleiras
            if shelf_idx in (1, 3) and cursor_x + 0.22 < inner_w / 2:
                stack_x = inner_w / 2 - 0.13
                for s in range(2):
                    parts.append(
                        Block(
                            width=0.2,
                            height=0.036,
                            depth=inner_d * 0.76,
                            transform=Transform.at(
                                stack_x,
                                base_y + 0.018 + s * 0.038,
                                shelf_z,
                            ),
                            color=BOOK_COLORS[(color_idx + s) % len(BOOK_COLORS)],
                        )
                    )
                color_idx += 2

        self.parts = parts
        texturize(self.parts, "madeira_clara.png", 0.5, self.wood_color, self.back_color)
