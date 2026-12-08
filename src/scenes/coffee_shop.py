from __future__ import annotations

from dataclasses import dataclass, field
from math import cos, pi, sin
from typing import List, Optional

import numpy as np
from pyglm import glm

from src.objects import COLORS, Color, Entity, Group, Mesh, Transform
from src.objects.armchair import Armchair
from src.objects.cafe_chair import CafeChair
from src.objects.coffee_machine import CoffeeMachine
from src.objects.coffee_table import CoffeeTable
from src.objects.components import Block
from src.objects.cup import Cup
from src.objects.door import Door
from src.objects.floor_lamp import FloorLamp
from src.objects.L_counter import LCounter
from src.objects.menu import Menu
from src.objects.round_table import RoundTable
from src.objects.window import SILL_HEIGHT, Window
from src.scenes import Scene, mix
from src.texture import Texture

ROOM_SIZE = 6.0
WALL_HEIGHT = 2.4
WALL_THICKNESS = 0.1
FLOOR_THICKNESS = 0.05

ISLAND_SIZE = 16.0  # grama até aqui, com a calçada em volta da sala
SIDEWALK_WIDTH = 1.5

FLOOR_COLOR = Color(0.8, 0.86, 0.95, 1)  # tinta clara sobre a madeira
BACK_WALL_COLOR = Color(0.62, 0.70, 0.58, 1)  # verde-sálvia
SIDE_WALL_COLOR = Color(0.93, 0.87, 0.76, 1)  # creme
CEILING_COLOR = Color(0.96, 0.93, 0.87, 1)
SIDEWALK_COLOR = Color(0.82, 0.8, 0.76, 1)
GRASS_COLOR = Color(0.52, 0.66, 0.42, 1)
LIGHT_COLOR = Color(1.0, 0.86, 0.62, 1)

# astro que ilumina a sala de longe: sol de dia, lua (mais fraca e azulada) de noite
SUN_INTENSITY = 0.35
MOON_COLOR = Color(0.5, 0.62, 1.0, 1)
MOON_INTENSITY = 0.12
GOLDEN_COLOR = Color(1.0, 0.62, 0.32, 1)  # luz do entardecer

# céu (topo, base) de dia, ao entardecer e à noite
DAY_SKY = (Color(0.98, 0.85, 0.7, 1), Color(0.99, 0.94, 0.86, 1))
DUSK_SKY = (Color(0.55, 0.42, 0.62, 1), Color(0.98, 0.62, 0.4, 1))
NIGHT_SKY = (Color(0.04, 0.05, 0.12, 1), Color(0.1, 0.12, 0.24, 1))

DAY_SECONDS = 600.0  # duração de um dia inteiro
NOON = 0.5  # time_of_day: 0 = meia-noite, 0.25 = nascer do sol, 0.75 = pôr do sol

COUNTER_BODY_COLOR = Color(0.7, 0.4, 0.32, 1)  # terracota apagada
COUNTER_TOP_COLOR = Color(0.97, 0.95, 0.9, 1)  # mármore claro
COUNTER_PLINTH_COLOR = Color(0.2, 0.12, 0.08, 1)

TABLE_TOP_COLOR = Color(0.98, 0.93, 0.82, 1)
WOOD_COLOR = Color(0.42, 0.26, 0.16, 1)  # estrutura de mesas e cadeiras

# cada conjunto de mesa ganha uma cor de assento diferente
SEAT_COLORS = [
    Color(0.85, 0.55, 0.52, 1),  # rosa antigo
    Color(0.45, 0.58, 0.72, 1),  # jeans
    Color(0.88, 0.74, 0.42, 1),  # mostarda suave
    Color(0.55, 0.68, 0.52, 1),  # sálvia
]


