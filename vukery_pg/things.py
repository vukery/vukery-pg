"""The game's flippers, ball start and drain, and the balls being played, as triangles: drawn
over the design's parts each frame, as they move. Plain Python, in widths (see
:mod:`vukery_pg.geometry`).
"""

import math
from dataclasses import dataclass, field

from vukery.table.ball import RADIUS
from vukery.table.flipper import FlipperShape

from vukery_pg.geometry import PICKED, Colour, Mesh, place

FLIPPER: Colour = (0.95, 0.95, 0.97, 1.0)
START: Colour = (0.2, 0.9, 0.45, 0.7)
DRAIN: Colour = (1.0, 0.15, 0.15, 0.8)
BALL: Colour = (0.8, 0.82, 0.86, 1.0)
FLIPPER_HIGH, FLAT = 0.04, 0.002   # widths: a flipper's height, and a circle's on the floor
ARC = 8                       # points round each end of a flipper


@dataclass
class Things:
    """What to draw: each flipper (its shape and its angle now), the ball start's and the
    drain's circles (x, y, radius), the balls (x, y), and which is picked, by its name."""

    flippers: list[tuple[str, FlipperShape, float]] = field(
        default_factory=list[tuple[str, FlipperShape, float]])
    start: tuple[float, float, float] | None = None
    drain: tuple[float, float, float] | None = None
    balls: list[tuple[float, float]] = field(default_factory=list[tuple[float, float]])
    picked: str | None = None


def things(shown: Things) -> Mesh:
    mesh = Mesh()
    for name, shape, angle in shown.flippers:
        colour = PICKED if name == shown.picked else FLIPPER
        mesh.prism(_bat(shape, angle), 0.0, FLIPPER_HIGH, colour)
    for circle, colour in ((shown.start, START), (shown.drain, DRAIN)):
        if circle is not None:
            mesh.prism(_round(circle[:2], circle[2], 24), 0.0, FLAT, colour)
    for ball in shown.balls:
        mesh.prism(_round(ball, RADIUS, 16), 0.0, 2 * RADIUS, BALL)
    return mesh


def _bat(shape: FlipperShape, angle: float) -> list[tuple[float, float]]:
    """A flipper's outline at ``angle`` (radians): round its base, then round its tip."""
    (px, py), length = shape.pivot, shape.length
    tip = (px + length * math.cos(angle), py + length * math.sin(angle))
    base = [_on((px, py), shape.base, angle + math.pi / 2 + math.pi * i / ARC)
            for i in range(ARC + 1)]
    end = [_on(tip, shape.tip, angle - math.pi / 2 + math.pi * i / ARC) for i in range(ARC + 1)]
    return [place(*spot) for spot in (*base, *end)]


def _round(at: tuple[float, float], radius: float, sides: int) -> list[tuple[float, float]]:
    return [place(*_on(at, radius, math.tau * i / sides)) for i in range(sides)]


def _on(at: tuple[float, float], radius: float, turn: float) -> tuple[float, float]:
    return at[0] + radius * math.cos(turn), at[1] + radius * math.sin(turn)
