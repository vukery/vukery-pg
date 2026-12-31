"""Changing a part's shape: turning it, resizing it, and snapping places to a grid. Plain
Python. Places are fractions of the playfield (``x`` of its width, ``y`` of its length), so the
turning and the grid work in widths, where a turn keeps its shape."""

import math
from dataclasses import replace

from vukery.table.design import Box, Disc, Line, Point, Polygon, Shape, Strip

from vukery_pg.geometry import place, world

GRID = 0.005                  # widths between the grid's lines: places snap to them (2 pixels)
TURN = 5.0                    # degrees: a part turns by steps of these, snapping
STRETCH = 0.05                # a part grows by steps of this much of its size, snapping
MITRE = 3.0                   # a drawn wall's corner reaches at most this many times as far


def snapped(at: Point, step: float | None) -> Point:
    """A place moved to the grid's nearest crossing, ``step`` widths apart: as it is, if
    there's no grid."""
    if not step:
        return at
    x, y = world(at)
    return place(round(round(x / step) * step, 10), round(round(y / step) * step, 10))


def turned(shape: Shape, degrees: float) -> Shape:
    """A shape turned ``degrees`` round its middle, anticlockwise from above: a gate's way
    through it too."""
    match shape:
        case Box(angle=angle):
            return replace(shape, angle=(angle + degrees) % 360)
        case Line(way=float(way)):
            return replace(_spun(shape, degrees, 1.0), way=(way + degrees) % 360)
        case Polygon() | Strip() | Line():
            return _spun(shape, degrees, 1.0)
        case Disc():
            return shape                                # round: it looks the same


def resized(shape: Shape, times: float) -> Shape:
    """A shape ``times`` as big, round its middle."""
    match shape:
        case Box(_, width, depth):
            return replace(shape, width=width * times, depth=depth * times)
        case Disc(_, radius):
            return replace(shape, radius=radius * times)
        case Strip(width=width):
            return replace(_spun(shape, 0.0, times), width=width * times)
        case Polygon() | Line():
            return _spun(shape, 0.0, times)


def mirrored(shape: Shape, is_across: bool) -> Shape:
    """A shape flipped round its middle: left for right (``is_across``), or top for bottom.
    A box's angle and a gate's way flip with it."""
    match shape:
        case Box(angle=angle):
            return replace(shape, angle=_flipped_angle(angle, is_across))
        case Line(way=float(way)):
            return replace(_flipped(shape, is_across), way=_flipped_angle(way, is_across))
        case Polygon() | Strip() | Line():
            return _flipped(shape, is_across)
        case Disc():
            return shape                                # round: it looks the same


def _flipped(shape: Polygon | Strip | Line, is_across: bool) -> Shape:
    name = "ends" if isinstance(shape, Line) else "points"
    spots = [world(point) for point in getattr(shape, name)]
    xs, ys = [x for x, _ in spots], [y for _, y in spots]
    across, up = min(xs) + max(xs), min(ys) + max(ys)        # twice the middle: it stays put
    flipped = [(across - x, y) if is_across else (x, up - y) for x, y in spots]
    return replace(shape, **{name: tuple(place(x, y) for x, y in flipped)})


def _flipped_angle(angle: float, is_across: bool) -> float:
    """An angle (degrees anticlockwise from right) flipped left for right, or top for bottom."""
    return (180.0 - angle) % 360 if is_across else (-angle) % 360


def _spun(shape: Polygon | Strip | Line, degrees: float, times: float) -> Shape:
    """A wall's, a ramp's or a gate's places turned and resized round their middle."""
    name = "ends" if isinstance(shape, Line) else "points"
    return replace(shape, **{name: _round(getattr(shape, name), degrees, times)})


