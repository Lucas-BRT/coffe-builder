from dataclasses import dataclass, field
from typing import List

from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block, Cylinder

@dataclass
class Barista(Group):
    skin_color: Color = field(default_factory=lambda: Color(0.96, 0.76, 0.6, 1))
    shirt_color: Color = field(default_factory=lambda: Color(0.96, 0.94, 0.88, 1))
    apron_color: Color = field(default_factory=lambda: Color(0.35, 0.2, 0.12, 1))
    cap_color: Color = field(default_factory=lambda: Color(0.78, 0.2, 0.18, 1))
    pants_color: Color = field(default_factory=lambda: Color(0.18, 0.2, 0.3, 1))
    hair_color: Color = field(default_factory=lambda: Color(0.2, 0.12, 0.08, 1))

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        skin, shirt, apron = self.skin_color, self.shirt_color, self.apron_color
        hair = self.hair_color
        dark = Color(0.1, 0.08, 0.08, 1)
        shoes = Color(0.15, 0.1, 0.08, 1)
        white = Color(0.97, 0.95, 0.9, 1)
        skin_dark = Color(skin.r * 0.93, skin.g * 0.88, skin.b * 0.87, 1)

        def box(w: float, h: float, d: float, x: float, y: float, z: float, color: Color) -> Block:
            return Block(width=w, height=h, depth=d, transform=Transform.at(x, y, z), color=color)

        head_y = 1.58
        face_z = 0.11

        legs_and_body: List[Entity] = [
            # pernas e sapatos
            box(0.14, 0.78, 0.16, -0.1, 0.45, 0, self.pants_color),
            box(0.14, 0.78, 0.16, 0.1, 0.45, 0, self.pants_color),
            box(0.14, 0.06, 0.24, -0.1, 0.03, 0.03, shoes),
            box(0.14, 0.06, 0.24, 0.1, 0.03, 0.03, shoes),
            # tronco
            box(0.42, 0.56, 0.24, 0, 1.12, 0, shirt),
            # avental: saia, peito, bolso e alças
            box(0.36, 0.52, 0.02, 0, 1.04, 0.13, apron),
            box(0.26, 0.14, 0.02, 0, 1.33, 0.13, apron),
            box(0.2, 0.1, 0.015, 0, 0.95, 0.1475, Color(0.5, 0.32, 0.2, 1)),
            box(0.03, 0.05, 0.02, -0.09, 1.425, 0.13, apron),
            box(0.03, 0.05, 0.02, 0.09, 1.425, 0.13, apron),
            # crachá com um risquinho de "nome"
            box(0.075, 0.04, 0.012, -0.07, 1.33, 0.146, white),
            box(0.045, 0.008, 0.004, -0.07, 1.33, 0.153, dark),
        ]

        arms: List[Entity] = [
            # braço esquerdo, caído
            box(0.1, 0.28, 0.12, -0.26, 1.26, 0, shirt),
            box(0.08, 0.24, 0.09, -0.26, 1.0, 0, skin),
            box(0.08, 0.08, 0.09, -0.26, 0.84, 0, skin),
            # braço direito, dobrado para a frente segurando um copo
            box(0.1, 0.28, 0.12, 0.26, 1.26, 0, shirt),
            box(0.08, 0.08, 0.26, 0.26, 1.07, 0.09, skin),
            box(0.08, 0.08, 0.08, 0.26, 1.07, 0.26, skin),
            Cylinder(radius=0.035, height=0.09, segments=8,
                transform=Transform.at(0.26, 1.155, 0.27), color=white),
            Cylinder(radius=0.028, height=0.004, segments=8,
                transform=Transform.at(0.26, 1.201, 0.27),
                color=Color(0.25, 0.13, 0.07, 1)),
        ]

        head: List[Entity] = [
            # pescoço e cabeça
            box(0.09, 0.06, 0.09, 0, 1.43, 0, skin),
            box(0.22, 0.24, 0.22, 0, head_y, 0, skin),
            # orelhas
            box(0.02, 0.05, 0.04, -0.12, head_y, 0, skin),
            box(0.02, 0.05, 0.04, 0.12, head_y, 0, skin),
            # cabelo atrás e nas laterais, para não aparecer pele nua de costas
            box(0.23, 0.17, 0.04, 0, head_y + 0.04, -0.115, hair),
            box(0.02, 0.07, 0.07, -0.115, head_y + 0.05, -0.04, hair),
            box(0.02, 0.07, 0.07, 0.115, head_y + 0.05, -0.04, hair),
            # boné: copa, topo e aba
            box(0.24, 0.08, 0.24, 0, 1.74, 0, self.cap_color),
            box(0.18, 0.03, 0.18, 0, 1.795, 0, self.cap_color),
            box(0.24, 0.02, 0.11, 0, 1.705, 0.175, self.cap_color),
            # sobrancelhas
            box(0.065, 0.014, 0.008, -0.055, 1.658, face_z + 0.004, hair),
            box(0.065, 0.014, 0.008, 0.055, 1.658, face_z + 0.004, hair),
            # óculos: armação, lente e olho
            *[
                part
                for x in (-0.055, 0.055)
                for part in (
                    box(0.08, 0.06, 0.006, x, 1.605, face_z + 0.003, dark),
                    box(0.06, 0.04, 0.008, x, 1.605, face_z + 0.008,
                        Color(0.7, 0.85, 0.95, 1)),
                    box(0.025, 0.03, 0.01, x, 1.605, face_z + 0.0135, dark),
                )
            ],
            box(0.03, 0.012, 0.006, 0, 1.612, face_z + 0.003, dark),  # ponte
            # bochechas, nariz, bigode e sorriso
            box(0.03, 0.02, 0.006, -0.075, 1.535, face_z + 0.003, Color(0.95, 0.55, 0.5, 1)),
            box(0.03, 0.02, 0.006, 0.075, 1.535, face_z + 0.003, Color(0.95, 0.55, 0.5, 1)),
            box(0.035, 0.05, 0.04, 0, 1.55, face_z + 0.02, skin_dark),
            box(0.12, 0.03, 0.025, 0, 1.51, face_z + 0.0125, hair),
            box(0.06, 0.015, 0.008, 0, 1.468, face_z + 0.004, Color(0.6, 0.2, 0.2, 1)),
            box(0.012, 0.012, 0.008, -0.036, 1.48, face_z + 0.004, Color(0.6, 0.2, 0.2, 1)),
            box(0.012, 0.012, 0.008, 0.036, 1.48, face_z + 0.004, Color(0.6, 0.2, 0.2, 1)),
        ]

        self.parts = [*legs_and_body, *arms, *head]
