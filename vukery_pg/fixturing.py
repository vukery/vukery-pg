"""The mouse on the game's flippers, ball start and drain (:mod:`vukery_pg.fixtures`): one
chosen from the palette is put down with a click (the ball start and the drain move there);
pressed, one is picked, and dragging it moves it, turns it or scales it, as the mode says, as a
part is. Plain Python.
"""

import copy
import math
from typing import Any

from vukery.table.design import Point

from vukery_pg.fixtures import Fixtures, Handle
from vukery_pg.geometry import world


class Fixturing:
    """What's picked and taken of the fixtures, and what's being put down."""

    def __init__(self, fixtures: Fixtures | None, why: str):
        self.fixtures, self.why = fixtures, why
        self.placing: str | None = None
        self.picked: Handle | None = None
        self.taken: tuple[Point, dict[str, Any]] | None = None   # where, and as it was

    def choose(self, kind: str) -> str:
        """A fixture chosen, to put down: or why it can't be."""
        self.placing = kind if self.fixtures else None
        return "" if self.fixtures else self.why

    def click(self, at: Point) -> str:
        """The fixture being put down, put down at a place: what happened."""
        assert self.fixtures is not None and self.placing is not None
        said, self.placing = self.fixtures.place(self.placing, at), None
        return said

    def press(self, at: Point) -> bool:
        """A press at a place: was it on a fixture? (Then it's picked, and taken.)"""
        handle = self.fixtures.near(at) if self.fixtures else None
        self.picked = handle
        if handle is None or self.fixtures is None:
            self.taken = None
            return False
        self.taken = (at, copy.deepcopy(self.fixtures.settings(handle)))
        return True

    def drag(self, to: Point, mode: str) -> None:
        """What's taken moved to ``to``, turned or scaled, from where it was taken."""
        if self.taken is None or self.picked is None or self.fixtures is None:
            return
        took, was = self.taken
        settings = self.fixtures.settings(self.picked)
        settings.clear()
        settings.update(copy.deepcopy(was))                  # each drag from as it was taken
        _handled(self.fixtures, self.picked, (_middle(was, took), took, to), mode)

    def let_go(self) -> None:
        self.taken = None

    def delete(self) -> bool:
        """The picked flipper taken away: was there one?"""
        if self.fixtures is None or self.picked is None:
            return False
        gone = self.fixtures.remove(self.picked)
        self.picked = None if gone else self.picked
        return gone


def _handled(fixtures: Fixtures, handle: Handle, drag: tuple[Point, Point, Point], mode: str):
    """A fixture moved, turned or scaled, as the mode says, for the mouse gone from ``took``
    to ``to``: round its ``middle``."""
    middle, took, to = drag
    match mode:
        case "rotate":
            fixtures.turn(handle, _angle(middle, to) - _angle(middle, took))
        case "scale":
            apart = math.dist(world(took), world(middle)) or 1.0
            fixtures.stretch(handle, math.dist(world(to), world(middle)) / apart)
        case _:
            fixtures.move(handle, _moved(middle, took, to))


def _middle(settings: dict[str, Any], took: Point) -> Point:
    """What a fixture turns and scales round: its pivot or mouth, else where it was taken."""
    at = settings.get("pivot", settings.get("mouth"))
    return (float(at[0]), float(at[1])) if at else took


def _angle(middle: Point, at: Point) -> float:
    (mx, my), (x, y) = world(middle), world(at)
    return math.degrees(math.atan2(y - my, x - mx))


def _moved(middle: Point, took: Point, to: Point) -> Point:
    return middle[0] + to[0] - took[0], middle[1] + to[1] - took[1]
