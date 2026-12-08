from __future__ import annotations

from enum import Enum
from functools import singledispatchmethod
from math import floor
from typing import List, Optional, Tuple, Union

import glfw
from OpenGL.GL import *
from pyglm import glm

from src import audio
from src.cameras import CameraType
from src.cameras.isometric import IsometricCamera, IsometricRotationDirection
from src.cameras.perspective import PerspectiveCamera
from src.config import Config
from src.events import (
    ChangeModeRequest,
    CloseApplication,
    Event,
    MoveCamera,
    MoveSelectedObject,
    GrabObject,
    InteractWithSelectedObject,
    ReleaseObject,
    RemoveSelectedObject,
    RotateCamera,
    RotateIsometricCamera,
    RotateSelectedObject,
    SelectNextObject,
    SpawObject,
    ToggleNight,
    ToggleTimeFreeze,
    UpdateZoomLevel,
)
from src.grid import Grid
from src.npc import MAX_CUSTOMERS, Crowd
from src.objects import Color, Entity, Group, Transform
from src.objects.components import Block
from src.objects.cursor import CURSOR_GRID_STEP, Cursor
from src.objects.door import Door
from src.objects.window import SILL_HEIGHT, Window as WallWindow
from src.scenes import Scene
from src.scenes.coffee_shop import ROOM_SIZE, WALL_HEIGHT, CoffeeShopScene, Wall
from src.sidebar import Sidebar
from src.texture import Texture
from src.window import Window

AnyCamera = Union[IsometricCamera, PerspectiveCamera]


class GameMode(Enum):
    # o valor é o nome mostrado no HUD
    BUILD = "CONSTRUCAO"
    SIMULATION = "SIMULACAO"
    VIEW = "VISUALIZACAO"

    def next(self) -> GameMode:
        modes = list(GameMode)
        return modes[(modes.index(self) + 1) % len(modes)]


CURSOR_COLOR = Color(0, 0.5, 0, 0.5)
CURSOR_HOVER_COLOR = Color(1, 0.8, 0, 0.6)
HOVER_COLOR = Color(1, 0.85, 0.1, 0.3)
SELECTED_COLOR = Color(0.1, 0.9, 0.3, 0.35)
PLAYER_RADIUS = 0.2
HIGHLIGHT_PADDING = 0.03
HIGHLIGHT_HEIGHT = 0.04
GRAB_SNAP_FINE = 0.1  # passo do arrasto com shift, em unidades do mundo


