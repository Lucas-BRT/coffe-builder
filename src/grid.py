import heapq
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
BODY_RADIUS = 0.15  # folga do corpo de um NPC ao andar
STEPS = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
MARGIN = 4  # células do lado de fora da sala, para chegar até a porta
EPSILON = 1e-4


def find(entities, kinds, parent=None):
    """(peça, matriz do pai) de cada Entity dos tipos pedidos, inclusive dentro de Groups"""
    for entity in entities:
        if isinstance(entity, kinds):
            yield entity, parent
        elif isinstance(entity, Group):
            yield from find(entity.parts, kinds, entity.world_matrix(parent))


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

    def around(self, entities: List[Tuple[Entity, object]]) -> Set[Tuple[int, int]]:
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

    def checklist(self, objects: List[Entity]) -> List[Tuple[bool, str]]:
        """Requisitos para abrir a cafeteria: (cumprido, texto sem acento para o HUD)"""
        doors = [o for o in objects if isinstance(o, Door)]
        counters = list(find(objects, (Counter, LCounter)))
        seats = list(find(objects, (Chair, CafeChair, Stool)))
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
        to_counter = bool(counters) and bool(reached & self.around(counters))
        to_seat = bool(seats) and bool(reached & self.around(seats))
        rows = [
            (bool(doors), "PORTA OK", "COLOQUE UMA PORTA"),
            (bool(counters), "BALCAO OK", "COLOQUE UM BALCAO"),
            (bool(seats), "ASSENTO OK", "COLOQUE UM ASSENTO"),
            (to_counter, "CAMINHO ATE O BALCAO OK", "LIBERE O CAMINHO ATE O BALCAO"),
            (to_seat, "CAMINHO ATE UM ASSENTO OK", "LIBERE O CAMINHO ATE UM ASSENTO"),
        ]
        return [(ok, done if ok else invite) for ok, done, invite in rows]

    def path(
        self, start: Tuple[float, float], goal: Tuple[float, float]
    ) -> Optional[List[Tuple[float, float]]]:
        """Caminho A* (centros das células, sem a de partida); tenta com folga, depois sem"""
        for clearance in (True, False):
            found = self._astar(self.cell(*start), self.cell(*goal), clearance)
            if found is not None:
                return found
        return None

    def _astar(
        self, start: Tuple[int, int], goal: Tuple[int, int], clearance: bool
    ) -> Optional[List[Tuple[float, float]]]:
        def ok(cell: Tuple[int, int]) -> bool:
            if self.is_blocked(*cell):
                return False
            return not clearance or cell in (start, goal) or self.free(*self.center(*cell), BODY_RADIUS)

        def estimate(cell: Tuple[int, int]) -> float:
            dx, dy = abs(cell[0] - goal[0]), abs(cell[1] - goal[1])
            return max(dx, dy) + 0.414 * min(dx, dy)

        if not ok(goal):
            return None
        cost = {start: 0.0}
        came = {}
        queue = [(estimate(start), start)]
        while queue:
            _, cell = heapq.heappop(queue)
            if cell == goal:
                path = []
                while cell != start:
                    path.append(self.center(*cell))
                    cell = came[cell]
                return path[::-1]
            for di, dj in STEPS:
                nxt = (cell[0] + di, cell[1] + dj)
                if not ok(nxt):
                    continue
                # diagonal só se as duas laterais estão livres (não corta quinas)
                if di and dj and not (ok((cell[0] + di, cell[1])) and ok((cell[0], cell[1] + dj))):
                    continue
                new = cost[cell] + (1.414 if di and dj else 1.0)
                if new < cost.get(nxt, float("inf")):
                    cost[nxt] = new
                    came[nxt] = cell
                    heapq.heappush(queue, (new + estimate(nxt), nxt))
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
