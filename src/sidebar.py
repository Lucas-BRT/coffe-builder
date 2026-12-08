from __future__ import annotations

import math
from ctypes import c_void_p
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import glfw
import numpy as np
from OpenGL.GL import *
from pyglm import glm

from src.objects import COLORS, Color, Entity
from src.objects.armchair import Armchair
from src.objects.bookshelf import Bookshelf
from src.objects.cafe_chair import CafeChair
from src.objects.chair import Chair
from src.objects.coffee_machine import CoffeeMachine
from src.objects.coffee_table import CoffeeTable
from src.objects.components import Block
from src.objects.counter import Counter
from src.objects.cruet import Cruet
from src.objects.cup import Cup
from src.objects.display_fridge import DisplayFridge
from src.objects.door import Door
from src.objects.floor_lamp import FloorLamp
from src.objects.fridge import Fridge
from src.objects.grinder import Grinder
from src.objects.L_counter import LCounter
from src.objects.menu import Menu
from src.objects.napkin_holder import NapkinHolder
from src.objects.painting import Painting
from src.objects.pendant_lamp import PendantLamp
from src.objects.plant import Plant
from src.objects.round_table import RoundTable
from src.objects.sofa import Sofa
from src.objects.stool import Stool
from src.objects.table import Table
from src.objects.wall_clock import WallClock
from src.objects.wall_lamp import WallLamp
from src.texture import Texture

SHADERS_DIR = Path(__file__).resolve().parent.parent / "shaders"

CATEGORIES = (
    "MOBILIA",
    "EQUIPAMENTOS",
    "ILUMINACAO",
    "DECORACAO",
    "MESA",
    "REVESTIMENTOS",
    "ESTRUTURA",
)

TAB_ROWS = (
    ("MOBILIA", "EQUIPAMENTOS"),
    ("ILUMINACAO", "DECORACAO"),
    ("MESA", "REVESTIMENTOS"),
    ("ESTRUTURA",),
)