def dining_set(x: float, z: float, seat_color: Color) -> Group:
    """Uma mesa com 4 cadeiras viradas para ela, uma de cada lado"""
    table = RoundTable(top_color=TABLE_TOP_COLOR, leg_color=WOOD_COLOR)
    # centro da cadeira até o centro da mesa: metade da mesa + metade do
    # assento, menos um pouco para a cadeira ficar "enfiada" embaixo do tampo
    distance = table.width / 2 + 0.21 - 0.06

    def chair(transform: Transform) -> CafeChair:
        return CafeChair(
            transform=transform, frame_color=WOOD_COLOR, seat_color=seat_color
        )

    chairs: List[Entity] = [
        chair(Transform.at(0, 0, -distance)),
        chair(Transform.at(0, 0, distance, ry=180)),
        chair(Transform.at(-distance, 0, 0, ry=90)),
        chair(Transform.at(distance, 0, 0, ry=-90)),
    ]
    return Group(parts=[table, *chairs], transform=Transform.at(x, 0, z))


@dataclass
class Wall(Block):
    # normal apontando para dentro da sala
    side: glm.vec3 = field(default_factory=glm.vec3)
    # com janelas, a parede é desenhada por estes blocos ao redor dos furos
    pieces: List[Block] = field(default_factory=list)

    def render(self, renderer, parent=None) -> None:
        if not self.pieces:
            super().render(renderer, parent)
        for piece in self.pieces:
            piece.render(renderer, parent)

    def render_shadow(self, renderer, parent=None) -> None:
        if not self.pieces:
            super().render_shadow(renderer, parent)
        for piece in self.pieces:
            piece.render_shadow(renderer, parent)

    def cut(self, windows: List[Window]) -> None:
        """Refaz os blocos da parede com um furo para cada janela"""
        for piece in self.pieces:
            piece.mesh.delete()
        self.pieces = []
        if not windows:
            return
        along = 0 if self.side.z else 2
        center = self.transform.position
        length = self.width if self.side.z else self.depth
        start, end = center[along] - length / 2, center[along] + length / 2
        holes = sorted(
            (
                max(w.transform.position[along] - w.width / 2, start),
                min(w.transform.position[along] + w.width / 2, end),
                w.transform.position.y,
                w.transform.position.y + w.height,
            )
            for w in windows
        )

        def piece(a0: float, a1: float, y0: float, y1: float) -> None:
            if a1 - a0 < 1e-3 or y1 - y0 < 1e-3:
                return
            pos = glm.vec3(center)
            pos[along], pos.y = (a0 + a1) / 2, (y0 + y1) / 2
            self.pieces.append(
                Block(
                    width=a1 - a0 if self.side.z else self.width,
                    height=y1 - y0,
                    depth=self.depth if self.side.z else a1 - a0,
                    transform=Transform.at(pos.x, pos.y, pos.z),
                    color=self.color,
                    texture=self.texture,
                    uv_tile=self.uv_tile,
                )
            )
            if self.uv_tile is not None:
                self._continue_uvs(self.pieces[-1])

        cursor = start
        for a0, a1, y0, y1 in holes:
            a0 = max(a0, cursor)
            piece(cursor, a0, 0, WALL_HEIGHT)
            piece(a0, a1, 0, y0)
            piece(a0, a1, y1, WALL_HEIGHT)
            cursor = max(cursor, a1)
        piece(cursor, end, 0, WALL_HEIGHT)

    def _continue_uvs(self, piece: Block) -> None:
        """UV do bloco seguindo o da parede inteira, para o padrão não recomeçar em cada pedaço"""
        wall_v = np.array(Block.build_vertices(self.width, self.height, self.depth))
        wall_uv = np.array(Block.build_uvs(self.width, self.height, self.depth, self.uv_tile))
        vertices = Block.build_vertices(piece.width, piece.height, piece.depth)
        local_v = np.array(vertices)
        offset = np.array(piece.transform.position - self.transform.position)
        uvs = []
        # cada face tem 6 vértices e um mapeamento linear posição -> uv
        for f in range(0, len(wall_v), 6):
            ones = np.ones((6, 1))
            face = np.hstack([wall_v[f : f + 6], ones])
            coef = np.linalg.lstsq(face, wall_uv[f : f + 6], rcond=None)[0]
            moved = np.hstack([local_v[f : f + 6] + offset, ones])
            uvs += [glm.vec2(*uv) for uv in moved @ coef]
        piece.mesh.delete()
        piece.mesh = Mesh.from_vertices(vertices, glm.array(uvs))


