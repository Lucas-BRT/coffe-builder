from __future__ import annotations

from typing import Iterable, List, Optional, Tuple

from pyglm import glm

from src.objects import Entity, Object

Rect = Tuple[float, float,float,float]

PLAYER_RADIUS = 0.22
MIN_BLOCK_Y = 0.15
MAX_BLOCK_Y = 1.0

def _local_box(obj: Object):
    box = getattr(obj, "_local_box", None)
    if box is None:
        vertices_of = getattr(obj, "vertices", None)
        if vertices_of is None:
            return None
        verts = vertices_of()
        xs = [v.x for v in verts]
        ys = [v.y for v in verts]
        zs = [v.z for v in verts]
        box = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
        obj._local_box = box
    return box

def _leaf_boxes(entity: Entity, parent:Optional[glm.mat4x4], out: List[tuple]) -> None:
    model = entity.world_matrix(parent)
    parts = getattr(entity, "parts", None)
    if parts is not None:
        for part in parts:
            _leaf_boxes(part, model, out)
        return
    box = _local_box(entity)
    if box is None:
        return
    x0, x1, y0, y1, z0, z1 = box
    corners = [
        glm.vec3(model * glm.vec4(x, y, z, 1.0))
        for x in (x0, x1)
        for y in (y0, y1)
        for z in (z0, z1)
    ]
    out.append(
        (
            min(c.x for c in corners), max(c.x for c in corners),
            min(c.y for c in corners), max(c.y for c in corners),
            min(c.z for c in corners), max(c.z for c in corners),
        )
    )

def obstacles(entities: Iterable[Entity]) -> List[Rect]:
    boxes: List[tuple] = []
    for entity in entities:
        _leaf_boxes(entity, None, boxes)
    return [
        (x0, x1, z0, z1)
        for x0, x1, y0, y1, z0, z1 in boxes
        if y1 > MIN_BLOCK_Y and y0 < MAX_BLOCK_Y
    ]

def floor_limits(entities: Iterable[Entity]) -> Optional[Rect]:
    boxes: List[tuple] = []
    for entity in entities:
        _leaf_boxes(entity, None, boxes)
    floor = [b for b in boxes if b[3] <= MIN_BLOCK_Y]
    if not floor:
        return None
    return (
        min(b[0] for b in floor), max(b[1] for b in floor),
        min(b[4] for b in floor), max(b[5] for b in floor),
    )

def hits(x: float, z: float, radius: float, rects: Iterable[Rect]) -> bool:
    r2 = radius * radius
    for x0, x1, z0, z1 in rects:
        dx = max(x0 - x, 0.0, x - x1)
        dz = max(z0 - z, 0.0, z - z1)
        if dx * dx + dz * dz < r2:
            return True
    return False

def resolve(
    old: Tuple[float, float],
    new: Tuple[float, float],
    rects: List[Rect],
    limits: Optional[Rect] = None,
    radius: float = PLAYER_RADIUS,
) -> Tuple[float, float]:
    def clamp(p: Tuple[float, float]) -> Tuple[float, float]:
        if limits is None:
            return p
        return (
            min(max(p[0], limits[0] + radius), limits[1] - radius),
            min(max(p[1], limits[2] + radius), limits[3] - radius),
        )

    new = clamp(new)
    if hits(old[0], old[1], radius, rects):
        return new
    if not hits(new[0], new[1], radius, rects):
        return new
    if not hits(new[0], old[1], radius, rects):
        return (new[0], old[1])
    if not hits(old[0], new[1], radius, rects):
        return (old[0], new[1])
    return old
