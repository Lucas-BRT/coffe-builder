from __future__ import annotations

from dataclasses import dataclass, field
from functools import reduce
from typing import Dict, List, Optional, Tuple, cast

import ctypes
import numpy as np
from src.texture import Texture

from OpenGL.GL import *
from pyglm import glm


@dataclass(frozen=True)
class Mesh:
    """Geometria que já foi enviada para a GPU. Podemos compartilhar entre objetos"""

    vao: int
    vbo: int
    vertex_count: int
    # caixa que envolve a malha (mín, máx), usada para clicar nos objetos
    bounds: Tuple[Tuple[float, float, float], Tuple[float, float, float]] = (
        (0.0, 0.0, 0.0),
        (0.0, 0.0, 0.0),
    )

    @classmethod
    def from_vertices(cls, vertices: glm.array[glm.vec3], uvs=None) -> Mesh:
        """
        Retorna Mesh entre aspas pq aparentemente o Python é burro e não consegue instanciar
        a classe quando lê ela. Longa história, mas no final, tudo se resume a: Saudades
        C e C++.
        """

        if vertices.element_type is not glm.vec3:
            raise TypeError(
                f"esperava um glm.array de vec3 (float32), veio {vertices.element_type}"
            )
        if uvs is None:
            uvs = glm.array([glm.vec2(0,0)] * len(vertices))
        elif len(uvs) != len(vertices):
            raise ValueError("uvs e vertices precisam tem o mesmo tamanho")


        data = np.array(
            [[v.x, v.y, v.z, t.x, t.y] for v, t in zip(vertices, uvs)],
            dtype = np.float32,
        )

        vao = int(glGenVertexArrays(1))
        vbo = int(glGenBuffers(1))

        glBindVertexArray(vao)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE,5 * 4 , ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(3 * 4))
        glEnableVertexAttribArray(1)
        glBindVertexArray(0)


        bounds = (
            tuple(float(v) for v in data[:, :3].min(axis=0)),
            tuple(float(v) for v in data[:, :3].max(axis=0)),
        )
        return cls(vao=vao, vbo=vbo, vertex_count=len(vertices), bounds=bounds)

    def delete(self) -> None:
        """
        Só chame quando nenhum Object usar mais, se não os outros objetos vão sumir no melhor dos casos
        vo nem mentir que não testei, mas coisa boa não é, vide UseAfterFree em gerenciamento de memória
        do OS
        """
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])


@dataclass
class Transform:
    position: glm.vec3 = field(default_factory=glm.vec3)
    # usa Double Vec3 para ter mais presião, pq parece que em rotação os erros
    # se acumululam facilmente com baixa precição
    rotation: glm.dvec3 = field(default_factory=glm.dvec3)
    scale: glm.vec3 = field(default_factory=lambda: glm.vec3(1.0))

    @classmethod
    def at(
        cls,
        x: float = 0.0,
        y: float = 0.0,
        z: float = 0.0,
        rx: float = 0.0,
        ry: float = 0.0,
        rz: float = 0.0,
    ) -> Transform:
        """Atalho para Transform(position=..., rotation=...), rotação em graus"""
        return cls(position=glm.vec3(x, y, z), rotation=glm.dvec3(rx, ry, rz))

    def matrix(self) -> glm.mat4x4:
        matrix = glm.translate(self.position)
        # a maioria das peças não gira: pular os ângulos zerados poupa muito tempo por frame
        if self.rotation.z:
            matrix = glm.rotate(matrix, glm.radians(self.rotation.z), glm.vec3(0.0, 0.0, 1.0))
        if self.rotation.y:
            matrix = glm.rotate(matrix, glm.radians(self.rotation.y), glm.vec3(0.0, 1.0, 0.0))
        if self.rotation.x:
            matrix = glm.rotate(matrix, glm.radians(self.rotation.x), glm.vec3(1.0, 0.0, 0.0))
        if self.scale != glm.vec3(1.0):
            matrix = glm.scale(matrix, self.scale)
        return matrix


def transform_vertices(
    vertices: glm.array[glm.vec3], matrix: glm.mat4x4
) -> glm.array[glm.vec3]:
    """
    Aplica a matriz em cada vértice. É o que permite montar uma forma a partir de
    outras, tipo as faces de um Block, que são Squares rotacionados e transladados
    """
    return glm.array(
        [glm.vec3(matrix * glm.vec4(v.x, v.y, v.z, 1.0)) for v in vertices]
    )