class CoffeeShopScene(Scene):
    def __init__(self) -> None:
        super().__init__()
        self.iso_zoom = 4.5

        half = ROOM_SIZE / 2

        self.light = Block(
            width=0.35,
            height=0.35,
            depth=0.35,
            color=LIGHT_COLOR,
            emissive=True,
        )
        self.objects.append(self.light)

        self.floor = Block(
            width=ROOM_SIZE,
            height=FLOOR_THICKNESS,
            depth=ROOM_SIZE,
            transform=Transform.at(0, -FLOOR_THICKNESS / 2, 0),
            color=FLOOR_COLOR,
            grid_enabled=True,
            texture=Texture("madeira.png"),
            uv_tile=1.0,
        )
        self.objects.append(self.floor)

        # calçada e grama ficam abaixo do piso da sala
        sidewalk = ROOM_SIZE + 2 * (WALL_THICKNESS + SIDEWALK_WIDTH)
        for size, top, color in (
            (ISLAND_SIZE, -0.06, GRASS_COLOR),
            (sidewalk, -0.03, SIDEWALK_COLOR),
        ):
            self.objects.append(
                Block(
                    width=size,
                    height=0.1,
                    depth=size,
                    transform=Transform.at(0, top - 0.05, 0),
                    color=color,
                    grid_enabled=True,
                    self_shadow_enabled=False,
                )
            )

        outer = ROOM_SIZE + 2 * WALL_THICKNESS
        reach = half + WALL_THICKNESS / 2
        mid = WALL_HEIGHT / 2

        def wall(w, h, d, x, y, z, side, color) -> Wall:
            return Wall(
                width=w,
                height=h,
                depth=d,
                transform=Transform.at(x, y, z),
                color=color,
                texture=Texture.load("reboco.png"),
                uv_tile=1.5,
                side=glm.vec3(*side),
            )

        t = WALL_THICKNESS
        self.walls = [
            wall(outer, WALL_HEIGHT, t, 0, mid, -reach, (0, 0, 1), BACK_WALL_COLOR),
            wall(outer, WALL_HEIGHT, t, 0, mid, reach, (0, 0, -1), BACK_WALL_COLOR),
            wall(t, WALL_HEIGHT, ROOM_SIZE, -reach, mid, 0, (1, 0, 0), SIDE_WALL_COLOR),
            wall(t, WALL_HEIGHT, ROOM_SIZE, reach, mid, 0, (-1, 0, 0), SIDE_WALL_COLOR),
        ]
        self.ceiling = wall(
            outer, t, outer, 0, WALL_HEIGHT + t / 2, 0, (0, -1, 0), CEILING_COLOR
        )
        self.objects += [*self.walls, self.ceiling]

        # luz, chão, calçada e paredes ficam fixos
        for structure in self.objects:
            structure.selectable = False

        counter = LCounter(
            transform=Transform.at(-1.2, 0, -1.9),
            body_color=COUNTER_BODY_COLOR,
            top_color=COUNTER_TOP_COLOR,
            plinth_color=COUNTER_PLINTH_COLOR,
        )
        counter.parts += [
            CoffeeMachine(transform=Transform.at(0.7, counter.height, -0.1)),
            Cup(transform=Transform.at(0.0, counter.height, 0.1)),
            Cup(transform=Transform.at(-0.35, counter.height, 0.05, ry=40)),
        ]
        self.objects.append(counter)
        self.objects.append(FloorLamp(transform=Transform.at(-2.6, 0, 2.4)))
        self.objects.append(Menu(transform=Transform.at(-1.2, 1.55, -half)))
        self.objects.append(Door(transform=Transform.at(2.2, 0, -half)))
        self.objects.append(Window(transform=Transform.at(0.6, SILL_HEIGHT, -half)))
        self.objects.append(Window(transform=Transform.at(-half, SILL_HEIGHT, 1.0, ry=90)))

        # 4 mesas em grade 2x2 na parte da frente da sala
        positions = [(x, z) for x in (-1.5, 1.5) for z in (-0.2, 1.9) if (x, z) != (1.5, 1.9)]
        for (x, z), seat_color in zip(positions, SEAT_COLORS):
            self.objects.append(dining_set(x, z, seat_color))

        self.objects.append(CoffeeTable(transform=Transform.at(1.5, 0, 1.9)))
        self.objects.append(Armchair(transform=Transform.at(0.7, 0, 1.9, ry=90)))
        self.objects.append(Armchair(transform=Transform.at(2.3, 0, 1.9, ry=-90)))

        # começa ao meio-dia; a virada forçada já deixa as luminárias apagadas
        self.time_of_day = NOON
        self._night_applied = not self.is_night
        self._apply_time()

    def update_visibility(self, direction: Optional[glm.vec3]) -> None:
        """
        Esconde o teto e as paredes que ficam entre a câmera e a sala (normal
        na mesma direção do olhar), junto com o que está preso nelas.
        Sem direção (primeira pessoa) tudo aparece
        """
        self.hidden.clear()
        if direction is None:
            return
        hidden = [w for w in [*self.walls, self.ceiling] if glm.dot(w.side, direction) > 0]
        self.hidden.update(id(w) for w in hidden)
        for obj in self.objects:
            if getattr(obj, "mount", "floor") != "wall":
                continue
            if id(self.wall_of(obj)) in self.hidden:
                self.hidden.add(id(obj))

    def wall_of(self, obj: Entity) -> Wall:
        """A parede mais próxima do objeto é a que ele está encostado"""
        p = obj.transform.position
        return min(self.walls, key=lambda w: glm.dot(w.side, p) + ROOM_SIZE / 2)

    def cut_walls(self) -> None:
        windows = [o for o in self.objects if isinstance(o, Window)]
        for wall in self.walls:
            wall.cut([w for w in windows if self.wall_of(w) is wall])

    @property
    def is_night(self) -> bool:
        return not 0.25 <= self.time_of_day < 0.75

    def update(self, dt: float) -> None:
        if self.time_frozen:
            return
        self.time_of_day = (self.time_of_day + dt / DAY_SECONDS) % 1.0
        self._apply_time()

    def toggle_night(self) -> None:
        """Pula para a meia-noite (de dia) ou para o meio-dia (de noite)"""
        self.time_of_day = NOON if self.is_night else 0.0
        self._apply_time()

    def _apply_time(self) -> None:
        angle = 2 * pi * (self.time_of_day - 0.25)
        height = sin(angle)
        # o astro faz o mesmo arco de dia e de noite; a lua só tem outra cor e força
        pull = 25 - cos(angle) * 30
        self.light.move_to(pull, max(abs(height) * 50, 15), pull)

        def smooth(x: float) -> float:
            x = min(max(x, 0.0), 1.0)
            return x * x * (3 - 2 * x)

        # night: noite -> entardecer, day: entardecer -> dia
        night, day = smooth((height + 0.15) / 0.3), smooth((height - 0.15) / 0.35)
        self.light.color = mix(mix(MOON_COLOR, GOLDEN_COLOR, night), LIGHT_COLOR, day)
        self.sky_intensity = MOON_INTENSITY + (SUN_INTENSITY - MOON_INTENSITY) * night
        self.sky_top, self.sky_color = (
            mix(mix(n, d, night), y, day)
            for n, d, y in zip(NIGHT_SKY, DUSK_SKY, DAY_SKY)
        )
        if self.is_night != self._night_applied:
            # luminárias só mudam na virada, o toggle manual vale entre elas
            self._night_applied = self.is_night
            for lamp in self._lamps(self.objects):
                if lamp.on != self.is_night:
                    lamp.toggle()

    @classmethod
    def _lamps(cls, entities: List[Entity]):
        for entity in entities:
            if getattr(entity, "emits_light", False):
                yield entity
            yield from cls._lamps(getattr(entity, "parts", []))
