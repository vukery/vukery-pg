"""Changing a part's shape: turning it, resizing it, and snapping places to a grid. Plain
Python. Places are fractions of the playfield (``x`` of its width, ``y`` of its length), so the
turning and the grid work in widths, where a turn keeps its shape."""

import math
from dataclasses import replace

from vukery.table.design import Box, Disc, Line, Point, Polygon, Shape, Strip

from vukery_pg.geometry import place, world

GRID = 0.025                  # widths between the grid's lines: places snap to them
TURN = 15.0                   # degrees a part turns, snapping; 1 when not
SIZE = 1.1                    # times a part grows, snapping; 1.02 when not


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
