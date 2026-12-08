from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block, Sphere

SHOE_COLOR = Color(0.26, 0.18, 0.13, 1)
LEG_XS = (-0.072, 0.072)
ARM_XS = (-0.17, 0.17)


@dataclass
class Person(Group):
    shirt_color: Color = field(default_factory=lambda: Color(0.32, 0.52, 0.50, 1))
    pants_color: Color = field(default_factory=lambda: Color(0.45, 0.58, 0.72, 1))
    hair_color: Color = field(default_factory=lambda: Color(0.32, 0.20, 0.13, 1))
    skin_color: Color = field(default_factory=lambda: Color(0.93, 0.76, 0.63, 1))
    seated: bool = False

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        self.self_shadow_enabled = False

        self._forearms = [
            Block(
                width=0.065,
                height=0.15,
                depth=0.075,
                color=self.skin_color,
                self_shadow_enabled=False,
            )
            for _ in ARM_XS
        ]
        self._upper = Group(
            parts=[
                Block(
                    width=0.25,
                    height=0.08,
                    depth=0.15,
                    transform=Transform.at(0, 0.04, 0),
                    color=self.pants_color,
                    self_shadow_enabled=False,
                ),
                Block(
                    width=0.27,
                    height=0.33,
                    depth=0.16,
                    transform=Transform.at(0, 0.245, 0),
                    color=self.shirt_color,
                    self_shadow_enabled=False,
                ),
                *[
                    Block(
                        width=0.07,
                        height=0.14,
                        depth=0.08,
                        transform=Transform.at(ax, 0.33, 0),
                        color=self.shirt_color,
                        self_shadow_enabled=False,
                    )
                    for ax in ARM_XS
                ],
                *self._forearms,
                Block(
                    width=0.08,
                    height=0.04,
                    depth=0.08,
                    transform=Transform.at(0, 0.43, 0),
                    color=self.skin_color,
                    self_shadow_enabled=False,
                ),
                Sphere(
                    radius=0.115,
                    stacks=8,
                    sectors=12,
                    transform=Transform.at(0, 0.555, 0),
                    color=self.skin_color,
                    self_shadow_enabled=False,
                ),
                # calota deslocada para trás deixa o rosto livre em +Z
                Sphere(
                    radius=0.122,
                    stacks=6,
                    sectors=12,
                    transform=Transform.at(0, 0.575, -0.018),
                    color=self.hair_color,
                    self_shadow_enabled=False,
                ),
                Block(
                    width=0.22,
                    height=0.14,
                    depth=0.09,
                    transform=Transform.at(0, 0.535, -0.075),
                    color=self.hair_color,
                    self_shadow_enabled=False,
                ),
            ]
        )

        self._thighs = [
            Block(
                width=0.095,
                height=0.23,
                depth=0.095,
                color=self.pants_color,
                self_shadow_enabled=False,
            )
            for _ in LEG_XS
        ]
        self._shins = [
            Block(
                width=0.09,
                height=0.22,
                depth=0.09,
                color=self.pants_color,
                self_shadow_enabled=False,
            )
            for _ in LEG_XS
        ]
        self._shoes = [
            Block(
                width=0.092,
                height=0.05,
                depth=0.135,
                color=SHOE_COLOR,
                self_shadow_enabled=False,
            )
            for _ in LEG_XS
        ]

        self.parts = [self._upper, *self._thighs, *self._shins, *self._shoes]
        self.set_seated(self.seated)

    def set_seated(self, seated: bool) -> None:
        self.seated = seated
        if seated:
            self._upper.transform = Transform.at(0, 0, 0)
            for arm, ax in zip(self._forearms, ARM_XS):
                arm.transform = Transform.at(ax, 0.23, 0.055, rx=-55)
            for thigh, shin, shoe, lx in zip(
                self._thighs, self._shins, self._shoes, LEG_XS
            ):
                thigh.transform = Transform.at(lx, 0.0475, 0.115, rx=90)
                shin.transform = Transform.at(lx, -0.06, 0.21)
                shoe.transform = Transform.at(lx, -0.195, 0.23)
        else:
            self._upper.transform = Transform.at(0, 0.50, 0)
            for arm, ax in zip(self._forearms, ARM_XS):
                arm.transform = Transform.at(ax, 0.185, 0)
            for thigh, shin, shoe, lx in zip(
                self._thighs, self._shins, self._shoes, LEG_XS
            ):
                thigh.transform = Transform.at(lx, 0.385, 0)
                shin.transform = Transform.at(lx, 0.16, 0)
                shoe.transform = Transform.at(lx, 0.025, 0.02)
