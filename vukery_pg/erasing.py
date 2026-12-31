"""Erasing a stretch of a drawn wall: a click on the wall where the stretch starts, and a
click where it stops. What's between goes: an open wall is left in two (or one, or none, if
the stretch reached an end), a closed one opened there. Plain Python.

Only a drawn wall, a rail (a ``Strip``), can be cut: a solid wall is an outline, with nothing
to cut it along. Lengths along a rail are in widths, where the table is two long.
"""

import itertools
import math
from dataclasses import replace
from typing import TYPE_CHECKING

from vukery.table.design import Design, Part, Point, Strip

from vukery_pg.geometry import place, world

if TYPE_CHECKING:
    from vukery_pg.session import Session

SCRAP = 0.005                 # widths: a piece left shorter than this goes too
REACH = 0.02                  # widths: this near a drawn wall's line, a click is on it

Spot = tuple[float, float]


class Eraser:
    """The erase tool's two clicks: where, on which drawn wall, the stretch starts; then where
    it stops, and it's gone."""

    def __init__(self, session: Session):
        self.session = session
        self.start: tuple[str, float] | None = None     # the wall's name, and how far along

    def click(self, at: Point, level: str = "playfield") -> str:
        """A click at a place on a level: the stretch started, or erased. What happened."""
        rail = rail_at(self.session.design, at, level)
        if rail is None or not isinstance(rail.shape, Strip):
            self.start = None
            return "click a drawn wall where the stretch to erase starts (solid walls can't be cut)"
        gone = along(rail.shape, at)
        if self.start is None or self.start[0] != rail.name:
            self.start = (rail.name, gone)
            return f"erasing {rail.name} from there: click where the stretch stops"
        return self._erase(rail.name, cut(rail.shape, self.start[1], gone))

    def _erase(self, name: str, pieces: list[Strip]) -> str:
        self.session.change(left(self.session.design, name, pieces))
        self.start = None
        return f"erased a stretch of {name}"

    def sketched(self, at: Point | None) -> Part | None:
        """The stretch that would go, to the mouse at ``at``: shown over the wall."""
        if self.start is None or at is None:
            return None
        rail = self.session.part(self.start[0])
        if not isinstance(rail.shape, Strip):
            return None
        stretch = piece(rail.shape, self.start[1], along(rail.shape, at))
        return replace(rail, name="erasing", shape=replace(stretch, width=stretch.width * 1.8))

    def stop(self) -> None:
        self.start = None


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


def rail_at(design: Design, at: Point, level: str = "playfield") -> Part | None:
    """The drawn wall on a level whose line passes nearest a place, if one's near enough."""
    near = [
        (_off(part.shape, at) - part.shape.width / 2, part)
        for part in design.parts
        if part.kind == "walls" and part.level == level and isinstance(part.shape, Strip)
    ]
    off, nearest = min(near, key=lambda pair: pair[0], default=(math.inf, None))
    return nearest if off <= REACH else None


def along(rail: Strip, at: Point) -> float:
    """How far along a rail, in widths, its line passes nearest a place."""
    spot, lengths = world(at), _lengths(rail.points)
    found = (_nearest(a, b, spot) for a, b in itertools.pairwise(_spots(rail.points)))
    return min(
        ((off, lengths[index] + gone) for index, (off, gone) in enumerate(found)),
        key=lambda pair: pair[0],
    )[1]


def piece(rail: Strip, start: float, end: float) -> Strip:
    """The stretch of a rail from ``start`` to ``end``, widths along it."""
    spots, lengths = _spots(rail.points), _lengths(rail.points)
    low, high = sorted((start, end))
    inside = [spot for spot, length in zip(spots, lengths, strict=True) if low < length < high]
    ends = (_spot_at(spots, lengths, low), *inside, _spot_at(spots, lengths, high))
    return Strip(tuple(place(*spot) for spot in ends), rail.width)


def cut(rail: Strip, start: float, end: float) -> list[Strip]:
    """What's left of a rail with the stretch from ``start`` to ``end`` gone: a closed rail
    (its ends together) opened, the rest of it going on round past its first point."""
    low, high = sorted((start, end))
    total = _lengths(rail.points)[-1]
    if rail.points[0] == rail.points[-1]:
        round_ = piece(rail, high, total).points + piece(rail, 0.0, low).points[1:]
        pieces = [Strip(round_, rail.width)]
    else:
        pieces = [piece(rail, 0.0, low), piece(rail, high, total)]
    return [kept for kept in pieces if _length(kept.points) >= SCRAP]


def _off(rail: Strip, at: Point) -> float:
    spot = world(at)
    return min(_nearest(a, b, spot)[0] for a, b in itertools.pairwise(_spots(rail.points)))


def _nearest(a: Spot, b: Spot, spot: Spot) -> tuple[float, float]:
    """How far a spot is from the line from ``a`` to ``b``, and how far along it is nearest."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = math.hypot(dx, dy)
    gone = 0.0 if size == 0 else ((spot[0] - a[0]) * dx + (spot[1] - a[1]) * dy) / size
    gone = min(size, max(0.0, gone))
    ux, uy = (dx / size, dy / size) if size else (0.0, 0.0)
    return math.dist(spot, (a[0] + ux * gone, a[1] + uy * gone)), gone


def _spot_at(spots: list[Spot], lengths: list[float], at: float) -> Spot:
    """The spot ``at`` widths along the line through ``spots``."""
    for (a, b), (from_, to) in zip(itertools.pairwise(spots), itertools.pairwise(lengths)):
        if at <= to or to == lengths[-1]:
            share = 0.0 if to == from_ else (at - from_) / (to - from_)
            return a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share
    return spots[-1]


def _spots(points: tuple[Point, ...]) -> list[Spot]:
    return [world(point) for point in points]


def _lengths(points: tuple[Point, ...]) -> list[float]:
    """How far along the line each point is."""
    return list(itertools.accumulate(
        (math.dist(a, b) for a, b in itertools.pairwise(_spots(points))), initial=0.0,
    ))


def _length(points: tuple[Point, ...]) -> float:
    return _lengths(points)[-1]
