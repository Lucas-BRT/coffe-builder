from dataclasses import dataclass, field
from math import atan2, cos, degrees, hypot, radians, sin, sqrt
from typing import List

from pyglm import glm

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block, Cylinder

FLOOR_HEIGHT = 2.4

FRAME_COLOR = Color(0.42, 0.26, 0.16, 1)
LEAF_COLOR = Color(0.56, 0.38, 0.25, 1)
HANDLE_COLOR = Color(0.88, 0.74, 0.42, 1)
TRIM_COLOR = Color(0.88, 0.84, 0.76, 1)
STRIPE_COLOR = Color(0.96, 0.93, 0.87, 1)
DAY_WINDOW_COLOR = Color(0.20, 0.26, 0.33, 1)
NIGHT_WINDOW_COLOR = Color(0.98, 0.86, 0.56, 1)


def _block(w: float, h: float, d: float, color: Color, transform: Transform) -> Block:
    return Block(
        width=w,
        height=h,
        depth=d,
        color=color,
        transform=transform,
        self_shadow_enabled=False,
    )


@dataclass
class Building(Group):
    mount = "floor"
    selectable = False
    self_shadow_enabled = False

    width: float = 5.0
    depth: float = 4.5
    floors: int = 2
    wall_color: Color = field(default_factory=lambda: Color(0.93, 0.87, 0.76, 1))
    roof_color: Color = field(default_factory=lambda: Color(0.70, 0.40, 0.32, 1))
    roof: str = "flat"
    shop: bool = False
    awning_color: Color = field(default_factory=lambda: Color(0.32, 0.52, 0.50, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        if self.width <= 0 or self.depth <= 0:
            raise ValueError("Building sizes should be positive")
        if self.floors < 1:
            raise ValueError("Building needs at least 1 floor")
        if self.roof not in ("flat", "gable"):
            raise ValueError(f"Unknown roof type: {self.roof}")

        self.self_shadow_enabled = False
        w, d = self.width, self.depth
        body_h = self.floors * FLOOR_HEIGHT

        parts: List[Entity] = [
            _block(w + 0.06, 0.16, d + 0.06, TRIM_COLOR, Transform.at(0, 0.08, 0)),
            _block(w, body_h, d, self.wall_color, Transform.at(0, body_h / 2, 0)),
            *[
                _block(w + 0.05, 0.07, d + 0.05, TRIM_COLOR, Transform.at(0, f * FLOOR_HEIGHT, 0))
                for f in range(1, self.floors)
            ],
        ]
        panes: List[Block] = []

        if self.shop:
            self._build_shopfront(parts, panes)
            door_clear = w
        else:
            door_w = min(0.96, w * 0.45)
            self._build_front_door(parts, 0.0, door_w, hood=True)
            door_clear = door_w / 2 + 0.20

        self._build_windows(parts, panes, door_clear)
        if self.roof == "flat":
            self._build_flat_roof(parts, body_h)
        else:
            self._build_gable_roof(parts, body_h)

        self.parts = parts
        self._panes = panes
        self.lights_on = False
        self.set_lights(False)

    def _build_front_door(
        self, parts: List[Entity], x: float, door_w: float, hood: bool = False
    ) -> None:
        z = self.depth / 2
        door_h = 2.02
        parts += [
            _block(door_w + 0.22, 0.09, 0.20, TRIM_COLOR, Transform.at(x, 0.045, z + 0.08)),
            _block(door_w + 0.12, door_h + 0.06, 0.06, FRAME_COLOR, Transform.at(x, (door_h + 0.06) / 2, z + 0.03)),
            _block(door_w, door_h, 0.03, LEAF_COLOR, Transform.at(x, door_h / 2, z + 0.065)),
            Cylinder(
                radius=0.025,
                height=0.04,
                segments=6,
                color=HANDLE_COLOR,
                transform=Transform.at(x + door_w * 0.34, 0.98, z + 0.09, rx=90),
                self_shadow_enabled=False,
            ),
        ]
        if hood:
            parts.append(
                _block(door_w + 0.34, 0.07, 0.28, self.roof_color, Transform.at(x, door_h + 0.11, z + 0.14))
            )

    def _build_shopfront(self, parts: List[Entity], panes: List[Block]) -> None:
        w, z = self.width, self.depth / 2
        margin = min(0.32, w * 0.08)
        door_w = min(0.92, w * 0.26)
        door_x = -w / 2 + margin + door_w / 2
        self._build_front_door(parts, door_x, door_w)

        door_pane = _block(
            door_w * 0.66, 0.84, 0.02, DAY_WINDOW_COLOR, Transform.at(door_x, 1.38, z + 0.082)
        )
        parts.append(door_pane)
        panes.append(door_pane)

        vit_x0 = door_x + door_w / 2 + 0.22
        vit_x1 = w / 2 - margin
        vit_w = max(0.55, vit_x1 - vit_x0)
        vit_x = (vit_x0 + vit_x1) / 2
        vit_y0, vit_h = 0.48, 1.48
        vit_y = vit_y0 + vit_h / 2

        vit_pane = _block(vit_w, vit_h, 0.025, DAY_WINDOW_COLOR, Transform.at(vit_x, vit_y, z + 0.065))
        parts += [
            _block(vit_w + 0.12, vit_h + 0.12, 0.055, FRAME_COLOR, Transform.at(vit_x, vit_y, z + 0.028)),
            _block(vit_w + 0.20, 0.07, 0.13, TRIM_COLOR, Transform.at(vit_x, vit_y0 - 0.06, z + 0.06)),
            vit_pane,
        ]
        panes.append(vit_pane)

        divs = 2 if vit_w >= 2.4 else (1 if vit_w >= 1.3 else 0)
        for k in range(1, divs + 1):
            mx = vit_x - vit_w / 2 + k * vit_w / (divs + 1)
            parts.append(_block(0.04, vit_h, 0.02, FRAME_COLOR, Transform.at(mx, vit_y, z + 0.082)))

        # toldo listrado inclinado acima da vitrine e da porta
        awn_w = min(w - 0.12, w - 2 * margin + 0.24)
        awn_len = 0.78
        tilt = 20.0
        rad = radians(tilt)
        y_top = 2.27
        cy = y_top - 0.5 * awn_len * sin(rad)
        cz = z + 0.5 * awn_len * cos(rad)
        stripes = max(5, int(round(awn_w / 0.46)) | 1)
        sw = awn_w / stripes
        for i in range(stripes):
            sx = -awn_w / 2 + (i + 0.5) * sw
            sc = self.awning_color if i % 2 == 0 else STRIPE_COLOR
            parts.append(_block(sw, 0.05, awn_len, sc, Transform.at(sx, cy, cz, rx=tilt)))

        fy = y_top - awn_len * sin(rad) - 0.045
        fz = z + awn_len * cos(rad)
        parts.append(_block(awn_w, 0.10, 0.045, self.awning_color, Transform.at(0, fy, fz)))
        for sx in (-awn_w / 2 + 0.08, awn_w / 2 - 0.08):
            parts.append(
                Cylinder(
                    radius=0.018,
                    height=0.66,
                    segments=6,
                    color=FRAME_COLOR,
                    transform=Transform.at(sx, y_top - 0.36, z + 0.33, rx=78),
                    self_shadow_enabled=False,
                )
            )

    def _build_windows(
        self, parts: List[Entity], panes: List[Block], front_ground_clear: float
    ) -> None:
        w, d = self.width, self.depth
        win_w = min(0.84, min(w, d) * 0.42)
        win_h = 1.06

        def slots(span: float) -> List[float]:
            count = max(1, int((span - 0.5) // 1.85))
            pitch = span / (count + 0.18)
            return [(i - (count - 1) / 2) * pitch for i in range(count)]

        xs = slots(w)
        zs = slots(d)

        def add_z_window(x: float, y: float, side: float) -> None:
            wz = side * (d / 2)
            pane = _block(win_w, win_h, 0.025, DAY_WINDOW_COLOR, Transform.at(x, y, wz + side * 0.058))
            parts.extend(
                (
                    _block(win_w + 0.12, win_h + 0.12, 0.05, FRAME_COLOR, Transform.at(x, y, wz + side * 0.025)),
                    _block(win_w + 0.20, 0.06, 0.10, TRIM_COLOR, Transform.at(x, y - win_h / 2 - 0.05, wz + side * 0.05)),
                    pane,
                    _block(0.036, win_h, 0.02, FRAME_COLOR, Transform.at(x, y, wz + side * 0.075)),
                )
            )
            panes.append(pane)

        def add_x_window(z: float, y: float, side: float) -> None:
            wx = side * (w / 2)
            pane = _block(0.025, win_h, win_w, DAY_WINDOW_COLOR, Transform.at(wx + side * 0.058, y, z))
            parts.extend(
                (
                    _block(0.05, win_h + 0.12, win_w + 0.12, FRAME_COLOR, Transform.at(wx + side * 0.025, y, z)),
                    _block(0.10, 0.06, win_w + 0.20, TRIM_COLOR, Transform.at(wx + side * 0.05, y - win_h / 2 - 0.05, z)),
                    pane,
                    _block(0.02, win_h, 0.036, FRAME_COLOR, Transform.at(wx + side * 0.075, y, z)),
                )
            )
            panes.append(pane)

        for f in range(self.floors):
            wy = f * FLOOR_HEIGHT + 1.32
            for x in xs:
                if f > 0 or (not self.shop and abs(x) - win_w / 2 > front_ground_clear):
                    add_z_window(x, wy, 1.0)
                add_z_window(x, wy, -1.0)
            for z in zs:
                add_x_window(z, wy, 1.0)
                add_x_window(z, wy, -1.0)

    def _build_flat_roof(self, parts: List[Entity], body_h: float) -> None:
        w, d = self.width, self.depth
        par_h = 0.34
        par_t = 0.16
        cap_h = 0.06
        cap_t = par_t + 0.07
        parts += [
            _block(w - 0.08, 0.08, d - 0.08, self.roof_color, Transform.at(0, body_h + 0.04, 0)),
            *[
                _block(w, par_h, par_t, self.wall_color, Transform.at(0, body_h + par_h / 2, z))
                for z in (-d / 2 + par_t / 2, d / 2 - par_t / 2)
            ],
            *[
                _block(par_t, par_h, d - 2 * par_t, self.wall_color, Transform.at(x, body_h + par_h / 2, 0))
                for x in (-w / 2 + par_t / 2, w / 2 - par_t / 2)
            ],
            *[
                _block(w + 0.08, cap_h, cap_t, self.roof_color, Transform.at(0, body_h + par_h + cap_h / 2, z))
                for z in (-d / 2 + par_t / 2, d / 2 - par_t / 2)
            ],
            *[
                _block(cap_t, cap_h, d + 0.08 - 2 * cap_t, self.roof_color, Transform.at(x, body_h + par_h + cap_h / 2, 0))
                for x in (-w / 2 + par_t / 2, w / 2 - par_t / 2)
            ],
        ]

    def _build_gable_roof(self, parts: List[Entity], body_h: float) -> None:
        w, d = self.width, self.depth
        ridge_along_z = w <= d
        span = w if ridge_along_z else d
        length = d if ridge_along_z else w
        gable_h = min(1.55, max(0.85, span * 0.28))

        # prisma triangular (Cylinder de 3 faces) preenche os dois oitões
        if ridge_along_z:
            gable_transform = Transform(
                position=glm.vec3(0, body_h + gable_h / 3, 0),
                rotation=glm.dvec3(90, 0, 90),
                scale=glm.vec3(gable_h / 1.5, d, w / sqrt(3)),
            )
        else:
            gable_transform = Transform(
                position=glm.vec3(0, body_h + gable_h / 3, 0),
                rotation=glm.dvec3(0, 0, 90),
                scale=glm.vec3(gable_h / 1.5, w, d / sqrt(3)),
            )
        parts.append(
            Cylinder(
                radius=1.0,
                height=1.0,
                segments=3,
                color=self.wall_color,
                transform=gable_transform,
                self_shadow_enabled=False,
            )
        )

        half_s = span / 2
        hyp = hypot(half_s, gable_h)
        eave = 0.24
        end_over = 0.20
        slab_t = 0.10
        slope_len = hyp + eave
        angle = degrees(atan2(gable_h, half_s))
        mid = slope_len / 2
        horiz = mid * (half_s / hyp) + (slab_t / 2) * (gable_h / hyp)
        vert = body_h + gable_h - mid * (gable_h / hyp) + (slab_t / 2) * (half_s / hyp)
        ridge_y = body_h + gable_h + slab_t * (half_s / hyp)

        if ridge_along_z:
            for side in (-1.0, 1.0):
                parts.append(
                    _block(
                        slope_len,
                        slab_t,
                        length + 2 * end_over,
                        self.roof_color,
                        Transform.at(side * horiz, vert, 0, rz=-side * angle),
                    )
                )
            parts.append(
                _block(0.16, 0.11, length + 2 * end_over + 0.04, self.roof_color, Transform.at(0, ridge_y, 0))
            )
        else:
            for side in (-1.0, 1.0):
                parts.append(
                    _block(
                        length + 2 * end_over,
                        slab_t,
                        slope_len,
                        self.roof_color,
                        Transform.at(0, vert, side * horiz, rx=side * angle),
                    )
                )
            parts.append(
                _block(length + 2 * end_over + 0.04, 0.11, 0.16, self.roof_color, Transform.at(0, ridge_y, 0))
            )

        chim_x = (span * 0.22) if ridge_along_z else (-length * 0.24)
        chim_z = (-length * 0.22) if ridge_along_z else (-span * 0.22)
        chim_base = body_h + gable_h * 0.45
        parts += [
            _block(0.42, 0.62, 0.42, TRIM_COLOR, Transform.at(chim_x, chim_base + 0.31, chim_z)),
            Cylinder(
                radius=0.11,
                height=0.22,
                segments=8,
                color=self.roof_color,
                transform=Transform.at(chim_x, chim_base + 0.72, chim_z),
                self_shadow_enabled=False,
            ),
        ]

    def set_lights(self, on: bool) -> None:
        self.lights_on = bool(on)
        color = NIGHT_WINDOW_COLOR if self.lights_on else DAY_WINDOW_COLOR
        for pane in self._panes:
            pane.emissive = self.lights_on
            pane.color = color