@dataclass(frozen=True)
class Color:
    r: float
    g: float
    b: float
    a: float = 1

    def to_gpu(self) -> glm.vec4:
        return glm.vec4(self.r, self.g, self.b, self.a)


COLORS: Dict[str, Color] = {
    "RED": Color(1, 0, 0, 1),
    "GREEN": Color(0, 1, 0, 1),
    "BLUE": Color(0, 0, 1, 1),
    "WHITE": Color(1, 1, 1, 1),
    "BLACK": Color(0, 0, 0, 1),
    "GRAY": Color(0.5, 0.5, 0.5, 1),
    "YELLOW": Color(1, 1, 0, 1),
    "CYAN": Color(0, 1, 1, 1),
    "MAGENTA": Color(1, 0, 1, 1),
    "ORANGE": Color(1, 0.5, 0, 1),
    "PURPLE": Color(0.5, 0, 1, 1),
    "BROWN": Color(0.45, 0.28, 0.15, 1),
    "LIGHT_BROWN": Color(0.7, 0.52, 0.32, 1),
    "DARK_GRAY": Color(0.25, 0.25, 0.25, 1),
    "LIGHT_GRAY": Color(0.8, 0.8, 0.8, 1),
    "CREAM": Color(0.93, 0.88, 0.78, 1),
}


def compose(parent: glm.mat4x4, child: glm.mat4x4) -> glm.mat4x4:
    """
    Junta a matriz do pai com a do filho: o filho passa a viver no espaço do pai.
    O cast é só pro linter: os stubs do pyglm fazem o `*` entre matrizes cair na
    sobrecarga errada (mat4x2), mas é um mat4x4
    """
    return cast(glm.mat4x4, parent * child)


