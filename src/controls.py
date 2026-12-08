from typing import Optional

import glfw

from src.cameras import CameraType
from src.cameras.isometric import IsometricRotationDirection
from src.events import (
    ChangeModeRequest,
    CloseApplication,
    MoveCamera,
    MoveSelectedObject,
    GrabObject,
    InteractWithSelectedObject,
    ReleaseObject,
    RemoveSelectedObject,
    RotateSelectedObject,
    RotateCamera,
    RotateIsometricCamera,
    SelectNextObject,
    SpawObject,
    ToggleNight,
    UpdateZoomLevel,
)
from src.objects.components import Block
from src.objects.components.shapes2d.square import Square
from src.renderer import Renderer
from src.state import GameMode, State


class Controls:
    def __init__(self, state: State, renderer: Renderer) -> None:
        self.renderer = renderer
        self.state = state
        self.zoom_speed = 0.10
        self.move_speed = 0.02
        self.last_x: Optional[float] = None
        self.last_y: Optional[float] = None

    def pressed(self, key: int) -> bool:
        return glfw.get_key(self.state.window.inner, key) == glfw.PRESS

    def set_input_handler(self) -> None:
        def key_callback(
            window, key: int, scancode: int, action: int, mods: int
        ) -> None:
            if action != glfw.PRESS:
                return

            if key == glfw.KEY_M:
                self.renderer.togle_render_mode()
            if key == glfw.KEY_ESCAPE:
                self.state.handle_event(CloseApplication())
            if key == glfw.KEY_C:
                self.state.handle_event(ChangeModeRequest())
                self.renderer.sidebar.dragging = None
                self.last_x = self.last_y = None
            if key == glfw.KEY_TAB:
                self.state.handle_event(SelectNextObject())
            if key == glfw.KEY_BACKSPACE:
                self.state.handle_event(RemoveSelectedObject())
            if key == glfw.KEY_N:
                self.state.handle_event(ToggleNight())
            if key == glfw.KEY_SPACE:
                self.state.handle_event(InteractWithSelectedObject())
            if key == glfw.KEY_R:
                self.state.handle_event(RotateSelectedObject())
            if key == glfw.KEY_ENTER:
                self.state.handle_event(SpawObject(object=Square()))
            if (
                self.state.camera_mode is CameraType.Isometric
                and mods & glfw.MOD_SHIFT
                and key in (glfw.KEY_Q, glfw.KEY_E)
            ):
                direction = (
                    IsometricRotationDirection.Left
                    if key == glfw.KEY_Q
                    else IsometricRotationDirection.Right
                )
                self.state.handle_event(RotateIsometricCamera(direction=direction))

        def scroll_callback(window, xoffset, yoffset):
            sidebar = self.renderer.sidebar
            if (
                self.state.mode is GameMode.BUILD
                and glfw.get_cursor_pos(window)[0] < sidebar.width
            ):
                sidebar.scroll_by(-yoffset * 40, self.state.window.height)
                return

            # como o teclado está lendo no modo de leitura de "escuta"
            # e o mouse está lendo no modo de callback, mouses sem rodas livres
            # tendem a mandar menos comandos sequenciais, fazendo o zoom
            # parecer mais lento no scroll do mouse.
            #
            # essa variávle calibra isso
            mouse_zoom_tick_bonus = 2
            if yoffset > 0:
                self.state.handle_event(
                    UpdateZoomLevel(amount=-self.zoom_speed * mouse_zoom_tick_bonus)
                )
            else:
                self.state.handle_event(
                    UpdateZoomLevel(amount=self.zoom_speed * mouse_zoom_tick_bonus)
                )

        def mouse_callback(window, xpos: float, ypos: float) -> None:
            if self.state.camera_mode == CameraType.Perspective:
                if self.last_x is None or self.last_y is None:
                    # 1º movimento só marca a posição, evita o "pulo" da câmera
                    self.last_x, self.last_y = xpos, ypos
                    return
                dx = xpos - self.last_x
                dy = self.last_y - ypos  # invertido: y da tela cresce pra baixo
                self.last_x, self.last_y = xpos, ypos
                self.state.handle_event(RotateCamera(dx=dx, dy=dy))
            if self.state.mode is GameMode.BUILD:
                self.state.update_cursor(xpos, ypos)

        def mouse_button_callback(window, button: int, action: int, mods: int) -> None:
            if button != glfw.MOUSE_BUTTON_LEFT:
                return
            xpos, ypos = glfw.get_cursor_pos(window)
            sidebar = self.renderer.sidebar
            if action == glfw.RELEASE and sidebar.dragging is not None:
                item, sidebar.dragging = sidebar.dragging, None
                if (
                    self.state.mode is GameMode.BUILD
                    and sidebar.width <= xpos < self.state.window.width
                    and 0 <= ypos < self.state.window.height
                ):
                    self.state.update_cursor(xpos, ypos)
                    obj = item.create()
                    position = self.state.cursor.transform.position
                    y = obj.height / 2 if isinstance(obj, Block) else 0
                    obj.move_to(position.x, y, position.z)
                    self.state.handle_event(SpawObject(object=obj))
            elif action == glfw.RELEASE:
                self.state.handle_event(ReleaseObject())
            elif action == glfw.PRESS and self.state.mode is GameMode.BUILD:
                if sidebar.select_tab(xpos, ypos):
                    return
                sidebar.dragging = sidebar.item_at(xpos, ypos)
                if sidebar.dragging is None and xpos >= sidebar.width:
                    self.state.handle_event(GrabObject())

        glfw.set_key_callback(self.state.window.inner, key_callback)
        glfw.set_cursor_pos_callback(self.state.window.inner, mouse_callback)
        glfw.set_mouse_button_callback(self.state.window.inner, mouse_button_callback)
        glfw.set_scroll_callback(self.state.window.inner, scroll_callback)
        xpos, ypos = glfw.get_cursor_pos(self.state.window.inner)
        self.state.update_cursor(xpos, ypos)

    def handle_dynamic_user_input(self, dt: float) -> None:
        glfw.poll_events()

        self.handle_player_move(dt)
        self.handle_window_resize()
        self.handle_isometric_camera_zoom()
        self.handle_object_manual_move()

    def handle_object_manual_move(self):

        dx = (
            self.pressed(glfw.KEY_RIGHT) - self.pressed(glfw.KEY_LEFT)
        ) * self.move_speed
        dy = (self.pressed(glfw.KEY_UP) - self.pressed(glfw.KEY_DOWN)) * self.move_speed
        if dx or dy:
            self.state.handle_event(MoveSelectedObject(dx=dx, dy=dy))

    def handle_isometric_camera_zoom(self):
        if self.pressed(glfw.KEY_EQUAL):
            self.state.handle_event(UpdateZoomLevel(amount=-self.zoom_speed))
        if self.pressed(glfw.KEY_MINUS):
            self.state.handle_event(UpdateZoomLevel(amount=self.zoom_speed))

    def handle_player_move(self, dt: float = 0):
        forward = self.pressed(glfw.KEY_W) - self.pressed(glfw.KEY_S)
        strafe = self.pressed(glfw.KEY_D) - self.pressed(glfw.KEY_A)
        if forward or strafe:
            self.state.handle_event(MoveCamera(forward=forward, strafe=strafe, dt=dt))

    def handle_window_resize(self):
        self.state.window.width, self.state.window.height = glfw.get_window_size(
            self.state.window.inner
        )
