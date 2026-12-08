from dataclasses import dataclass, field
from typing import List, Set, Tuple

from pyglm import glm

from src.objects import COLORS, Color, Entity


def scaled(color: Color, intensity: float) -> Color:
    return Color(color.r * intensity, color.g * intensity, color.b * intensity, color.a)


def mix(a: Color, b: Color, t: float) -> Color:
    """Interpola de a (t=0) até b (t=1)"""
    return Color(*(x + (y - x) * t for x, y in zip(a.to_gpu(), b.to_gpu())))


# precisa bater com MAX_LIGHTS em shaders/main.frag
MAX_LIGHTS = 8


@dataclass
class Scene:
    objects: List[Entity] = field(default_factory=list)
    iso_zoom: float = 1.0
    # força do astro (sol/lua); como ele não perde força com a distância, é bem menor
    # que a de uma lâmpada próxima
    sky_intensity: float = 0.35
    sky_color: Color = field(default_factory=lambda: COLORS["WHITE"])  # base do céu
    sky_top: Color = field(default_factory=lambda: COLORS["WHITE"])
    time_frozen: bool = False
    # id() dos objetos escondidos (paredes e teto na câmera isométrica)
    hidden: Set[int] = field(default_factory=set)

    def light_sources(self) -> List[Tuple[glm.vec3, Color, float]]:
        """
        (posição no mundo, cor, atenuação) de cada luz acesa: o astro da cena, se
        houver (self.light, sem atenuação por distância), e todo Entity com emits_light ligado (as luminárias)
        """
        sources: List[Tuple[glm.vec3, Color, float]] = []
        sun = getattr(self, "light", None)
        if sun is not None:
            sources.append(
                (sun.transform.position, scaled(sun.color, self.sky_intensity), 0.0)
            )

        def visit(entity: Entity, parent) -> None:
            emits = getattr(entity, "emits_light", False) and getattr(entity, "on", True)
            parts = getattr(entity, "parts", None)
            world = None
            if emits:
                world = entity.world_matrix(parent)
                offset = entity.light_offset
                sources.append(
                    (glm.vec3(world * glm.vec4(offset.x, offset.y, offset.z, 1.0)), scaled(entity.light_color, entity.light_intensity), 1.0)
                )
            if parts:
                for part in parts:
                    if getattr(part, "emits_light", False) or getattr(part, "parts", None):
                        if world is None:
                            world = entity.world_matrix(parent)
                        visit(part, world)

        for obj in self.objects:
            if getattr(obj, "emits_light", False) or getattr(obj, "parts", None):
                visit(obj, None)
        return sources[:MAX_LIGHTS]

    def update(self, dt: float) -> None:
        pass

    def render(self, renderer) -> None:
        for obj in self.objects:
            if id(obj) in self.hidden:
                continue
            renderer.render_entity(obj)