FONT = {
    "A": ("010", "101", "111", "101", "101"),
    "B": ("110", "101", "110", "101", "110"),
    "C": ("011", "100", "100", "100", "011"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "F": ("111", "100", "110", "100", "100"),
    "G": ("011", "100", "101", "101", "011"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "J": ("001", "001", "001", "101", "010"),
    "K": ("101", "101", "110", "101", "101"),
    "L": ("100", "100", "100", "100", "111"),
    "M": ("101", "111", "111", "101", "101"),
    "N": ("101", "111", "111", "111", "101"),
    "O": ("010", "101", "101", "101", "010"),
    "P": ("110", "101", "110", "100", "100"),
    "Q": ("010", "101", "101", "110", "011"),
    "R": ("110", "101", "110", "101", "101"),
    "S": ("011", "100", "010", "001", "110"),
    "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "W": ("101", "101", "111", "111", "101"),
    "X": ("101", "101", "010", "101", "101"),
    "Y": ("101", "101", "010", "010", "010"),
    "Z": ("111", "001", "010", "100", "111"),
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
    ":": ("000", "010", "000", "010", "000"),
    "-": ("000", "000", "111", "000", "000"),
    "+": ("000", "010", "111", "010", "000"),
    "=": ("000", "111", "000", "111", "000"),
    "/": ("001", "001", "010", "100", "100"),
    ".": ("000", "000", "000", "000", "010"),
    ",": ("000", "000", "000", "010", "100"),
    "(": ("010", "100", "100", "100", "010"),
    ")": ("010", "001", "001", "001", "010"),
    "[": ("110", "100", "100", "100", "110"),
    "]": ("011", "001", "001", "001", "011"),
    "%": ("101", "001", "010", "100", "101"),
    "!": ("010", "010", "010", "000", "010"),
    "?": ("111", "001", "011", "000", "010"),
}

Rgb = Tuple[float, float, float]
PreviewEntry = Tuple[Entity, glm.vec3, float, float]


def _rect(
    vertices: List[float], x: float, y: float, w: float, h: float, color: Rgb
) -> None:
    r, g, b = color
    for px, py in (
        (x, y),
        (x + w, y),
        (x + w, y + h),
        (x, y),
        (x + w, y + h),
        (x, y + h),
    ):
        vertices.extend((px, py, r, g, b))


def _text(
    vertices: List[float], value: str, x: float, y: float, scale: int, color: Rgb
) -> None:
    cursor_x = x
    for char in value.upper():
        glyph = FONT.get(char)
        if glyph:
            for row, bits in enumerate(glyph):
                for column, bit in enumerate(bits):
                    if bit == "1":
                        _rect(
                            vertices,
                            cursor_x + column * scale,
                            y + row * scale,
                            scale,
                            scale,
                            color,
                        )
        cursor_x += 4 * scale


def _text_width(value: str, scale: int) -> int:
    return max(0, (4 * len(value) - 1) * scale)


@dataclass(frozen=True)
class SidebarItem:
    name: str
    create: Optional[Callable[[], Entity]]
    color: Color
    category: str
    coating: Optional[Tuple[Optional[str], Color]] = None


class Sidebar:
    width = 180
    row_top = 98
    row_height = 54
    row_gap = 8
    footer = 44
    icon_size = 44

    def __init__(self) -> None:
        self.items = [
            SidebarItem("CHAIR", Chair, COLORS["LIGHT_BROWN"], "MOBILIA"),
            SidebarItem("CAFE CHAIR", CafeChair, COLORS["LIGHT_BROWN"], "MOBILIA"),
            SidebarItem("STOOL", Stool, COLORS["LIGHT_BROWN"], "MOBILIA"),
            SidebarItem("ARMCHAIR", Armchair, COLORS["ORANGE"], "MOBILIA"),
            SidebarItem("SOFA", Sofa, COLORS["ORANGE"], "MOBILIA"),
            SidebarItem("BOOKSHELF", Bookshelf, COLORS["BROWN"], "MOBILIA"),
            SidebarItem("TABLE", Table, COLORS["BROWN"], "MOBILIA"),
            SidebarItem("ROUND TBL", RoundTable, COLORS["BROWN"], "MOBILIA"),
            SidebarItem("COFFEE TBL", CoffeeTable, COLORS["BROWN"], "MOBILIA"),
            SidebarItem("COUNTER", Counter, COLORS["RED"], "MOBILIA"),
            SidebarItem("L COUNTER", LCounter, COLORS["RED"], "MOBILIA"),
            SidebarItem("ESPRESSO", CoffeeMachine, COLORS["DARK_GRAY"], "EQUIPAMENTOS"),
            SidebarItem("GRINDER", Grinder, COLORS["DARK_GRAY"], "EQUIPAMENTOS"),
            SidebarItem("DISP FRIDGE", DisplayFridge, COLORS["CYAN"], "EQUIPAMENTOS"),
            SidebarItem("FRIDGE", Fridge, COLORS["LIGHT_GRAY"], "EQUIPAMENTOS"),
            SidebarItem("LAMP", FloorLamp, COLORS["YELLOW"], "ILUMINACAO"),
            SidebarItem("PENDANT", PendantLamp, COLORS["YELLOW"], "ILUMINACAO"),
            SidebarItem("WALL LAMP", WallLamp, COLORS["YELLOW"], "ILUMINACAO"),
            SidebarItem("MENU", Menu, COLORS["GREEN"], "DECORACAO"),
            SidebarItem("PLANT", Plant, COLORS["GREEN"], "DECORACAO"),
            SidebarItem("PAINTING", Painting, COLORS["ORANGE"], "DECORACAO"),
            SidebarItem("CLOCK", WallClock, COLORS["CREAM"], "DECORACAO"),
            SidebarItem("CUP", Cup, COLORS["LIGHT_GRAY"], "MESA"),
            SidebarItem("NAPKINS", NapkinHolder, COLORS["WHITE"], "MESA"),
            SidebarItem("CRUET", Cruet, COLORS["YELLOW"], "MESA"),
            SidebarItem(
                "PAPEL PAREDE",
                None,
                Color(0.93, 0.86, 0.74, 1),
                "REVESTIMENTOS",
                ("papel_parede.png", Color(0.93, 0.86, 0.74, 1)),
            ),
            SidebarItem(
                "AZULEJO",
                None,
                Color(0.84, 0.92, 0.94, 1),
                "REVESTIMENTOS",
                ("azulejo.png", Color(0.84, 0.92, 0.94, 1)),
            ),
            SidebarItem(
                "PORCELANATO",
                None,
                Color(0.95, 0.93, 0.89, 1),
                "REVESTIMENTOS",
                ("porcelanato.png", Color(0.95, 0.93, 0.89, 1)),
            ),
            SidebarItem(
                "MADEIRA",
                None,
                COLORS["BROWN"],
                "REVESTIMENTOS",
                ("madeira.png", COLORS["WHITE"]),
            ),
            SidebarItem(
                "MADEIRA CLARA",
                None,
                Color(0.86, 0.71, 0.5, 1),
                "REVESTIMENTOS",
                ("madeira_clara.png", Color(0.86, 0.71, 0.5, 1)),
            ),
            SidebarItem(
                "TINTA CREME",
                None,
                Color(0.95, 0.9, 0.78, 1),
                "REVESTIMENTOS",
                ("reboco.png", Color(0.95, 0.9, 0.78, 1)),
            ),
            SidebarItem(
                "TINTA VERDE",
                None,
                Color(0.18, 0.62, 0.56, 1),
                "REVESTIMENTOS",
                ("reboco.png", Color(0.18, 0.62, 0.56, 1)),
            ),
            SidebarItem(
                "TINTA CORAL",
                None,
                Color(0.86, 0.42, 0.34, 1),
                "REVESTIMENTOS",
                ("reboco.png", Color(0.86, 0.42, 0.34, 1)),
            ),
            SidebarItem("DOOR", Door, COLORS["BROWN"], "ESTRUTURA"),
            SidebarItem("BLOCK", Block.cube, COLORS["BLUE"], "ESTRUTURA"),
        ]
        self.active_tab: str = CATEGORIES[0]
        self.scroll = 0.0
        self._last_height = 0
        self.dragging: Optional[SidebarItem] = None
        self._previews: Dict[SidebarItem, PreviewEntry] = {}
        self.shader = self._create_program("sidebar.vert", "sidebar.frag")
        self.viewport_uniform = glGetUniformLocation(self.shader, "viewport_size")
        self.vao = int(glGenVertexArrays(1))
        self.vbo = int(glGenBuffers(1))
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        stride = 5 * np.dtype(np.float32).itemsize
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, c_void_p(8))
        glEnableVertexAttribArray(1)
        glBindVertexArray(0)

    def _active_items(self) -> List[SidebarItem]:
        return [item for item in self.items if item.category == self.active_tab]

    def _tab_rects(self) -> List[Tuple[str, int, int, int, int]]:
        rects: List[Tuple[str, int, int, int, int]] = []
        margin = 6
        gap = 4
        tab_h = 18
        total_w = self.width - 2 * margin
        for row_idx, names in enumerate(TAB_ROWS):
            y = 8 + row_idx * (tab_h + 3)
            if len(names) == 1:
                rects.append((names[0], margin, y, total_w, tab_h))
            else:
                w0 = _text_width(names[0], 2)
                w1 = _text_width(names[1], 2)
                extra = total_w - gap - w0 - w1
                bw0 = w0 + extra // 2
                bw1 = total_w - gap - bw0
                rects.append((names[0], margin, y, bw0, tab_h))
                rects.append((names[1], margin + bw0 + gap, y, bw1, tab_h))
        return rects

    def select_tab(self, x: float, y: float) -> bool:
        if x < 0 or x >= self.width:
            return False
        for category, bx, by, bw, bh in self._tab_rects():
            if bx <= x < bx + bw and by <= y < by + bh:
                if category != self.active_tab:
                    self.active_tab = category
                    self.scroll = 0.0
                return True
        return False

    def scroll_by(self, amount: float, height: int) -> None:
        pitch = self.row_height + self.row_gap
        visible = height - self.row_top - self.footer
        max_scroll = max(0, len(self._active_items()) * pitch - visible)
        self.scroll = min(max(self.scroll + amount, 0.0), max_scroll)

    def item_at(self, x: float, y: float) -> Optional[SidebarItem]:
        if x < 0 or x >= self.width or y < self.row_top:
            return None
        if self._last_height and y >= self._last_height - self.footer:
            return None
        for index, item in enumerate(self._active_items()):
            top = self.row_top + index * (self.row_height + self.row_gap) - self.scroll
            if top <= y < top + self.row_height:
                return item
        return None

    def _preview_for(self, item: SidebarItem) -> Optional[PreviewEntry]:
        entry = self._previews.get(item)
        if entry is not None:
            return entry
        if item.create is not None:
            entity = item.create()
        elif item.coating is not None:
            tex_name, color = item.coating
            tex = Texture.load(tex_name) if tex_name else None
            entity = Block(
                width=0.6,
                height=0.6,
                depth=0.6,
                color=color,
                texture=tex,
                uv_tile=0.8,
            )
        else:
            return None

        low, high = entity.bounds()
        center = (low + high) * 0.5
        hx = (high.x - low.x) * 0.5
        hy = (high.y - low.y) * 0.5
        hz = (high.z - low.z) * 0.5
        elev = math.radians(24.0)
        r_xz = math.hypot(hx, hz)
        r_y = hy * math.cos(elev) + r_xz * math.sin(elev)
        extent = max(r_xz, r_y, 0.01) * 1.12
        r_sphere = max(math.sqrt(hx * hx + hy * hy + hz * hz), 0.01)
        entry = (entity, center, extent, r_sphere)
        self._previews[item] = entry
        return entry

    def _render_icons_3d(
        self,
        visible_rows: List[Tuple[SidebarItem, float]],
        width: int,
        height: int,
        renderer,
    ) -> None:
        if not visible_rows:
            return
        window = renderer.state.window
        scale_x = window.framebuffer_width / max(width, 1)
        scale_y = window.framebuffer_height / max(height, 1)

        prev_viewport = glGetIntegerv(GL_VIEWPORT)
        prev_scissor = glGetIntegerv(GL_SCISSOR_BOX)
        prev_scissor_test = bool(glIsEnabled(GL_SCISSOR_TEST))
        prev_depth_test = bool(glIsEnabled(GL_DEPTH_TEST))
        prev_program = int(glGetIntegerv(GL_CURRENT_PROGRAM))
        prev_grid = renderer.grid_visible

        glUseProgram(renderer.shader)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_SCISSOR_TEST)
        renderer.grid_visible = False
        glUniform1i(renderer.shadow_light_uniform_loc, -1)

        angle = 0.55 + float(glfw.get_time()) * 0.9
        elev = math.radians(24.0)
        sin_e, cos_e = math.sin(elev), math.cos(elev)
        icon_x = 13.0
        size = float(self.icon_size)
        band_top = float(self.row_top)
        band_bottom = float(height - self.footer)

        for item, top in visible_rows:
            entry = self._preview_for(item)
            if entry is None:
                continue
            icon_y = top + (self.row_height - size) * 0.5
            vis_y0 = max(icon_y, band_top)
            vis_y1 = min(icon_y + size, band_bottom)
            if vis_y1 <= vis_y0:
                continue

            vx = round(icon_x * scale_x)
            vy = round((height - (icon_y + size)) * scale_y)
            vw = max(1, round(size * scale_x))
            vh = max(1, round(size * scale_y))
            sy = round((height - vis_y1) * scale_y)
            sh = round((height - vis_y0) * scale_y) - sy
            if sh <= 0:
                continue

            glViewport(vx, vy, vw, vh)
            glScissor(vx, sy, vw, sh)
            glClear(GL_DEPTH_BUFFER_BIT)

            entity, center, extent, r_sphere = entry
            dist = r_sphere * 3.0 + 1.0
            eye = glm.vec3(0.0, sin_e * dist, cos_e * dist)
            view = glm.lookAt(eye, glm.vec3(0.0), glm.vec3(0.0, 1.0, 0.0))
            proj = glm.ortho(
                -extent, extent, -extent, extent, 0.1, dist + r_sphere * 2.0 + 2.0
            )
            glUniformMatrix4fv(
                renderer.view_uniform_loc, 1, GL_FALSE, glm.value_ptr(view)
            )
            glUniformMatrix4fv(
                renderer.proj_uniform_loc, 1, GL_FALSE, glm.value_ptr(proj)
            )
            glUniform3f(renderer.camera_position_uniform_loc, eye.x, eye.y, eye.z)

            parent = glm.rotate(glm.mat4(1.0), angle, glm.vec3(0.0, 1.0, 0.0))
            parent = glm.translate(parent, -center)
            entity.render(renderer, parent)

        renderer.grid_visible = prev_grid
        if not prev_scissor_test:
            glDisable(GL_SCISSOR_TEST)
        glScissor(
            int(prev_scissor[0]),
            int(prev_scissor[1]),
            int(prev_scissor[2]),
            int(prev_scissor[3]),
        )
        glViewport(
            int(prev_viewport[0]),
            int(prev_viewport[1]),
            int(prev_viewport[2]),
            int(prev_viewport[3]),
        )
        if prev_depth_test:
            glEnable(GL_DEPTH_TEST)
        else:
            glDisable(GL_DEPTH_TEST)
        glUseProgram(prev_program)

    def _draw_2d(self, vertices: List[float], width: int, height: int) -> None:
        if not vertices:
            return
        data = np.asarray(vertices, dtype=np.float32)
        depth_enabled = bool(glIsEnabled(GL_DEPTH_TEST))
        prev_poly = int(np.atleast_1d(glGetIntegerv(GL_POLYGON_MODE))[0])
        glDisable(GL_DEPTH_TEST)
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        glUseProgram(self.shader)
        glUniform2f(self.viewport_uniform, width, height)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_DYNAMIC_DRAW)
        glDrawArrays(GL_TRIANGLES, 0, len(data) // 5)
        glBindVertexArray(0)
        glPolygonMode(GL_FRONT_AND_BACK, prev_poly)
        if depth_enabled:
            glEnable(GL_DEPTH_TEST)

    def render(
        self, width: int, height: int, polygon_mode: int, renderer=None
    ) -> None:
        self._last_height = height
        bg_vertices: List[float] = []
        panel = (0.09, 0.10, 0.12)

        _rect(bg_vertices, 0, 0, self.width, height, panel)
        _rect(bg_vertices, self.width - 1, 0, 1, height, (0.24, 0.26, 0.29))
        visible_rows: List[Tuple[SidebarItem, float]] = []
        for index, item in enumerate(self._active_items()):
            top = self.row_top + index * (self.row_height + self.row_gap) - self.scroll
            if top + self.row_height < self.row_top or top > height - self.footer:
                continue
            visible_rows.append((item, top))
            selected = item is self.dragging
            _rect(
                bg_vertices,
                10,
                top,
                self.width - 20,
                self.row_height,
                (0.20, 0.22, 0.25) if selected else (0.13, 0.15, 0.17),
            )
            icon_y = top + (self.row_height - self.icon_size) / 2
            if renderer is None:
                _rect(
                    bg_vertices,
                    13,
                    icon_y,
                    self.icon_size,
                    self.icon_size,
                    (item.color.r, item.color.g, item.color.b),
                )
            else:
                _rect(
                    bg_vertices,
                    13,
                    icon_y,
                    self.icon_size,
                    self.icon_size,
                    (0.15, 0.17, 0.20) if selected else (0.10, 0.11, 0.13),
                )
            label_x = 64
            label_scale = 2 if _text_width(item.name, 2) <= self.width - 12 - label_x else 1
            label_y = top + (self.row_height - 5 * label_scale) / 2
            _text(bg_vertices, item.name, label_x, label_y, label_scale, (0.91, 0.92, 0.94))

        self._draw_2d(bg_vertices, width, height)
        if renderer is not None:
            self._render_icons_3d(visible_rows, width, height, renderer)

        # cabeçalho e rodapé por cima do 2D e dos modelos 3D
        overlay_vertices: List[float] = []
        _rect(overlay_vertices, 0, 0, self.width - 1, self.row_top, panel)
        _rect(overlay_vertices, 0, height - self.footer, self.width - 1, self.footer, panel)
        for category, bx, by, bw, bh in self._tab_rects():
            active = category == self.active_tab
            _rect(
                overlay_vertices,
                bx,
                by,
                bw,
                bh,
                (0.26, 0.30, 0.36) if active else (0.14, 0.16, 0.19),
            )
            tx = bx + (bw - _text_width(category, 2)) // 2
            _text(
                overlay_vertices,
                category,
                tx,
                by + (bh - 10) // 2,
                2,
                (0.95, 0.96, 0.98) if active else (0.60, 0.64, 0.69),
            )
        _text(overlay_vertices, "DRAG TO WORLD", 18, height - 28, 2, (0.57, 0.61, 0.65))

        self._draw_2d(overlay_vertices, width, height)
        glPolygonMode(GL_FRONT_AND_BACK, polygon_mode)

    def render_hud(self, width: int, height: int, lines: List[str]) -> None:
        if not lines:
            return
        scale = 2
        line_h = 5 * scale
        gap = 6
        pad = 8
        margin = 10
        max_w = max(_text_width(line, scale) for line in lines)
        if max_w <= 0:
            return
        box_w = max_w + 2 * pad
        box_h = len(lines) * line_h + (len(lines) - 1) * gap + 2 * pad
        box_x = width - margin - box_w
        box_y = margin

        vertices: List[float] = []
        _rect(vertices, box_x - 1, box_y - 1, box_w + 2, box_h + 2, (0.24, 0.26, 0.29))
        _rect(vertices, box_x, box_y, box_w, box_h, (0.09, 0.10, 0.12))
        for i, line in enumerate(lines):
            _text(
                vertices,
                line,
                box_x + pad,
                box_y + pad + i * (line_h + gap),
                scale,
                (0.91, 0.92, 0.94),
            )
        self._draw_2d(vertices, width, height)

    @staticmethod
    def _create_program(vertex_file: str, fragment_file: str) -> int:
        def compile_shader(shader_type: int, filename: str) -> int:
            shader = glCreateShader(shader_type)
            glShaderSource(shader, (SHADERS_DIR / filename).read_text())
            glCompileShader(shader)
            if not glGetShaderiv(shader, GL_COMPILE_STATUS):
                raise RuntimeError(glGetShaderInfoLog(shader).decode())
            return shader

        vertex = compile_shader(GL_VERTEX_SHADER, vertex_file)
        fragment = compile_shader(GL_FRAGMENT_SHADER, fragment_file)
        program = glCreateProgram()
        glAttachShader(program, vertex)
        glAttachShader(program, fragment)
        glLinkProgram(program)
        if not glGetProgramiv(program, GL_LINK_STATUS):
            raise RuntimeError(glGetProgramInfoLog(program).decode())
        glDeleteShader(vertex)
        glDeleteShader(fragment)
        return program