def _round(points: tuple[Point, ...], degrees: float, times: float) -> tuple[Point, ...]:
    """Places turned ``degrees`` round their middle, and ``times`` as far from it."""
    spots = [world(point) for point in points]
    mx, my = sum(x for x, _ in spots) / len(spots), sum(y for _, y in spots) / len(spots)
    cos, sin = math.cos(math.radians(degrees)) * times, math.sin(math.radians(degrees)) * times
    return tuple(
        place(mx + (x - mx) * cos - (y - my) * sin, my + (x - mx) * sin + (y - my) * cos)
        for x, y in spots
    )


def corners(shape: Shape) -> tuple[Point, ...]:
    """The points of a shape that can be dragged one at a time: a wall's, a slingshot's, a
    ramp's and a gate's ends. A pop or a box moves only as a whole."""
    match shape:
        case Polygon(points) | Strip(points):
            return points
        case Line(ends):
            return ends
        case _:
            return ()


def moved(shape: Shape, dx: float, dy: float, point: int | None) -> Shape:
    """A shape moved by ``dx``, ``dy`` (fractions of the playfield): all of it, or only its
    point at index ``point``. It stays on the table: it goes only as far as its edge."""
    places = corners(shape) or (middle(shape),)
    moving = places if point is None else (places[point],)
    dx = min(max(dx, -min(x for x, _ in moving)), 1 - max(x for x, _ in moving))
    dy = min(max(dy, -min(y for _, y in moving)), 1 - max(y for _, y in moving))
    return _shifted(shape, dx, dy, point)


def _shifted(shape: Shape, dx: float, dy: float, point: int | None) -> Shape:
    """A shape with its places moved: all of them, or only the one at index ``point``."""
    name = next(name for name in ("points", "ends", "at") if hasattr(shape, name))
    value = getattr(shape, name)
    places: tuple[Point, ...] = (value,) if name == "at" else value
    shifted = tuple(
        (round(x + dx, 10), round(y + dy, 10)) if point is None or index == point else (x, y)
        for index, (x, y) in enumerate(places)
    )
    return replace(shape, **{name: shifted[0] if name == "at" else shifted})


def middle(shape: Shape) -> Point:
    """A shape's middle: a pop's or a box's, or the average of its places."""
    match shape:
        case Disc(at) | Box(at):
            return at
        case _:
            points = corners(shape)
            return sum(x for x, _ in points) / len(points), sum(y for _, y in points) / len(points)


def apart(a: Point, b: Point) -> float:
    """How far apart two places are, in widths."""
    (ax, ay), (bx, by) = world(a), world(b)
    return math.hypot(ax - bx, ay - by)


def railed(points: tuple[Point, ...], thickness: float) -> tuple[Point, ...]:
    """A wall drawn as a line through ``points``, ``thickness`` widths thick: its outline, out
    along one side and back along the other, with mitred corners."""
    spots = [world(point) for point in points]
    sides = [_normal(spots, index) for index in range(len(spots))]
    out, back = _offset(spots, sides, thickness / 2), _offset(spots, sides, -thickness / 2)
    return (*out, *reversed(back))


Spot = tuple[float, float]     # a place in widths


def _offset(spots: list[Spot], sides: list[Spot], by: float) -> list[Point]:
    """Each spot moved ``by`` widths across the line."""
    return [place(x + nx * by, y + ny * by) for (x, y), (nx, ny) in zip(spots, sides, strict=True)]


def _normal(spots: list[tuple[float, float]], index: int) -> tuple[float, float]:
    """Across the line at a point: the sides' normals met halfway, longer at a sharp corner."""
    before = _across(spots[max(index - 1, 0)], spots[max(index, 1)])
    after = _across(spots[min(index, len(spots) - 2)], spots[min(index + 1, len(spots) - 1)])
    nx, ny = before[0] + after[0], before[1] + after[1]
    length = math.hypot(nx, ny) or 1.0
    reach = min(MITRE, 1 / max((nx * before[0] + ny * before[1]) / length, 1 / MITRE))
    return nx / length * reach, ny / length * reach


def _across(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    """The unit normal to the left of the way from ``a`` to ``b``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1.0
    return -dy / length, dx / length