class State:
    def __init__(self, config: Config, window: Window) -> None:
        self.window: Window = window
        self.scene: Scene
        self.config = config
        self.isometric_camera = IsometricCamera()
        self.perspective_camera = PerspectiveCamera()
        self.camera: AnyCamera = self.isometric_camera  # começa na isométrica
        self.cursor = Cursor()
        self.mode = GameMode.BUILD
        self.message = ""
        self.message_until = 0.0
        self.grid = Grid()
        self.grid_dirty = True
        self.checklist: List[Tuple[bool, str]] = []
        self.crowd = Crowd()
        self.selected = 0
        # objeto sob o mouse, objeto escolhido e objeto sendo arrastado
        self.hovered: Optional[Entity] = None
        self.selected_entity: Optional[Entity] = None
        self.grabbed: Optional[Entity] = None
        self.drop_surface = None
        self.fine = False  # shift segurado: precisão e acesso às peças dos grupos
        self.grab_snap = CURSOR_GRID_STEP
        self.grab_plane = 0.0
        self.grab_base_offset = 0.0
        self.grab_anchor = (glm.vec2(), glm.vec2())
        self.hover_box = self._highlight_box(HOVER_COLOR)
        self.select_box = self._highlight_box(SELECTED_COLOR)

    @staticmethod
    def _highlight_box(color: Color) -> Block:
        return Block(color=color, emissive=True, self_shadow_enabled=False)

    def show_message(self, text: str, seconds: float = 4.0) -> None:
        self.message = text
        self.message_until = glfw.get_time() + seconds

    def layout_grid(self) -> Grid:
        """Grade de ocupação, refeita só se o layout mudou desde a última vez"""
        if self.grid_dirty:
            self.scene.cut_walls()
            self.grid.rebuild(self.scene.objects)
            self.checklist = self.grid.checklist(self.scene.objects)
            self.grid_dirty = False
        return self.grid

    def hud_lines(self) -> List[str]:
        lines = [self.mode.value]
        self.layout_grid()
        ready = all(ok for ok, _ in self.checklist)
        if self.mode is GameMode.BUILD and ready:
            lines.append("CAFETERIA PRONTA")
        elif self.mode is GameMode.BUILD:
            lines.append("PARA ABRIR A CAFETERIA")
            lines += [text for _, text in self.checklist]
        elif not ready:
            lines.append("CAFETERIA FECHADA")
        if self.scene.time_frozen:
            lines.append("HORA PAUSADA")
        if self.message and glfw.get_time() < self.message_until:
            lines.append(self.message)
        return lines

    @property
    def camera_mode(self) -> CameraType:
        return self.camera.type

    def selected_object(self) -> Optional[Entity]:
        objects = self.scene.objects
        if not objects:
            return None
        return objects[self.selected % len(objects)]

    def update_cursor(self, x: float, y: float) -> None:
        window = self.window
        world = self.isometric_camera.mouse_to_world(
            x,
            y,
            window.width,
            window.height,
            window.framebuffer_width / max(window.framebuffer_height, 1),
        )
        x = (floor(world.x / CURSOR_GRID_STEP) + 0.5) * CURSOR_GRID_STEP
        z = (floor(world.z / CURSOR_GRID_STEP) + 0.5) * CURSOR_GRID_STEP
        self.cursor.move_to(x, 0, z)

    def _walk(self, entities=None, parent=None, matrix=None, skip=None, nested=True):
        """
        Tudo que pode ser pego, como (entity, grupo pai, matriz do pai): os objetos
        soltos na cena e os Groups dentro de Groups (cafeteira no balcão, cadeira
        da mesa...). Peças primitivas (Blocks de dentro de um Group) ficam de fora.
        Com nested=False só os objetos soltos na cena: cada Group conta como um item.
        """
        for entity in self.scene.objects if entities is None else entities:
            if entity is skip or id(entity) in self.scene.hidden:
                continue
            yield entity, parent, matrix
            if nested and isinstance(entity, Group):
                yield from self._walk(
                    [part for part in entity.parts if isinstance(part, Group)],
                    entity,
                    entity.world_matrix(matrix),
                    skip,
                )

    def _locate(self, entity: Entity):
        for found, parent, matrix in self._walk():
            if found is entity:
                return parent, matrix
        return None

    def _ray(self, x: float, y: float):
        window = self.window
        return self.isometric_camera.mouse_ray(
            x,
            y,
            window.width,
            window.height,
            window.framebuffer_width / max(window.framebuffer_height, 1),
        )

    @staticmethod
    def _ground(ray, plane_y: float) -> glm.vec3:
        origin, direction = ray
        return origin + direction * ((plane_y - origin.y) / direction.y)

    @staticmethod
    def _footprint_contains(low: glm.vec3, high: glm.vec3, point: glm.vec3) -> bool:
        return low.x <= point.x <= high.x and low.z <= point.z <= high.z

    @staticmethod
    def _ray_hits_box(ray, low: glm.vec3, high: glm.vec3) -> bool:
        origin, direction = ray
        near, far = float("-inf"), float("inf")
        for i in range(3):
            if abs(direction[i]) < 1e-8:
                if not low[i] <= origin[i] <= high[i]:
                    return False
                continue
            t0, t1 = sorted(
                ((low[i] - origin[i]) / direction[i], (high[i] - origin[i]) / direction[i])
            )
            near, far = max(near, t0), min(far, t1)
        return near <= far

    def _room_hit(self, ray, with_floor: bool = False):
        """(t, parede visível ou piso, ponto) mais perto da câmera sob o raio"""
        origin, direction = ray
        half = ROOM_SIZE / 2
        hits = []
        for wall in self.scene.walls:
            facing = glm.dot(wall.side, direction)
            if facing >= 0:  # parede escondida
                continue
            t = (-half - glm.dot(wall.side, origin)) / facing
            point = origin + direction * t
            along = point.x if wall.side.z else point.z
            if abs(along) <= half and 0 <= point.y <= WALL_HEIGHT:
                hits.append((t, wall, point))
        if with_floor and direction.y < 0:
            t = -origin.y / direction.y
            point = origin + direction * t
            if abs(point.x) <= half and abs(point.z) <= half:
                hits.append((t, self.scene.floor, point))
        return min(hits, key=lambda hit: hit[0], default=None)

    def _mount_to_wall(self, obj: Entity, wall: Wall, point: glm.vec3) -> None:
        """Cola o objeto na face interna da parede, inteiro entre piso, teto e cantos"""
        side = wall.side
        obj.rotate_to(0, glm.degrees(glm.atan(side.x, side.z)), 0)
        obj.move_to(point.x, point.y, point.z)
        low, high = obj.bounds()
        half = ROOM_SIZE / 2
        axis = 0 if side.z else 2
        shift = glm.vec3()
        if isinstance(obj, Door):
            shift.y = -low.y  # sempre apoiada no chão
        elif isinstance(obj, WallWindow):
            shift.y = SILL_HEIGHT - obj.get_y()
        else:
            shift.y = -low.y if low.y < 0 else min(WALL_HEIGHT - high.y, 0)
        shift[axis] = -half - low[axis] if low[axis] < -half else min(half - high[axis], 0)
        obj.move_by(shift.x, shift.y, shift.z)

    def apply_coating(self, x: float, y: float, coating: Tuple[Optional[str], Color]) -> None:
        """Textura/cor só na parede visível ou no piso sob o mouse"""
        hit = self._room_hit(self._ray(x, y), with_floor=True)
        if hit is None:
            return
        block = hit[1]
        name, block.color = coating
        if name is None:
            block.texture = None
        else:
            block.apply_texture(Texture.load(name), block.uv_tile or 1.5)
        self.scene.cut_walls()
        audio.play("revestir")

    def spawn_at(self, obj: Entity, x: float, y: float) -> None:
        """Cria o objeto sob o mouse, respeitando o mount"""
        ray = self._ray(x, y)
        surface = None
        if obj.mount == "wall":
            hit = self._room_hit(ray)
            if hit is None:
                return
            self._mount_to_wall(obj, hit[1], hit[2])
        else:
            if obj.mount == "surface":
                surface = self._surface_under(ray, obj)
            plane = WALL_HEIGHT if obj.mount == "ceiling" else surface[1] if surface else 0.0
            point = self._ground(ray, plane)
            half = ROOM_SIZE / 2
            px, pz = (
                max(-half, min(half, (floor(c / CURSOR_GRID_STEP) + 0.5) * CURSOR_GRID_STEP))
                for c in (point.x, point.z)
            )
            lift = obj.height / 2 if isinstance(obj, Block) and obj.mount != "ceiling" else 0
            obj.move_to(px, plane + lift, pz)
        self.handle_event(SpawObject(object=obj))
        if surface:
            self._attach(obj, surface)

    def _attach(self, obj: Entity, surface) -> None:
        """Faz o prop passar a fazer parte da superfície onde foi solto"""
        parent, _, matrix = surface
        local = glm.inverse(parent.world_matrix(matrix)) * obj.model
        self.scene.objects.remove(obj)
        obj.transform = Transform(
            position=glm.vec3(local[3]),
            rotation=glm.dvec3(0, self._yaw(local), 0),
            scale=obj.transform.scale,
        )
        parent.parts.append(obj)

    def pick(self, x: float, y: float) -> Optional[Entity]:
        """
        Objeto selecionável cujo "pé" (a pegada no plano em que ele está apoiado)
        está sob o cursor. Se várias pegadas se sobrepõem, vence a menor.
        Sem shift pega o grupo inteiro; com shift, também as peças de dentro.
        """
        ray = self._ray(x, y)
        best, best_area = None, float("inf")
        for entity, _, matrix in self._walk(nested=self.fine):
            if not entity.selectable:
                continue
            low, high = entity.bounds(matrix)
            if entity.mount in ("wall", "ceiling"):
                # a pegada no chão é fina demais: testa o raio contra a caixa
                inside = self._ray_hits_box(ray, low, high)
            else:
                inside = self._footprint_contains(low, high, self._ground(ray, low.y))
            if inside:
                area = (high.x - low.x) * (high.z - low.z)
                if area < best_area:
                    best, best_area = entity, area
        return best

    def _surface_under(self, ray, grabbed: Entity):
        """(superfície, topo, matriz do pai) sob o cursor, se for um prop"""
        if not grabbed.prop:
            return None
        best, best_area = None, float("inf")
        for entity, _, matrix in self._walk(skip=grabbed):
            if not entity.surface:
                continue
            low, high = entity.bounds(matrix)
            if self._footprint_contains(low, high, self._ground(ray, high.y)):
                area = (high.x - low.x) * (high.z - low.z)
                if area < best_area:
                    best, best_area = (entity, high.y, matrix), area
        return best

    @staticmethod
    def _yaw(matrix: glm.mat4x4) -> float:
        return glm.degrees(glm.atan(-matrix[0][2], matrix[0][0]))

    def _drag(self, x: float, y: float) -> None:
        grabbed = self.grabbed
        assert grabbed is not None
        ray = self._ray(x, y)
        if grabbed.mount == "wall":
            hit = self._room_hit(ray)
            if hit is not None:
                self._mount_to_wall(grabbed, hit[1], hit[2])
            return
        self.drop_surface = self._surface_under(ray, grabbed)
        plane = self.drop_surface[1] if self.drop_surface else 0.0
        if grabbed.mount == "ceiling":
            plane = WALL_HEIGHT
        point = self._ground(ray, plane)
        mouse = glm.vec2(point.x, point.z)
        here = glm.vec2(grabbed.get_x(), grabbed.transform.position.z)
        if plane != self.grab_plane:
            # mudou de plano (chão <-> topo do balcão): reancora para não pular
            self.grab_plane = plane
            self.grab_anchor = (mouse, here)
        anchor_mouse, anchor_object = self.grab_anchor
        delta = (mouse - anchor_mouse) / self.grab_snap
        target = anchor_object + glm.vec2(round(delta.x), round(delta.y)) * self.grab_snap
        if grabbed.mount == "ceiling":
            half = ROOM_SIZE / 2
            target = glm.clamp(target, glm.vec2(-half), glm.vec2(half))
        grabbed.move_to(target.x, plane + self.grab_base_offset, target.y)

    def highlights(self) -> List[Block]:
        """Placas translúcidas no chão sob o objeto selecionado e o sob o mouse"""
        boxes = []
        for box, entity in (
            (self.select_box, self.selected_entity),
            (
                self.hover_box,
                self.hovered if self.hovered is not self.selected_entity else None,
            ),
        ):
            located = self._locate(entity) if entity is not None else None
            if located is None:
                continue
            low, high = entity.bounds(located[1])
            box.move_to(
                (low.x + high.x) / 2, low.y + HIGHLIGHT_HEIGHT / 2, (low.z + high.z) / 2
            )
            box.scale_to(
                high.x - low.x + 2 * HIGHLIGHT_PADDING,
                HIGHLIGHT_HEIGHT,
                high.z - low.z + 2 * HIGHLIGHT_PADDING,
            )
            boxes.append(box)
        return boxes

    def update(self, dt: float = 0.0) -> None:
        follow = getattr(self.scene, "follow_camera", None)
        if follow is not None:
            if isinstance(self.camera, PerspectiveCamera):
                follow(self.camera.position.x, self.camera.position.z)
            else:
                window = self.window
                center = self.isometric_camera.mouse_to_world(
                    window.width / 2,
                    window.height / 2,
                    window.width,
                    window.height,
                    window.framebuffer_width / max(window.framebuffer_height, 1),
                )
                follow(center.x, center.z)
        audio.update(dt, self.mode is GameMode.BUILD, len(self.crowd.customers), MAX_CUSTOMERS)
        self.isometric_camera.update_rotation(dt)
        if self.mode is not GameMode.BUILD:
            self.scene.update(dt)
            grid = self.layout_grid()
            self.crowd.update(
                dt,
                self.scene.objects,
                grid,
                self.scene.is_night,
                all(ok for ok, _ in self.checklist),
            )
        update_visibility = getattr(self.scene, "update_visibility", None)
        if update_visibility is not None:
            direction = None
            if self.mode is not GameMode.SIMULATION:
                inverse = glm.inverse(self.isometric_camera.view_matrix())
                direction = glm.vec3(inverse * glm.vec4(0, 0, -1, 0))
            update_visibility(direction)
        if self.mode is GameMode.BUILD:
            x, y = glfw.get_cursor_pos(self.window.inner)
            self.update_cursor(x, y)
            self.fine = any(
                glfw.get_key(self.window.inner, key) == glfw.PRESS
                for key in (glfw.KEY_LEFT_SHIFT, glfw.KEY_RIGHT_SHIFT)
            )
            if self.grabbed is not None:
                self._drag(x, y)
            on_sidebar = x < Sidebar.width
            self.hovered = (
                self.grabbed
                if self.grabbed is not None
                else None if on_sidebar else self.pick(x, y)
            )
            self.cursor.parts[0].color = (
                CURSOR_HOVER_COLOR if self.hovered else CURSOR_COLOR
            )

    @singledispatchmethod
    def handle_event(
        self,
        event: Event,
    ) -> None:

        print("event not handled: ", event)

    @handle_event.register
    def _(self, event: CloseApplication) -> None:
        self.window.close()

    @handle_event.register
    def _(self, event: SpawObject) -> None:
        if self.mode is not GameMode.BUILD:
            return
        self.grid_dirty = True
        self.scene.objects.append(event.object)
        self.selected_entity = event.object
        audio.play("colocar")
        print(f"spawed object {event.object}")

    @handle_event.register
    def _(self, event: RemoveSelectedObject) -> None:
        if self.mode is not GameMode.BUILD:
            return
        self.grid_dirty = True
        obj = self.selected_entity
        located = self._locate(obj) if obj is not None else None
        if located is None:
            return
        parent = located[0]
        (self.scene.objects if parent is None else parent.parts).remove(obj)
        self.selected_entity = self.grabbed = self.hovered = None
        audio.play("apagar")
        print(f"removed object: {obj}")

    @handle_event.register
    def _(self, event: GrabObject) -> None:
        if self.mode is not GameMode.BUILD:
            return
        self.grid_dirty = True
        obj = self.selected_entity = self.hovered
        self.grabbed = None
        located = self._locate(obj) if obj is not None else None
        if located is None:
            return
        parent, matrix = located
        low, _ = obj.bounds(matrix)
        plane = WALL_HEIGHT if obj.mount == "ceiling" else low.y
        if parent is not None:
            # tira do grupo e solta na cena, mantendo posição e giro no mundo
            world = obj.world_matrix(matrix)
            parent.parts.remove(obj)
            obj.transform = Transform(
                position=glm.vec3(world[3]),
                rotation=glm.dvec3(0, self._yaw(world), 0),
                scale=obj.transform.scale,
            )
            self.scene.objects.append(obj)
        self.grabbed = obj
        self.grab_snap = GRAB_SNAP_FINE if self.fine else CURSOR_GRID_STEP
        self.drop_surface = None
        self.grab_plane = plane
        self.grab_base_offset = obj.get_y() - plane
        x, y = glfw.get_cursor_pos(self.window.inner)
        point = self._ground(self._ray(x, y), plane)
        self.grab_anchor = (
            glm.vec2(point.x, point.z),
            glm.vec2(obj.get_x(), obj.transform.position.z),
        )

    @handle_event.register
    def _(self, event: ReleaseObject) -> None:
        obj, self.grabbed = self.grabbed, None
        self.grid_dirty = True
        if obj is not None:
            audio.play("colocar")
        surface, self.drop_surface = self.drop_surface, None
        if obj is None or surface is None:
            return
        self._attach(obj, surface)

    @handle_event.register
    def _(self, event: ToggleNight) -> None:
        toggle = getattr(self.scene, "toggle_night", None)
        if toggle is not None:
            toggle()

    @handle_event.register
    def _(self, event: ToggleTimeFreeze) -> None:
        self.scene.time_frozen = not self.scene.time_frozen

    @handle_event.register
    def _(self, event: InteractWithSelectedObject) -> None:
        toggle = getattr(self.selected_entity, "toggle", None)
        if toggle is not None:
            toggle()
            audio.play("interruptor")

    @handle_event.register
    def _(self, event: RotateSelectedObject) -> None:
        if self.mode is not GameMode.BUILD:
            return
        self.grid_dirty = True
        obj = self.selected_entity
        if obj is not None and obj.mount != "wall":
            rotation = obj.transform.rotation
            obj.rotate_to(rotation.x, (rotation.y + event.degrees) % 360, rotation.z)
            audio.play("girar")

    @handle_event.register
    def _(self, event: SelectNextObject) -> None:
        if self.mode is not GameMode.BUILD:
            return
        if self.scene.objects:
            self.selected = (self.selected + 1) % len(self.scene.objects)

    @handle_event.register
    def _(self, event: MoveSelectedObject) -> None:
        if self.mode is not GameMode.BUILD:
            return
        self.grid_dirty = True
        obj = self.selected_object()
        if obj is not None:
            obj.move_by(event.dx, event.dy, event.dz)

    @handle_event.register
    def _(self, event: ChangeModeRequest) -> None:
        self.mode = self.mode.next()
        self.message = ""
        self.grid_dirty = True
        if self.mode is GameMode.BUILD:
            self.crowd.clear()
        print(f"change mode to: {self.mode}")
        # sai da edição: solta o que estava no arrasto e limpa a seleção
        self.grabbed = self.hovered = self.selected_entity = self.drop_surface = None
        simulating = self.mode is GameMode.SIMULATION
        self.camera = self.perspective_camera if simulating else self.isometric_camera
        cursor_type = glfw.CURSOR_DISABLED if simulating else glfw.CURSOR_NORMAL
        glfw.set_input_mode(self.window.inner, glfw.CURSOR, cursor_type)

    @handle_event.register
    def _(self, event: MoveCamera) -> None:
        # as duas câmeras andam com WASD, cada uma do seu jeito
        camera = self.camera
        if not isinstance(camera, PerspectiveCamera):
            camera.move(event.forward, event.strafe, event.dt)
            return
        # testa um eixo por vez (X, depois Z) para deslizar nas paredes e móveis
        old = glm.vec3(camera.position)
        camera.move(event.forward, event.strafe, event.dt)
        new = glm.vec3(camera.position)
        grid = self.layout_grid()
        camera.position.x = new.x if grid.fits(new.x, old.z, PLAYER_RADIUS) else old.x
        camera.position.z = (
            new.z if grid.fits(camera.position.x, new.z, PLAYER_RADIUS) else old.z
        )

    @handle_event.register
    def _(self, event: RotateCamera) -> None:
        camera = self.camera
        if isinstance(camera, PerspectiveCamera):
            camera.rotate(event.dx, event.dy)

    @handle_event.register
    def _(self, event: RotateIsometricCamera) -> None:
        direction = 1 if event.direction is IsometricRotationDirection.Left else -1
        self.isometric_camera.rotate_quarter_turn(direction)

    @handle_event.register
    def _(self, event: UpdateZoomLevel) -> None:
        camera = self.camera
        if isinstance(camera, IsometricCamera):
            camera.set_zoom(camera.zoom_level + event.amount)

    def start(self) -> None:
        self.scene = CoffeeShopScene()
        self.isometric_camera.set_zoom(self.scene.iso_zoom)
        position = self.perspective_camera.position
        position.x, position.z = self.layout_grid().nearest_free(
            position.x, position.z, PLAYER_RADIUS
        )
        print(f"{len(self.scene.objects)} objetos na aplicação")
