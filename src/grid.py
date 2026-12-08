from math import floor
from typing import Iterator, List, Tuple

from pyglm import glm

from src.objects import Entity, Group
from src.scenes.coffee_shop import ROOM_SIZE

CELL = 0.25
MARGIN = 4  # células do lado de fora da sala, para chegar até a porta
EPSILON = 1e-4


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
            if type(obj).__name__ == "Door":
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

    def _block(self, low: glm.vec3, high: glm.vec3) -> None:
        i0, j0 = self.cell(low.x, low.z)
        i1, j1 = self.cell(high.x - EPSILON, high.z - EPSILON)
        for i in range(max(i0, 0), min(i1, self.size - 1) + 1):
            for j in range(max(j0, 0), min(j1, self.size - 1) + 1):
                self.blocked[i][j] = True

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
