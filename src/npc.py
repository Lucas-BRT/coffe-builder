import random
from dataclasses import dataclass, field
from enum import Enum, auto
from math import atan2, degrees, hypot, sin
from typing import List, Optional, Set, Tuple

from pyglm import glm

from src import audio
from src.grid import Grid, find
from src.objects import Color, Entity, Group, Transform
from src.objects.cafe_chair import CafeChair
from src.objects.chair import Chair
from src.objects.counter import Counter
from src.objects.door import Door
from src.objects.L_counter import LCounter
from src.objects.person import Person
from src.objects.stool import Stool

SPEED = 0.9  # metros por segundo
MAX_CUSTOMERS = 10
DAY_INTERVAL = (6.0, 10.0)
NIGHT_INTERVAL = (14.0, 20.0)
ORDER_TIME = (3.0, 5.0)
SEATED_TIME = (15.0, 25.0)
SWAY_DEGREES = 5.0

SKIN_COLORS = [
    Color(0.95, 0.78, 0.65, 1),
    Color(0.85, 0.65, 0.5, 1),
    Color(0.65, 0.46, 0.34, 1),
    Color(0.45, 0.31, 0.23, 1),
]
SHIRT_COLORS = [
    Color(0.85, 0.55, 0.52, 1),
    Color(0.45, 0.58, 0.72, 1),
    Color(0.88, 0.74, 0.42, 1),
    Color(0.55, 0.68, 0.52, 1),
    Color(0.32, 0.52, 0.5, 1),
    Color(0.93, 0.87, 0.76, 1),
]
PANTS_COLORS = [
    Color(0.38, 0.47, 0.6, 1),
    Color(0.42, 0.26, 0.16, 1),
    Color(0.45, 0.45, 0.42, 1),
    Color(0.7, 0.62, 0.48, 1),
]
HAIR_COLORS = [
    Color(0.15, 0.1, 0.08, 1),
    Color(0.32, 0.2, 0.13, 1),
    Color(0.6, 0.4, 0.2, 1),
    Color(0.85, 0.7, 0.4, 1),
    Color(0.6, 0.6, 0.6, 1),
]

Point = Tuple[float, float]


class CustomerState(Enum):
    ENTERING = auto()
    TO_COUNTER = auto()
    ORDERING = auto()
    TO_SEAT = auto()
    SEATED = auto()
    LEAVING = auto()


@dataclass
class Customer(Group):
    state: CustomerState = CustomerState.ENTERING
    path: List[Point] = field(default_factory=list)
    wait: float = 0.0
    phase: float = 0.0
    seat: Optional[Entity] = None
    seat_matrix: Optional[glm.mat4x4] = None
    stand: Point = (0.0, 0.0)  # onde ficou em pé antes de sentar

    parts: List[Entity] = field(init=False)

    def __post_init__(self) -> None:
        self.selectable = False
        self.pivot = Person(
            shirt_color=random.choice(SHIRT_COLORS),
            pants_color=random.choice(PANTS_COLORS),
            hair_color=random.choice(HAIR_COLORS),
            skin_color=random.choice(SKIN_COLORS),
        )
        self.parts = [self.pivot]

    def walk(self, dt: float) -> None:
        """Anda pelo caminho em velocidade constante, virado para onde vai"""
        step = SPEED * dt
        position = self.transform.position
        while self.path and step > 0:
            dx, dz = self.path[0][0] - position.x, self.path[0][1] - position.z
            distance = hypot(dx, dz)
            if distance > 1e-6:
                self.rotate_to(0, degrees(atan2(dx, dz)), 0)
            if distance <= step:
                self.move_to(self.path[0][0], 0, self.path[0][1])
                self.path.pop(0)
                step -= distance
            else:
                self.move_by(dx / distance * step, 0, dz / distance * step)
                step = 0
        if self.path:
            self.phase += dt * 9
            self.pivot.rotate_to(0, 0, sin(self.phase) * SWAY_DEGREES)
        else:
            self.pivot.rotate_to(0, 0, 0)


