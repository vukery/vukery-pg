"""Editing a table's design: picking a part, dragging it or one of its points, adding and
removing parts, undoing, and saving the design with the maps vuk out draws from it. Plain
Python, no pyglet: the window turns the mouse and keys into these.

A design never changes: each edit makes a new one, kept in the history, so undoing is going
back to the one before. A drag is one edit, however far it goes.
"""

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from vukery.out import DESIGN
from vukery.table.design import (
    Box,
    Design,
    Disc,
    Line,
    Outline,
    Part,
    Point,
    Polygon,
    Shape,
    Strip,
    read,
    written,
)
from vukery.table.maps import maps

from vukery_pg.geometry import world
from vukery_pg.shaping import GRID, resized, snapped, turned

REACH = 0.03                  # widths: this near a part or a point, a press takes it
HEADING = "The table's design: vuk playground and vuk out draw its maps from it."
# a new part of each kind, round where it's put: its places, in widths from the mouse
POST = ((-0.01, -0.03), (0.01, -0.03), (0.01, 0.03), (-0.01, 0.03))
SLING = ((-0.04, 0.1), (-0.04, -0.02), (0.04, -0.06))
NEW: dict[str, Callable[[Point], Shape]] = {
    "walls": lambda at: Polygon(_around(at, POST)),
    "slingshots": lambda at: Polygon(_around(at, SLING)),
    "pops": lambda at: Disc(at, 0.04),
    "targets": lambda at: Box(at, 0.05, 0.012, 270.0),
    "drop_targets": lambda at: Box(at, 0.05, 0.012, 270.0),
    "rollovers": lambda at: Box(at, 0.024, 0.048, 270.0),
    "spinners": lambda at: Box(at, 0.08, 0.012, 270.0),
    "gates": lambda at: Line(_ends(at, (0.05, 0.0)), 0.01, 90.0),
    "ramps": lambda at: Strip(_ends(at, (0.0, 0.15)), 0.11),
}
KINDS = tuple(NEW)


@dataclass(frozen=True)
class Grab:
    """What a press took: a part, or one of its points (``point``, its index), and the design
    and place it was taken from."""

    name: str
    point: int | None
    start: Design
    at: Point


class Session:
    """A game's design, being edited."""

    def __init__(self, game_dir: Path):
        self.path = game_dir / DESIGN
        empty = Design(Outline(0.02, 0.45), ())
        self.history = [read(self.path) if self.path.exists() else empty]
        self.undone: list[Design] = []
        self.saved = self.history[-1]
        self.picked: str | None = None
        self.grab: Grab | None = None
        self.grid: float | None = GRID

    @property
    def design(self) -> Design:
        """The design as it is now."""
        return self.history[-1]

    @property
    def is_changed(self) -> bool:
        """Has it changed since it was saved (or read)?"""
        return self.design != self.saved

    def part(self, name: str) -> Part:
        """The part named ``name``."""
        return next(part for part in self.design.parts if part.name == name)

    def press(self, at: Point, level: str = "playfield") -> str | None:
        """Take what's at a place on a level: a point of the part that's picked, or the nearest
        part there, which is picked. None, and nothing picked, if nothing's there."""
        point = self._point_near(at)
        name = self.picked if point is not None else nearest(self.design, at, level)
        self.picked = name
        self.grab = Grab(name, point, self.design, at) if name else None
        return name

    def drag(self, to: Point) -> None:
        """What's taken, moved from where it was taken to ``to``: one edit, however far."""
        if self.grab is None:
            return
        grab = self.grab
        old = next(part for part in grab.start.parts if part.name == grab.name)
        was = _middle(old.shape) if grab.point is None else corners(old.shape)[grab.point]
        moving = (was[0] + to[0] - grab.at[0], was[1] + to[1] - grab.at[1])
        landed = snapped(moving, self.grid)
        dx, dy = landed[0] - was[0], landed[1] - was[1]
        shape = moved(old.shape, dx, dy, grab.point)
        self._edit(_with(grab.start, replace(old, shape=shape)), is_drag=True)

    def release(self) -> None:
        """Let go of what's taken."""
        self.grab = None

    def add(self, kind: str, at: Point, level: str = "playfield") -> str:
        """A new part of ``kind`` at a place, named for its kind and picked."""
        part = self.sketch(kind, at, level)
        self._edit(replace(self.design, parts=(*self.design.parts, part)))
        self.picked = part.name
        return part.name

    def sketch(self, kind: str, at: Point, level: str = "playfield") -> Part:
        """The part :meth:`add` would add, not added: to show where it would go."""
        name = _unused(self.design, kind)
        shape = moved(NEW[kind](snapped(at, self.grid)), 0.0, 0.0, None)   # kept on the table
        return Part(name, kind, name if kind == "ramps" else level, shape)

    def turn(self, degrees: float) -> None:
        """The picked part turned ``degrees`` round its middle, anticlockwise."""
        self._reshape(lambda shape: turned(shape, degrees))

    def resize(self, times: float) -> None:
        """The picked part made ``times`` as big."""
        self._reshape(lambda shape: resized(shape, times))

    def _reshape(self, change: Callable[[Shape], Shape]) -> None:
        if self.picked is not None:
            part = self.part(self.picked)
            shape = moved(change(part.shape), 0.0, 0.0, None)  # kept on the table
            self._edit(_with(self.design, replace(part, shape=shape)))

    def remove(self) -> None:
        """The picked part, taken away."""
        if self.picked is None:
            return
        kept = tuple(part for part in self.design.parts if part.name != self.picked)
        self._edit(replace(self.design, parts=kept))
        self.picked = None

    def undo(self) -> None:
        """Back to the design before the last edit."""
        if len(self.history) > 1:
            self.undone.append(self.history.pop())
            self._still_picked()

    def redo(self) -> None:
        """The last edit undone, made again."""
        if self.undone:
            self.history.append(self.undone.pop())
            self._still_picked()

    def save(self) -> list[Path]:
        """Write the design, and draw each level's map from it: the files written."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(written(self.design, HEADING))
        drawn = maps(self.design)
        for level, image in drawn.items():
            image.save(self.path.parent / f"{level}.png")
        self.saved = self.design
        return [self.path, *(self.path.parent / f"{level}.png" for level in drawn)]

    def _edit(self, design: Design, is_drag: bool = False) -> None:
        """A new design: a drag's goes over the drag's last, so it's undone as one edit."""
        if is_drag and self.grab and self.history[-1] is not self.grab.start:
            self.history.pop()
        self.history.append(design)
        self.undone.clear()

    def _still_picked(self) -> None:
        """Nothing picked, if the picked part went with an undo or a redo."""
        if all(part.name != self.picked for part in self.design.parts):
            self.picked = None

    def _point_near(self, at: Point) -> int | None:
        """The index of the picked part's point nearest a place, if it's within reach."""
        if self.picked is None:
            return None
        points = corners(self.part(self.picked).shape)
        near = [(_apart(at, point), index) for index, point in enumerate(points)]
        apart, index = min(near, default=(math.inf, 0))
        return index if apart <= REACH else None


