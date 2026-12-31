"""Smoothing: a wall's sharp corners (a slingshot's, a ramp's bends) rounded into arcs. Plain
Python, in widths, where an arc stays round.

The smoothing tool brushes: every sharp corner within ``BRUSH`` of the mouse is rounded, ``RADIUS``
round, or as round as the sides either side leave room for. An arc's own corners turn less
than ``SHARP``, so brushing over a rounded corner again leaves it as it is.
"""

import math
from dataclasses import replace

from vukery.table.design import Design, Point, Polygon, Shape, Strip

from vukery_pg.geometry import place, world
from vukery_pg.shaping import apart

RADIUS = 0.03                 # widths: how round a corner's made
BRUSH = 0.02                  # widths: corners this near the mouse are rounded
SHARP = 20.0                  # degrees: a corner turning more than this is sharp
STEP = 15.0                   # degrees an arc turns from each of its points to the next
ROOM = 0.45                   # an arc takes at most this share of each side beside it

Spot = tuple[float, float]


def sharp_corners(shape: Shape, at: Point) -> list[int]:
    """The indices of the shape's sharp corners within the brush of ``at``: a wall's or a
    slingshot's, or a ramp's bends (not its ends)."""
    match shape:
        case Polygon(points, posts=None):
            indices = range(len(points))
        case Strip(points):
            indices = range(1, len(points) - 1)
        case _:
            return []
    spots = [world(point) for point in shape.points]
    return [
        index for index in indices
        if apart(at, shape.points[index]) <= BRUSH and _turn(spots, index) > SHARP
    ]


def smoothed(design: Design, at: Point, level: str) -> tuple[Design, str] | None:
    """The design with the sharp corners near a place on a level rounded, on the first part
    with any, and that part's name: None, if there were none."""
    for part in (p for p in design.parts if p.level == level):
        found = sharp_corners(part.shape, at)
        if found and isinstance(part.shape, Polygon | Strip):
            changed = replace(part, shape=rounded(part.shape, found))
            parts = tuple(changed if p.name == part.name else p for p in design.parts)
            return replace(design, parts=parts), part.name
    return None


def rounded(shape: Polygon | Strip, indices: list[int], radius: float = RADIUS) -> Polygon | Strip:
    """The shape with the corners at ``indices`` rounded into arcs, ``radius`` widths round."""
    spots = [world(point) for point in shape.points]
    arcs = {index: _arc(spots, index, radius) for index in indices}
    points = tuple(
        place(*spot)
        for index, corner in enumerate(spots)
        for spot in arcs.get(index, [corner])
    )
    return Polygon(points) if isinstance(shape, Polygon) else Strip(points, shape.width)


def _turn(spots: list[Spot], index: int) -> float:
    """Degrees the outline turns at a corner: 0 going straight on."""
    before, corner, after = _around(spots, index)
    (ux, uy), (vx, vy) = _unit(corner, before), _unit(corner, after)
    return 180.0 - math.degrees(math.acos(max(-1.0, min(1.0, ux * vx + uy * vy))))


def _arc(spots: list[Spot], index: int, round_: float) -> list[Spot]:
    """The corner at ``index`` as an arc, from the side before it round to the side after."""
    before, corner, after = _around(spots, index)
    (ux, uy), (vx, vy) = _unit(corner, before), _unit(corner, after)
    half = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy))) / 2
    room = ROOM * min(math.dist(corner, before), math.dist(corner, after))
    along = min(round_ / math.tan(half), room)
    radius = along * math.tan(half)
    wx, wy = _unit((0.0, 0.0), (ux + vx, uy + vy))
    centre = (corner[0] + wx * radius / math.sin(half), corner[1] + wy * radius / math.sin(half))
    return _sweep(centre, _along(corner, (ux, uy), along), _along(corner, (vx, vy), along), radius)


def _along(corner: Spot, way: Spot, far: float) -> Spot:
    """``far`` widths from a corner, along a side going ``way``."""
    return corner[0] + way[0] * far, corner[1] + way[1] * far


def _sweep(centre: Spot, start: Spot, end: Spot, radius: float) -> list[Spot]:
    """Points round ``centre`` from ``start`` to ``end``, the short way, ``STEP`` apart."""
    first = math.atan2(start[1] - centre[1], start[0] - centre[0])
    last = math.atan2(end[1] - centre[1], end[0] - centre[0])
    sweep = (last - first + math.pi) % math.tau - math.pi
    steps = max(2, math.ceil(abs(math.degrees(sweep)) / STEP))
    return [
        (centre[0] + radius * math.cos(first + sweep * k / steps),
         centre[1] + radius * math.sin(first + sweep * k / steps))
        for k in range(steps + 1)
    ]


def _around(spots: list[Spot], index: int) -> tuple[Spot, Spot, Spot]:
    """A corner, and the corners either side of it (round the outline's end)."""
    return spots[index - 1], spots[index], spots[(index + 1) % len(spots)]


def _unit(a: Spot, b: Spot) -> Spot:
    """The unit vector from ``a`` towards ``b``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1.0
    return dx / length, dy / length
