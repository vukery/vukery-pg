"""Erasing a stretch of a wall: a click on a wall erases the stretch between its two points
either side of the click, and only that, one stretch a click. An open wall is left in two (or
one, or none, at its ends); a closed one is opened there. Plain Python.

A wall is erased as a rail (a ``Strip``), a line with a thickness:

- a drawn wall is one already;
- a wall drawn before walls were rails is an outline round its line, out along one side and
  back along the other, as thick at both ends: it's its line again, as thick;
- any other wall (one closed, or placed) is the line round its outline, a rail thick.

A slingshot is never erased. Lengths are in widths, where the table is two long.
"""

import itertools
import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from vukery.table.design import Design, Part, Point, Polygon, Shape, Strip

from vukery_pg.geometry import place, world
from vukery_pg.pen import RAIL

if TYPE_CHECKING:
    from vukery_pg.session import Session

REACH = 0.02                  # widths: this near a wall's line, a click is on it
THICKEST = 0.05               # widths: an outline thicker than this was never drawn round a line
EVEN = 0.001                  # widths: an outline's ends as thick as each other, to this

Spot = tuple[float, float]


@dataclass(frozen=True)
class Span:
    """A stretch of a wall: the wall, as a rail, and the index of the point it starts at."""

    part: Part
    rail: Strip
    index: int

    @property
    def stretch(self) -> Strip:
        """The stretch alone, as a rail."""
        return Strip(self.rail.points[self.index:self.index + 2], self.rail.width)

    def erased(self) -> list[Strip]:
        """What's left of the wall: either side of the stretch (a piece needs two points);
        or, round a closed one, the rest of it, opened."""
        points, index = self.rail.points, self.index
        if points[0] == points[-1]:
            pieces = [points[index + 1:] + points[1:index + 1]]
        else:
            pieces = [points[:index + 1], points[index + 1:]]
        return [Strip(piece, self.rail.width) for piece in pieces if len(piece) >= 2]


class Eraser:
    """The erase tool: a click erases the stretch of a wall under it."""

    def __init__(self, session: Session):
        self.session = session

    def click(self, at: Point, level: str = "playfield") -> str:
        """A click at a place on a level: the stretch there erased. What happened."""
        span = span_at(self.session.design, at, level)
        if span is None:
            return "click a wall between two of its points to erase that stretch"
        self.session.change(left(self.session.design, span.part.name, span.erased()))
        return f"erased a stretch of {span.part.name}"

    def sketched(self, at: Point | None, level: str = "playfield") -> Part | None:
        """The stretch a click at ``at`` would erase, erasing: shown over the wall, a little
        thicker."""
        is_erasing = self.session.mode == "erase"
        span = span_at(self.session.design, at, level) if is_erasing and at else None
        if span is None:
            return None
        stretch = span.stretch
        return replace(span.part, name="erasing", shape=replace(stretch, width=stretch.width * 1.8))


def span_at(design: Design, at: Point, level: str = "playfield") -> Span | None:
    """The stretch of a wall on a level whose line passes nearest a place, if one's near."""
    spans = [
        _nearest_span(part, rail, at)
        for part in design.parts
        if part.kind == "walls" and part.level == level and (rail := as_rail(part.shape))
    ]
    off, span = min(spans, key=lambda pair: pair[0], default=(math.inf, None))
    return span if off <= REACH else None


def as_rail(shape: Shape) -> Strip | None:
    """A wall as a rail: a drawn wall as it is, an outline drawn round a line as that line,
    any other outline as the line round it. None for any other shape."""
    match shape:
        case Strip():
            return shape
        case Polygon(points, posts=None):
            return _unrailed(points) or Strip((*points, points[0]), RAIL)
        case _:
            return None


def left(design: Design, name: str, pieces: list[Strip]) -> Design:
    """The design with the part named ``name`` left as ``pieces``: the first keeps its name,
    the others are named for its kind (``walls_2``…); with none, it's gone."""
    old = next(part for part in design.parts if part.name == name)
    design = replace(design, parts=tuple(part for part in design.parts if part.name != name))
    for index, shape in enumerate(pieces):
        taken = {part.name for part in design.parts}
        named = name if index == 0 else next(
            f"{old.kind}_{n}" for n in itertools.count(1) if f"{old.kind}_{n}" not in taken
        )
        design = replace(design, parts=(*design.parts, replace(old, name=named, shape=shape)))
    return design


def _nearest_span(part: Part, rail: Strip, at: Point) -> tuple[float, Span]:
    """How far a place is from the edge of a rail's nearest stretch, and that stretch."""
    spot, spots = world(at), [world(point) for point in rail.points]
    offs = [_off(a, b, spot) for a, b in itertools.pairwise(spots)]
    index = min(range(len(offs)), key=offs.__getitem__)
    return offs[index] - rail.width / 2, Span(part, rail, index)


def _unrailed(points: tuple[Point, ...]) -> Strip | None:
    """The line an outline was drawn round, out along one side of it and back along the
    other: None, if it wasn't (its ends not as thick as each other, or too thick)."""
    if len(points) < 4 or len(points) % 2:
        return None
    spots = [world(point) for point in points]
    pairs = list(zip(spots[: len(spots) // 2], reversed(spots), strict=False))
    first, last = (math.dist(*pairs[0]), math.dist(*pairs[-1]))
    if abs(first - last) > EVEN or first > THICKEST:
        return None
    line = tuple(place((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in pairs)
    return Strip(tuple((round(x, 6), round(y, 6)) for x, y in line), round(first, 4))


def _off(a: Spot, b: Spot, spot: Spot) -> float:
    """How far a spot is from the line from ``a`` to ``b``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = dx * dx + dy * dy
    share = 0.0 if size == 0 else ((spot[0] - a[0]) * dx + (spot[1] - a[1]) * dy) / size
    share = min(1.0, max(0.0, share))
    return math.dist(spot, (a[0] + dx * share, a[1] + dy * share))