def nearest(design: Design, at: Point, level: str = "playfield") -> str | None:
    """The name of the part on ``level`` a place is over, or nearest it, if one's within
    reach."""
    near = [(_distance(at, part.shape), part.name) for part in design.parts if part.level == level]
    apart, name = min(near, default=(math.inf, None))
    return name if apart <= REACH else None


def _distance(at: Point, shape: Shape) -> float:
    """How far a place is from a shape: 0 over it, else from its middle."""
    return 0.0 if _is_over(at, shape) else _apart(at, _middle(shape))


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
    places = corners(shape) or (_middle(shape),)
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


def _middle(shape: Shape) -> Point:
    match shape:
        case Disc(at) | Box(at):
            return at
        case _:
            points = corners(shape)
            return sum(x for x, _ in points) / len(points), sum(y for _, y in points) / len(points)


def _is_over(at: Point, shape: Shape) -> bool:
    """Is a place over a shape: inside a wall's or a slingshot's outline, a pop or a box, on a
    ramp, or by a gate?"""
    match shape:
        case Polygon() | Box():
            return _within(at, shape.points if isinstance(shape, Polygon) else shape.corners())
        case Disc(middle, radius):
            return _apart(at, middle) <= radius
        case Strip(points, width):
            return _off_line(at, points) <= width / 2
        case Line(ends):
            return _off_line(at, ends) <= REACH


def _within(at: Point, outline: tuple[Point, ...]) -> bool:
    """Is a place inside an outline? (Counting the sides a line to its right crosses.)"""
    x, y = at
    sides = zip(outline, (*outline[1:], outline[0]), strict=True)
    crossed = [
        x < x1 + (y - y1) * (x2 - x1) / (y2 - y1)
        for (x1, y1), (x2, y2) in sides
        if (y1 > y) != (y2 > y)
    ]
    return sum(crossed) % 2 == 1


def _off_line(at: Point, points: tuple[Point, ...]) -> float:
    """How far a place is from a line through ``points``, in widths."""
    return min(_off_segment(at, a, b) for a, b in itertools.pairwise(points))


def _off_segment(at: Point, a: Point, b: Point) -> float:
    (px, py), (ax, ay), (bx, by) = world(at), world(a), world(b)
    length = (bx - ax) ** 2 + (by - ay) ** 2 or 1.0
    share = min(1.0, max(0.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / length))
    return math.hypot(px - ax - share * (bx - ax), py - ay - share * (by - ay))


def _apart(a: Point, b: Point) -> float:
    """How far apart two places are, in widths."""
    (ax, ay), (bx, by) = world(a), world(b)
    return math.hypot(ax - bx, ay - by)


def _with(design: Design, part: Part) -> Design:
    """The design with a part changed, in its place."""
    return replace(design, parts=tuple(part if p.name == part.name else p for p in design.parts))


def _unused(design: Design, kind: str) -> str:
    """A name for a new part of ``kind`` that no part has: ``pops_1``, ``pops_2``…"""
    taken = {part.name for part in design.parts}
    return next(f"{kind}_{n}" for n in range(1, len(taken) + 2) if f"{kind}_{n}" not in taken)


def _around(at: Point, offsets: tuple[tuple[float, float], ...]) -> tuple[Point, ...]:
    """Places round a place: ``offsets`` in widths from it."""
    x, y = at
    return tuple((x + ox, y + oy / 2) for ox, oy in offsets)


def _ends(at: Point, half: tuple[float, float]) -> tuple[Point, Point]:
    """Two places either side of a place, ``half`` (in widths) from it."""
    first, second = _around(at, ((-half[0], -half[1]), half))
    return first, second
