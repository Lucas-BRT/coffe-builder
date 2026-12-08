from dataclasses import dataclass, field
from typing import List, cast

from pyglm import glm

from src.objects import COLORS, Color, Entity, Group, Transform
from src.objects.components import Block, Cylinder


@dataclass
class WallLamp(Group):
    mount = "wall"
    emits_light = True
    self_shadow_enabled = False

    metal_color: Color = field(default_factory=lambda: Color(0.30, 0.24, 0.19, 1))
    shade_color: Color = field(default_factory=lambda: Color(0.97, 0.87, 0.64, 1))
    off_shade_color: Color = field(default_factory=lambda: Color(0.56, 0.49, 0.38, 1))
    light_color: Color = field(default_factory=lambda: Color(1.0, 0.84, 0.58, 1))
    light_intensity: float = 0.14
    on: bool = True

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        plate_d = 0.02
        arm_d = 0.1
        shade_z = plate_d + arm_d
        shade_h = 0.15
        self.light_offset = glm.vec3(0, 0, shade_z + 0.1)

        # origem no centro da face de trás (z=0, y=0), crescendo para +Z
        self.parts = [
            Block(
                width=0.1,
                height=0.18,
                depth=plate_d,
                transform=Transform.at(0, 0, plate_d / 2),
                color=self.metal_color,
            ),
            Block(
                width=0.024,
                height=0.024,
                depth=arm_d,
                transform=Transform.at(0, 0, plate_d + arm_d / 2),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.068,
                height=0.015,
                segments=8,
                transform=Transform.at(0, shade_h / 2 + 0.0075, shade_z),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.068,
                height=0.015,
                segments=8,
                transform=Transform.at(0, -shade_h / 2 - 0.0075, shade_z),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.062,
                height=shade_h,
                segments=8,
                transform=Transform.at(0, 0, shade_z),
                color=self.shade_color,
            ),
        ]
        self.shade = cast(Cylinder, self.parts[-1])
        self._apply_state()

    def toggle(self) -> None:
        self.on = not self.on
        self._apply_state()

    def _apply_state(self) -> None:
        self.shade.emissive = self.on
        self.shade.color = self.shade_color if self.on else self.off_shade_color
