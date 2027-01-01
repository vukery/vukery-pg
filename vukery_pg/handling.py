"""What dragging a part does, in each mode: moving it (or one of its points), turning it round
its middle, or scaling it from its middle. Plain Python. Each works from the part's shape as it
was when it was taken, and where the mouse took it, so a drag is one change however far it
goes; snapping, it goes by the grid's steps.
"""

import math
from dataclasses import dataclass

from vukery.table.design import Point, Shape

from vukery_pg.geometry import world
from vukery_pg.shaping import STRETCH, TURN, apart, corners, middle, moved, resized, snapped, turned

MODES = ("move", "rotate", "scale", "smooth", "erase", "rubber")   # see vukery_pg.smoothing…
SMALLEST = 0.1                # a part scales down to a tenth of its size, and no further


@dataclass(frozen=True)
class Drag:
    """The mouse dragged from where it ``took`` the part (or its ``point``, the index) to
    ``to``."""

    took: Point
    to: Point
    point: int | None = None


def handled(shape: Shape, drag: Drag, mode: str, grid: float | None) -> Shape:
    """``shape`` as the drag leaves it, in ``mode``, snapping to ``grid`` (None: not). A point
    is only ever moved."""
    match mode:
        case "rotate":
            return turned(shape, _turn(middle(shape), drag.took, drag.to, grid))
        case "scale":
            return resized(shape, _stretch(middle(shape), drag.took, drag.to, grid))
        case _:
            return _move(shape, drag, grid)


def _move(shape: Shape, drag: Drag, grid: float | None) -> Shape:
    """Moved so its middle (or its point) is as far from where it was as the mouse went, on
    the grid's nearest crossing."""
    (tx, ty), (x, y) = drag.took, drag.to
    was = middle(shape) if drag.point is None else corners(shape)[drag.point]
    landed = snapped((was[0] + x - tx, was[1] + y - ty), grid)
    return moved(shape, landed[0] - was[0], landed[1] - was[1], drag.point)


def _turn(centre: Point, took: Point, to: Point, grid: float | None) -> float:
    """Degrees the mouse went round the middle, by steps of ``TURN`` if snapping."""
    degrees = math.degrees(_bearing(centre, to) - _bearing(centre, took))
    degrees = (degrees + 180) % 360 - 180
    return round(degrees / TURN) * TURN if grid else degrees


def _stretch(centre: Point, took: Point, to: Point, grid: float | None) -> float:
    """How many times farther from the middle the mouse is than where it took the part."""
    times = apart(centre, to) / max(apart(centre, took), 1e-6)
    times = round(times / STRETCH) * STRETCH if grid else times
    return max(SMALLEST, times)


def _bearing(centre: Point, at: Point) -> float:
    (cx, cy), (x, y) = world(centre), world(at)
    return math.atan2(y - cy, x - cx)
