from math import floor
from typing import Iterator, List, Optional, Set, Tuple

from pyglm import glm

from src.objects import Entity, Group
from src.objects.cafe_chair import CafeChair
from src.objects.chair import Chair
from src.objects.counter import Counter
from src.objects.door import Door
from src.objects.L_counter import LCounter
from src.objects.stool import Stool
from src.scenes.coffee_shop import ROOM_SIZE

CELL = 0.25
MARGIN = 4  # células do lado de fora da sala, para chegar até a porta
EPSILON = 1e-4


def _find(entities, kinds, parent=None):
    """(peça, matriz do pai) de cada Entity dos tipos pedidos, inclusive dentro de Groups"""
    for entity in entities:
        if isinstance(entity, kinds):
            yield entity, parent
        elif isinstance(entity, Group):
            yield from _find(entity.parts, kinds, entity.world_matrix(parent))


class Grid:
    """Ocupação da sala no plano XZ: blocked[i][j], i no eixo X e j no eixo Z"""

    def __init__(self) -> None:
        self.half = ROOM_SIZE / 2
        self.size = int(ROOM_SIZE / CELL) + 2 * MARGIN
        self.origin = -self.half - MARGIN * CELL
        self.blocked: List[List[bool]] = []
        self.rebuild([])

    def cell(self, x: float, z: float) -> Tuple[int, int]:
        return floor((x - self.origin) / CELL), floor((z - self.origin) / CELL)

    def center(self, i: int, j: int) -> Tuple[float, float]:
        return self.origin + (i + 0.5) * CELL, self.origin + (j + 0.5) * CELL

    def is_blocked(self, i: int, j: int) -> bool:
        inside = 0 <= i < self.size and 0 <= j < self.size
        return not inside or self.blocked[i][j]

    def rebuild(self, objects: List[Entity]) -> None:
        edge = range(MARGIN, self.size - MARGIN)
        self.blocked = [
            [not (i in edge and j in edge) for j in range(self.size)]
            for i in range(self.size)
        ]
        for obj in objects:
            if isinstance(obj, Door):
                self._open_door(obj)
            elif obj.selectable and obj.mount not in ("wall", "ceiling"):
                for low, high in self._boxes(obj):
                    self._block(low, high)

    @classmethod
    def _boxes(cls, entity: Entity, parent=None) -> Iterator[Tuple[glm.vec3, glm.vec3]]:
        # caixa de cada peça, para a cadeira embaixo da mesa não virar um bloco só
        if isinstance(entity, Group):
            matrix = entity.world_matrix(parent)
            for part in entity.parts:
                yield from cls._boxes(part, matrix)
        else:
            yield entity.bounds(parent)

    def _cells(self, low: glm.vec3, high: glm.vec3) -> Iterator[Tuple[int, int]]:
        i0, j0 = self.cell(low.x, low.z)
        i1, j1 = self.cell(high.x - EPSILON, high.z - EPSILON)
        for i in range(max(i0, 0), min(i1, self.size - 1) + 1):
            for j in range(max(j0, 0), min(j1, self.size - 1) + 1):
                yield i, j

    def _block(self, low: glm.vec3, high: glm.vec3) -> None:
        for i, j in self._cells(low, high):
            self.blocked[i][j] = True

    def door_outside(self, door: Entity) -> Tuple[float, float]:
        """Ponto na rua, logo em frente à porta"""
        position = door.transform.position
        on_x = abs(position.x) > abs(position.z)
        sign = 1 if (position.x if on_x else position.z) > 0 else -1
        outward = sign * (self.half + CELL / 2)
        return (outward, position.z) if on_x else (position.x, outward)

    def _open_door(self, door: Entity) -> None:
        """Libera a faixa de fora da sala em frente à porta"""
        low, high = door.bounds()
        position = door.transform.position
        on_x = abs(position.x) > abs(position.z)  # parede perpendicular ao eixo X
        sign = 1 if (position.x if on_x else position.z) > 0 else -1
        lateral = (low.z, high.z) if on_x else (low.x, high.x)
        for i in range(self.size):
            for j in range(self.size):
                x, z = self.center(i, j)
                outward, along = (x, z) if on_x else (z, x)
                if outward * sign > self.half and lateral[0] <= along <= lateral[1]:
                    self.blocked[i][j] = False

    def _around(self, entities: List[Tuple[Entity, object]]) -> Set[Tuple[int, int]]:
        """Células livres coladas (4 vizinhos) em alguma das peças"""
        cells = {
            cell
            for entity, parent in entities
            for low, high in self._boxes(entity, parent)
            for cell in self._cells(low, high)
        }
        near = {
            (i + di, j + dj)
            for i, j in cells
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))
        }
        return {c for c in near - cells if not self.is_blocked(*c)}

    def check(self, objects: List[Entity]) -> Optional[str]:
        """Por que a sala não pode abrir (sem acento, para o HUD), ou None"""
        doors = [o for o in objects if isinstance(o, Door)]
        if not doors:
            return "FALTA UMA PORTA"
        counters = list(_find(objects, (Counter, LCounter)))
        if not counters:
            return "FALTA UM BALCAO"
        seats = list(_find(objects, (Chair, CafeChair, Stool)))
        if not seats:
            return "FALTA UM ASSENTO"
        # tudo que a porta alcança forma uma região só: basta o balcão e um assento caírem nela
        todo = [self.cell(*self.door_outside(d)) for d in doors]
        reached = set(todo)
        while todo:
            i, j = todo.pop()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cell = (i + di, j + dj)
                if cell not in reached and not self.is_blocked(*cell):
                    reached.add(cell)
                    todo.append(cell)
        if not reached & self._around(counters):
            return "SEM CAMINHO ATE O BALCAO"
        if not reached & self._around(seats):
            return "SEM CAMINHO ATE UM ASSENTO"
        return None

    def free(self, x: float, z: float, radius: float) -> bool:
        """Nenhuma célula ocupada sob o quadrado de lado 2*radius em (x, z)"""
        i0, j0 = self.cell(x - radius, z - radius)
        i1, j1 = self.cell(x + radius, z + radius)
        return not any(
            self.is_blocked(i, j)
            for i in range(i0, i1 + 1)
            for j in range(j0, j1 + 1)
        )

    def fits(self, x: float, z: float, radius: float) -> bool:
        """Livre e dentro da sala (a porta só vale para os NPCs)"""
        limit = self.half - radius
        return abs(x) <= limit and abs(z) <= limit and self.free(x, z, radius)

    def nearest_free(self, x: float, z: float, radius: float) -> Tuple[float, float]:
        spots = [
            self.center(i, j)
            for i in range(self.size)
            for j in range(self.size)
            if self.fits(*self.center(i, j), radius)
        ]
        return min(spots, key=lambda s: (s[0] - x) ** 2 + (s[1] - z) ** 2, default=(x, z))
