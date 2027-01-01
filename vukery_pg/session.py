"""Editing a table's design: picking a part, dragging it or one of its points, adding and
removing parts, undoing, and saving the design with the maps vuk out draws from it. Plain
Python, no pyglet: the window turns the mouse and keys into these.

A design never changes: each edit makes a new one, kept in the history, so undoing is going
back to the one before. A drag is one edit, however far it goes.
"""

import itertools
import math
import shutil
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
from vukery.table.rubber import outline

from vukery_pg.geometry import world
from vukery_pg.handling import Drag, handled
from vukery_pg.shaping import GRID, apart, corners, middle, mirrored, moved, snapped
from vukery_pg.smoothing import smoothed

REACH = 0.03                  # widths: this near a part or a point, a press takes it
HEADING = "The table's design: vuk playground and vuk out draw its maps from it."
# a new part of each kind, round where it's put: its places, in widths from the mouse
POST = ((-0.01, -0.03), (0.01, -0.03), (0.01, 0.03), (-0.01, 0.03))
SLING = ((-0.04, 0.1), (-0.04, -0.02), (0.04, -0.06))   # its posts: its face first to last
POSTS = 0.0185                # widths: a ¾" post's radius, on a 20¼" playfield
NEW: dict[str, Callable[[Point], Shape]] = {
    "walls": lambda at: Polygon(_around(at, POST)),
    "slingshots": lambda at: Polygon(_around(at, SLING), POSTS),
    "pops": lambda at: Disc(at, 0.04),
    "targets": lambda at: Box(at, 0.05, 0.012, 270.0),
    "drop_targets": lambda at: Box(at, 0.05, 0.012, 270.0),
    "rollovers": lambda at: Box(at, 0.024, 0.048, 270.0),
    "spinners": lambda at: Box(at, 0.08, 0.012, 270.0),
    "gates": lambda at: Line(_ends(at, (0.05, 0.0)), 0.01, 90.0),
    "ramps": lambda at: Strip(_ends(at, (0.0, 0.15)), 0.11),
    "posts": lambda at: Disc(at, POSTS),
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
        self.mode = "move"            # what a drag does: see vukery_pg.handling
        self.kept: list[Path] = []    # the maps kept, the first save, before it drew its own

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
        """Take what's at a place on a level: a point of the part that's picked (moving), or
        the nearest part there, which is picked. None, and nothing picked, if nothing's
        there."""
        point = self._point_near(at) if self.mode == "move" else None
        name = self.picked if point is not None else nearest(self.design, at, level)
        self.picked = name
        self.grab = Grab(name, point, self.design, at) if name else None
        return name

    def drag(self, to: Point) -> None:
        """What's taken, moved, turned or scaled (as the mode says) for the mouse gone from
        where it took it to ``to``: one edit, however far."""
        if self.grab is None:
            return
        grab = self.grab
        old = next(part for part in grab.start.parts if part.name == grab.name)
        shape = handled(old.shape, Drag(grab.at, to, grab.point), self.mode, self.grid)
        shape = moved(shape, 0.0, 0.0, None)                    # kept on the table
        self._edit(_with(grab.start, replace(old, shape=shape)), is_drag=True)

    def smooth(self, at: Point, level: str = "playfield") -> str | None:
        """The sharp corners near a place on a level rounded, as one edit: the name of the
        part they're on (picked), if there were any."""
        found = smoothed(self.design, at, level)
        if found:
            self.change(*found)
        return found[1] if found else None

    def flip(self, is_across: bool) -> None:
        """The picked part flipped round its middle: left for right, or top for bottom."""
        if self.picked is not None:
            part = self.part(self.picked)
            shape = moved(mirrored(part.shape, is_across), 0.0, 0.0, None)
            self._edit(_with(self.design, replace(part, shape=shape)))

    def release(self) -> None:
        """Let go of what's taken."""
        self.grab = None

    def add(self, kind: str, at: Point, level: str = "playfield") -> str:
        """A new part of ``kind`` at a place (on the grid), named for its kind and picked."""
        return self.put(kind, NEW[kind](snapped(at, self.grid)), level)

    def put(self, kind: str, shape: Shape, level: str = "playfield") -> str:
        """A new part of ``kind``, of ``shape``, named for its kind and picked."""
        return self.copy_of(self.sketch(kind, shape, level), shape)

    def copy_of(self, part: Part, shape: Shape) -> str:
        """A new part like ``part`` (its kind, level and rubber), of ``shape``: named for its
        kind, and picked."""
        new = replace(self.sketch(part.kind, shape, part.level), is_rubber=part.is_rubber)
        self.change(replace(self.design, parts=(*self.design.parts, new)), new.name)
        return new.name

    def sketch(self, kind: str, shape: Shape, level: str = "playfield") -> Part:
        """The part :meth:`put` would add, not added: to show where it would go. On the
        table, and a ramp on a level of its own."""
        name = _unused(self.design, kind)
        on_table = moved(shape, 0.0, 0.0, None)
        return Part(name, kind, name if kind == "ramps" else level, on_table)

    def remove(self) -> None:
        """The picked part, taken away."""
        if self.picked is None:
            return
        kept = tuple(part for part in self.design.parts if part.name != self.picked)
        self._edit(replace(self.design, parts=kept))
        self.picked = None

    def change(self, design: Design, picked: str | None = None) -> None:
        """A new design, as one edit, with the part named ``picked`` picked (None: none)."""
        self._edit(design)
        self.picked = picked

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
        """Write the design, and draw each level's map from it: the files written. Saved the
        first time, the maps there were not drawn from a design (painted by hand, say), so
        each is kept first, beside it: ``kept`` says where."""
        drawn = maps(self.design)
        table = self.path.parent
        self.kept = [] if self.path.exists() else kept(table, list(drawn))
        table.mkdir(parents=True, exist_ok=True)
        self.path.write_text(written(self.design, HEADING))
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
        near = [(apart(at, point), index) for index, point in enumerate(points)]
        gap, index = min(near, default=(math.inf, 0))
        return index if gap <= REACH else None


def kept(table: Path, levels: list[str]) -> list[Path]:
    """Each level's map in ``table``, if it's there, copied beside it to keep: as
    ``playfield.hand.png``, or ``playfield.hand.2.png`` if that's taken. The copies."""
    copies: list[Path] = []
    for map_ in (table / f"{level}.png" for level in levels if (table / f"{level}.png").exists()):
        names = (f"{map_.stem}.hand{'' if n == 1 else f'.{n}'}.png" for n in itertools.count(1))
        copy = next(table / name for name in names if not (table / name).exists())
        shutil.copy2(map_, copy)
        copies.append(copy)
    return copies


def nearest(design: Design, at: Point, level: str = "playfield") -> str | None:
    """The name of the part on ``level`` a place is over, or nearest it, if one's within
    reach."""
    near = [(_distance(at, part.shape), part.name) for part in design.parts if part.level == level]
    gap, name = min(near, default=(math.inf, None))
    return name if gap <= REACH else None


def _distance(at: Point, shape: Shape) -> float:
    """How far a place is from a shape: 0 over it, else from its middle."""
    return 0.0 if _is_over(at, shape) else apart(at, middle(shape))


def _is_over(at: Point, shape: Shape) -> bool:
    """Is a place over a shape: inside a wall's or a slingshot's outline, a pop or a box, on a
    ramp, or by a gate?"""
    match shape:
        case Polygon() | Box():                                 # a slingshot's, round its posts
            return _within(at, outline(shape) if isinstance(shape, Polygon) else shape.corners())
        case Disc(middle, radius):
            return apart(at, middle) <= radius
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
