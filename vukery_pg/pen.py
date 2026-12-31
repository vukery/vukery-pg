"""The pen: walls and ramps are drawn, a point at a time, then finished. Plain Python.

A click puts down a point. **Enter** finishes: a wall as a rail, ``RAIL`` thick, along the
points; a ramp along them. A click on a wall's first point closes it: the points are its
outline. **Delete** takes the last point back, and **Esc** throws the drawing away. A point
lands on a corner of a part near it, else on the grid.
"""

from dataclasses import dataclass, replace

from vukery.table.design import RAMP, Design, Point, Polygon, Shape, Strip

from vukery_pg.shaping import apart, corners, railed, snapped

DRAWN = ("walls", "ramps")
RAIL = 0.012                  # widths: a drawn wall's thickness
CLOSE = 0.015                 # widths: a click this near a wall's first point closes it
MAGNET = 0.012                # widths: a point this near a part's corner lands on it


@dataclass(frozen=True)
class Pen:
    """A wall or a ramp being drawn: its kind, and the points put down so far."""

    kind: str
    points: tuple[Point, ...] = ()

    def put(self, at: Point) -> Pen:
        """The pen with a point put down at ``at``."""
        return replace(self, points=(*self.points, at))

    def back(self) -> Pen:
        """The pen with its last point taken back."""
        return replace(self, points=self.points[:-1])

    def is_closing(self, at: Point) -> bool:
        """Would a click at ``at`` close the wall: on its first point, with two more?"""
        if self.kind != "walls" or len(self.points) < 3:
            return False
        return apart(at, self.points[0]) <= CLOSE

    def shape(self, to: Point | None = None) -> Shape | None:
        """What's drawn, as a shape: to ``to`` as well, the mouse, if it's given. None if
        there's not yet a line."""
        points = self.points if to is None else (*self.points, to)
        if len(points) < 2:
            return None
        if self.kind == "ramps":
            return Strip(points, RAMP)
        return Polygon(railed(points, RAIL))

    def closed(self) -> Shape | None:
        """The wall closed: its points as its outline. None with fewer than three."""
        return Polygon(self.points) if len(self.points) >= 3 else None


def landing(at: Point, design: Design, grid: float | None) -> Point:
    """Where a point put down at ``at`` lands: on the nearest corner of a part, if one's near
    enough, else on the grid."""
    near = [corner for part in design.parts for corner in corners(part.shape)]
    nearest = min(near, key=lambda corner: apart(at, corner), default=None)
    if nearest is not None and apart(at, nearest) <= MAGNET:
        return nearest
    return snapped(at, grid)