class Entity:
    """
    Tudo que tem posição no mundo e sabe se desenhar.

    pode ser um Object ou um Group (vários Entities que se movem juntos).

    Não é dataclass para permitir que cada componente declare o próprio
    `transform` sem bagunçar a ordem dos campos do __init__ delas.
    """

    transform: Transform
    mount: str = "floor"
    # estrutura da sala (chão, paredes, luz) não pode ser clicada nem movida
    selectable: bool = True
    # superfície: aceita props em cima (balcões, mesas). prop: pode ser apoiado
    # numa superfície (xícara, cafeteira)
    surface: bool = False
    prop: bool = False

    def get_x(self) -> float:
        return self.transform.position.x

    def get_y(self) -> float:
        return self.transform.position.y

    def get_z(self) -> float:
        return self.transform.position.y

    @property
    def model(self) -> glm.mat4x4:
        return self.transform.matrix()

    def move_to(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.transform.position = glm.vec3(x, y, z)

    def move_by(self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> None:
        self.transform.position += glm.vec3(dx, dy, dz)

    def rotate_to(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.transform.rotation = glm.dvec3(x, y, z)

    def scale_to(
        self, sx: float = 1.0, sy: Optional[float] = None, sz: Optional[float] = None
    ) -> None:
        """sx faz escala uniforme, os outros só se for fazer alguma escala diferente"""
        self.transform.scale = glm.vec3(
            sx, sx if sy is None else sy, sx if sz is None else sz
        )

    def world_matrix(self, parent: Optional[glm.mat4x4]) -> glm.mat4x4:
        """A matriz final: a própria, ou a própria dentro do espaço do pai"""
        return self.model if parent is None else compose(parent, self.model)

    def bounds(
        self, parent: Optional[glm.mat4x4] = None
    ) -> Tuple[glm.vec3, glm.vec3]:
        """Caixa alinhada aos eixos (mín, máx) que envolve o Entity no mundo"""
        raise NotImplementedError

    def render(self, renderer, parent: Optional[glm.mat4x4] = None) -> None:
        raise NotImplementedError

    def render_shadow(
        self, renderer, parent: Optional[glm.mat4x4] = None
    ) -> None:
        raise NotImplementedError


@dataclass
class Object(Entity):
    mesh: Mesh
    transform: Transform = field(default_factory=Transform)
    color: Color = field(default_factory=lambda: COLORS["WHITE"])
    grid_enabled: bool = False
    emissive: bool = False
    self_shadow_enabled: bool = True
    texture: Optional["Texture"] = None
    original_color: Color = field(init=False)

    def __post_init__(self) -> None:
        self.original_color = self.color

    def bounds(
        self, parent: Optional[glm.mat4x4] = None
    ) -> Tuple[glm.vec3, glm.vec3]:
        model = self.world_matrix(parent)
        (x0, y0, z0), (x1, y1, z1) = self.mesh.bounds
        corners = [
            glm.vec3(model * glm.vec4(x, y, z, 1.0))
            for x in (x0, x1)
            for y in (y0, y1)
            for z in (z0, z1)
        ]
        return reduce(glm.min, corners), reduce(glm.max, corners)

    def apply_texture(self, texture: Texture, tile: Optional[float] = None) -> None:
        """
        Põe uma textura no objeto. tile é o tamanho, em metros, que uma repetição da
        imagem cobre (None estica a imagem inteira em cada face). Formas com UV
        sobrescrevem para refazer a malha.
        """
        self.texture = texture

    def render(self, renderer, parent: Optional[glm.mat4x4] = None) -> None:
        model = self.world_matrix(parent)

        glPolygonMode(GL_FRONT_AND_BACK, renderer.render_mode.value)
        glUniformMatrix4fv(
            renderer.model_uniform_loc, 1, GL_FALSE, glm.value_ptr(model)
        )
        glUniform4f(renderer.color_uniform_loc, *self.color.to_gpu())
        glUniform1i(
            renderer.grid_uniform_loc,
            self.grid_enabled and renderer.grid_visible,
        )
        glUniform1i(renderer.emissive_uniform_loc, self.emissive)
        glUniform1i(
            renderer.self_shadow_uniform_loc,
            self.self_shadow_enabled and not self.emissive,
        )
        glBindVertexArray(self.mesh.vao)
        # toda malha é uma lista de triângulos soltos (3 vértices cada)
        if self.texture is not None:
            self.texture.bind(1)
            glUniform1i(renderer.use_texture_uniform_loc, 1)
        else:
            glUniform1i(renderer.use_texture_uniform_loc, 0)
        glDrawArrays(GL_TRIANGLES, 0, self.mesh.vertex_count)

    def render_shadow(
        self, renderer, parent: Optional[glm.mat4x4] = None
    ) -> None:
        model = self.world_matrix(parent)
        glUniformMatrix4fv(
            renderer.shadow_model_uniform_loc, 1, GL_FALSE, glm.value_ptr(model)
        )
        glBindVertexArray(self.mesh.vao)
        glDrawArrays(GL_TRIANGLES, 0, self.mesh.vertex_count)


@dataclass
class Group(Entity):
    """
    Vários Entities que se comportam como um só: mover/girar o grupo leva todas
    as partes junto. A posição de cada parte é relativa ao grupo, então dá pra
    montar uma cadeira em volta da origem e depois só colocar ela no lugar.

    Pode ter Groups dentro de Groups (uma mesa com cadeiras, por exemplo).
    """

    parts: List[Entity] = field(default_factory=list)
    transform: Transform = field(default_factory=Transform)

    def bounds(
        self, parent: Optional[glm.mat4x4] = None
    ) -> Tuple[glm.vec3, glm.vec3]:
        model = self.world_matrix(parent)
        boxes = [part.bounds(model) for part in self.parts]
        return reduce(glm.min, (b[0] for b in boxes)), reduce(glm.max, (b[1] for b in boxes))

    def render(self, renderer, parent: Optional[glm.mat4x4] = None) -> None:
        model = self.world_matrix(parent)
        for part in self.parts:
            part.render(renderer, model)

    def render_shadow(
        self, renderer, parent: Optional[glm.mat4x4] = None
    ) -> None:
        model = self.world_matrix(parent)
        for part in self.parts:
            part.render_shadow(renderer, model)


def texturize(
    parts: List[Entity], texture_name: str, tile: Optional[float], *colors: Color
) -> None:
    """
    Aplica a textura nas peças (Objects) que têm uma dessas cores. Sem cores, em
    todas. Serve para montar um móvel por cor e depois dizer "o que é madeira"
    """
    texture = Texture.load(texture_name)
    for part in parts:
        if isinstance(part, Object) and (not colors or part.color in colors):
            part.apply_texture(texture, tile)
