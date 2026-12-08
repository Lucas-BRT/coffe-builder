from dataclasses import dataclass, field
from typing import List, cast

from pyglm import glm

from src.objects import COLORS, Color, Entity, Group, Transform
from src.objects.components import Cylinder, Sphere


@dataclass
class PendantLamp(Group):
    mount = "ceiling"
    emits_light = True
    self_shadow_enabled = False

    drop: float = 0.65
    metal_color: Color = field(default_factory=lambda: Color(0.30, 0.24, 0.19, 1))
    dome_color: Color = field(default_factory=lambda: Color(0.32, 0.52, 0.50, 1))
    shade_color: Color = field(default_factory=lambda: Color(0.97, 0.87, 0.64, 1))
    off_shade_color: Color = field(default_factory=lambda: Color(0.56, 0.49, 0.38, 1))
    light_color: Color = field(default_factory=lambda: Color(1.0, 0.84, 0.58, 1))
    light_intensity: float = 0.20
    on: bool = True

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        canopy_h = 0.025
        dome_h = 0.12
        bulb_r = 0.055
        cord_h = self.drop - canopy_h - dome_h - bulb_r * 0.6
        if cord_h <= 0.05:
            raise ValueError("PendantLamp drop is too short")

        dome_top = -canopy_h - cord_h
        bulb_y = dome_top - dome_h
        self.light_offset = glm.vec3(0, bulb_y - bulb_r - 0.03, 0)

        # origem no teto (y=0), crescendo para -Y
        self.parts = [
            Cylinder(
                radius=0.06,
                height=canopy_h,
                segments=8,
                transform=Transform.at(0, -canopy_h / 2, 0),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.008,
                height=cord_h,
                segments=6,
                transform=Transform.at(0, -canopy_h - cord_h / 2, 0),
                color=self.metal_color,
            ),
            Cylinder(
                radius=0.16,
                height=dome_h,
                segments=10,
                transform=Transform.at(0, dome_top - dome_h / 2, 0),
                color=self.dome_color,
            ),
            Sphere(
                radius=bulb_r,
                stacks=6,
                sectors=10,
                transform=Transform.at(0, bulb_y, 0),
                color=self.shade_color,
            ),
        ]
        self.bulb = cast(Sphere, self.parts[-1])
        self._apply_state()

    def toggle(self) -> None:
        self.on = not self.on
        self._apply_state()

    def _apply_state(self) -> None:
        self.bulb.emissive = self.on
        self.bulb.color = self.shade_color if self.on else self.off_shade_color