@dataclass
class Crowd:
    """Os clientes da cafeteria e o spawner na porta"""

    customers: List[Customer] = field(default_factory=list)
    taken: Set[int] = field(default_factory=set)  # assentos reservados
    timer: float = 1.0

    def clear(self) -> None:
        self.customers.clear()
        self.taken.clear()
        self.timer = 1.0

    def update(
        self, dt: float, objects: List[Entity], grid: Grid, night: bool, open_shop: bool
    ) -> None:
        dt = min(dt, 0.1)
        self.timer -= dt
        if open_shop and self.timer <= 0 and len(self.customers) < MAX_CUSTOMERS:
            self._spawn(objects, grid)
            self.timer = random.uniform(*(NIGHT_INTERVAL if night else DAY_INTERVAL))
        for customer in list(self.customers):
            self._step(customer, dt, objects, grid)

    def _spawn(self, objects: List[Entity], grid: Grid) -> None:
        doors = [o for o in objects if isinstance(o, Door)]
        if not doors:
            return
        x, z = grid.door_outside(random.choice(doors))
        # um passo para dentro, na direção do centro da sala
        inside = (x - 0.5 * _sign(x), z) if abs(x) > abs(z) else (x, z - 0.5 * _sign(z))
        path = grid.path((x, z), inside)
        if path is None:
            return
        customer = Customer(transform=Transform.at(x, 0, z))
        customer.path = path
        self.customers.append(customer)
        audio.play("sino")

    def _step(self, c: Customer, dt: float, objects: List[Entity], grid: Grid) -> None:
        if c.state is CustomerState.SEATED or c.state is CustomerState.ORDERING:
            c.wait -= dt
            if c.wait <= 0:
                self._next(c, objects, grid)
            return
        c.walk(dt)
        if not c.path:
            self._next(c, objects, grid)

    def _next(self, c: Customer, objects: List[Entity], grid: Grid) -> None:
        """Troca de estado: é aqui que o caminho é calculado"""
        here = (c.transform.position.x, c.transform.position.z)
        if c.state is CustomerState.ENTERING:
            counters = list(find(objects, (Counter, LCounter)))
            cells = list(grid.around(counters))
            random.shuffle(cells)
            if not self._go(c, grid, here, cells, CustomerState.TO_COUNTER):
                self._leave(c, objects, grid, here)
        elif c.state is CustomerState.TO_COUNTER:
            c.state = CustomerState.ORDERING
            c.wait = random.uniform(*ORDER_TIME)
        elif c.state is CustomerState.ORDERING:
            self._pick_seat(c, objects, grid, here)
        elif c.state is CustomerState.TO_SEAT:
            self._sit(c)
        elif c.state is CustomerState.SEATED:
            self._stand_up(c)
            self._leave(c, objects, grid)
        else:
            self.customers.remove(c)

    def _go(self, c: Customer, grid: Grid, here: Point, cells, state: CustomerState) -> bool:
        for cell in cells:
            target = grid.center(*cell)
            path = grid.path(here, target)
            if path is not None:
                c.state, c.path, c.stand = state, path, target
                return True
        return False

    def _leave(self, c: Customer, objects: List[Entity], grid: Grid, here: Optional[Point] = None) -> None:
        here = here or (c.transform.position.x, c.transform.position.z)
        doors = [o for o in objects if isinstance(o, Door)]
        c.state = CustomerState.LEAVING
        c.path = (grid.path(here, grid.door_outside(doors[0])) if doors else None) or []

    def _pick_seat(self, c: Customer, objects: List[Entity], grid: Grid, here: Point) -> None:
        seats = [
            (seat, parent)
            for seat, parent in find(objects, (Chair, CafeChair, Stool))
            if id(seat) not in self.taken
        ]
        random.shuffle(seats)
        for seat, parent in seats:
            world = seat.world_matrix(parent)
            spot = (world[3][0], world[3][2])
            cells = sorted(
                grid.around([(seat, parent)]),
                key=lambda cell: hypot(grid.center(*cell)[0] - spot[0], grid.center(*cell)[1] - spot[1]),
            )
            if self._go(c, grid, here, cells[:3], CustomerState.TO_SEAT):
                self.taken.add(id(seat))
                c.seat = seat
                c.seat_matrix = world
                return
        # sem assento livre: pediu e vai embora
        self._leave(c, objects, grid, here)

    def _sit(self, c: Customer) -> None:
        world, seat = c.seat_matrix, c.seat
        yaw = degrees(glm.atan(-world[0][2], world[0][0]))
        # um pouco à frente do centro do assento para o corpo não entrar no encosto
        seated = world * glm.vec4(0, seat.seat_height, 0.06, 1)
        c.transform = Transform(
            position=glm.vec3(seated),
            rotation=glm.dvec3(0, yaw, 0),
        )
        c.pivot.set_seated(True)
        audio.play("xicara")
        c.state = CustomerState.SEATED
        c.wait = random.uniform(*SEATED_TIME)

    def _stand_up(self, c: Customer) -> None:
        self.taken.discard(id(c.seat))
        c.seat = None
        c.pivot.set_seated(False)
        c.transform = Transform.at(c.stand[0], 0, c.stand[1])


def _sign(value: float) -> float:
    return 1.0 if value > 0 else -1.0
