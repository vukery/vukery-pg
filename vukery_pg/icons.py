"""The palette's icons: each tool's and each part's, as marks on a square a unit across, from
its bottom left. Plain data, drawn by :mod:`vukery_pg.toolbox`. A part is drawn in the colours
its map paints it: rubber blue, a target yellow, a drop target magenta, a rollover cyan, a
spinner green, a gate green and red."""

from dataclasses import dataclass

Colour = tuple[int, int, int]
LIGHT: Colour = (228, 228, 238)
WALL: Colour = (150, 150, 162)
BLUE: Colour = (70, 120, 255)
YELLOW: Colour = (240, 205, 40)
MAGENTA: Colour = (226, 70, 200)
CYAN: Colour = (60, 215, 230)
GREEN: Colour = (70, 200, 95)
RED: Colour = (230, 70, 70)
RUBBER: Colour = (110, 110, 126)


@dataclass(frozen=True)
class Mark:
    """A mark: a ``"line"`` (x1, y1, x2, y2), a ``"circle"`` (x, y, radius), an ``"arc"`` (x, y,
    radius, from degrees, through degrees) or a ``"polygon"`` (x1, y1, x2, y2…), with
    ``thickness`` for a line's and an arc's width."""

    shape: str
    at: tuple[float, ...]
    colour: Colour = LIGHT
    thickness: float = 0.08


def _box(sides: tuple[float, float, float, float], colour: Colour) -> Mark:
    """A box: its left, bottom, right and top."""
    left, bottom, right, top = sides
    return Mark("polygon", (left, bottom, right, bottom, right, top, left, top), colour)


MOVE = (
    Mark("line", (0.5, 0.2, 0.5, 0.8)),
    Mark("line", (0.2, 0.5, 0.8, 0.5)),
    Mark("polygon", (0.5, 0.92, 0.37, 0.74, 0.63, 0.74)),
    Mark("polygon", (0.5, 0.08, 0.63, 0.26, 0.37, 0.26)),
    Mark("polygon", (0.08, 0.5, 0.26, 0.37, 0.26, 0.63)),
    Mark("polygon", (0.92, 0.5, 0.74, 0.63, 0.74, 0.37)),
)
ROTATE = (
    Mark("arc", (0.5, 0.5, 0.3, 30.0, 270.0)),
    Mark("polygon", (0.77, 0.3, 0.71, 0.13, 0.58, 0.34)),
)
SCALE = (
    Mark("line", (0.15, 0.85, 0.85, 0.85), thickness=0.05),
    Mark("line", (0.85, 0.85, 0.85, 0.15), thickness=0.05),
    _box((0.15, 0.15, 0.48, 0.48), LIGHT),
    Mark("line", (0.5, 0.5, 0.74, 0.74)),
    Mark("polygon", (0.84, 0.84, 0.62, 0.79, 0.79, 0.62)),
)
SMOOTH = (
    Mark("line", (0.2, 0.12, 0.2, 0.5), WALL, 0.12),
    Mark("arc", (0.5, 0.5, 0.3, 90.0, 90.0), LIGHT, 0.12),
    Mark("line", (0.5, 0.8, 0.88, 0.8), WALL, 0.12),
)
ERASE = (
    Mark("line", (0.1, 0.3, 0.34, 0.3), WALL, 0.14),           # a wall, a stretch of it gone
    Mark("line", (0.66, 0.3, 0.9, 0.3), WALL, 0.14),
    Mark("polygon", (0.38, 0.5, 0.62, 0.5, 0.78, 0.86, 0.54, 0.86), (236, 130, 150)),
    Mark("polygon", (0.38, 0.5, 0.62, 0.5, 0.54, 0.38, 0.30, 0.38), LIGHT),
)
INFO = (
    Mark("arc", (0.5, 0.5, 0.38, 0.0, 360.0), LIGHT, 0.08),
    Mark("circle", (0.5, 0.7, 0.06), LIGHT),
    Mark("line", (0.5, 0.25, 0.5, 0.56), LIGHT, 0.1),
)
FLIPPERS = (
    Mark("polygon", (0.12, 0.62, 0.22, 0.74, 0.88, 0.36, 0.84, 0.28), LIGHT),
    Mark("circle", (0.2, 0.66, 0.12), LIGHT),
    Mark("circle", (0.2, 0.66, 0.04), WALL),
)
BALL_START = (
    Mark("circle", (0.5, 0.3, 0.16), (60, 220, 120)),
    Mark("line", (0.5, 0.5, 0.5, 0.9), LIGHT, 0.08),
    Mark("polygon", (0.36, 0.76, 0.64, 0.76, 0.5, 0.94), LIGHT),
)
DRAIN = (
    Mark("arc", (0.5, 0.45, 0.32, 0.0, 360.0), RED, 0.1),
    Mark("circle", (0.5, 0.45, 0.12), (200, 200, 210)),
    Mark("line", (0.5, 0.95, 0.5, 0.66), LIGHT, 0.06),
)
WALLS = (
    Mark("line", (0.2, 0.12, 0.2, 0.72), WALL, 0.16),
    Mark("line", (0.2, 0.72, 0.85, 0.88), WALL, 0.16),
    Mark("circle", (0.2, 0.72, 0.08), WALL),
)
SLINGSHOTS = (
    Mark("polygon", (0.25, 0.85, 0.25, 0.18, 0.8, 0.12), WALL),
    Mark("line", (0.25, 0.85, 0.8, 0.12), BLUE, 0.1),
    Mark("circle", (0.25, 0.85, 0.09), WALL),               # its corners round its posts
    Mark("circle", (0.25, 0.18, 0.09), WALL),
    Mark("circle", (0.8, 0.12, 0.09), WALL),
)
POPS = (
    Mark("circle", (0.5, 0.5, 0.38), BLUE),
    Mark("circle", (0.5, 0.5, 0.24), LIGHT),
    Mark("circle", (0.5, 0.5, 0.11), BLUE),
)
TARGETS = (
    Mark("line", (0.2, 0.36, 0.8, 0.36), WALL, 0.06),
    _box((0.2, 0.42, 0.8, 0.6), YELLOW),
)
DROP_TARGETS = (
    _box((0.1, 0.38, 0.3, 0.62), MAGENTA),
    _box((0.4, 0.38, 0.6, 0.62), MAGENTA),
    _box((0.7, 0.38, 0.9, 0.62), MAGENTA),
)
ROLLOVERS = (
    Mark("line", (0.25, 0.1, 0.25, 0.9), WALL, 0.08),
    Mark("line", (0.75, 0.1, 0.75, 0.9), WALL, 0.08),
    _box((0.44, 0.22, 0.56, 0.78), CYAN),
)
SPINNERS = (
    Mark("line", (0.08, 0.5, 0.92, 0.5), WALL, 0.05),
    _box((0.2, 0.42, 0.8, 0.58), GREEN),
    Mark("circle", (0.08, 0.5, 0.06), WALL),
    Mark("circle", (0.92, 0.5, 0.06), WALL),
)
GATES = (
    _box((0.15, 0.5, 0.85, 0.64), GREEN),
    _box((0.15, 0.36, 0.85, 0.5), RED),
    Mark("polygon", (0.5, 0.92, 0.4, 0.76, 0.6, 0.76)),
)
RAMPS = (
    Mark("arc", (0.5, 0.05, 0.62, 35.0, 110.0), WALL, 0.05),
    Mark("arc", (0.5, 0.05, 0.47, 35.0, 110.0), LIGHT, 0.24),
    Mark("arc", (0.5, 0.05, 0.32, 35.0, 110.0), WALL, 0.05),
)
RUBBER_TOOL = (
    Mark("arc", (0.5, 0.5, 0.3, 0.0, 360.0), RUBBER, 0.16),   # a rubber ring, round a post
    Mark("circle", (0.5, 0.5, 0.12), LIGHT),
)
POSTS = (
    Mark("circle", (0.3, 0.5, 0.16), LIGHT),                    # bare
    Mark("circle", (0.72, 0.5, 0.2), RUBBER),                   # and with a rubber
    Mark("circle", (0.72, 0.5, 0.11), LIGHT),
)
ICONS: dict[str, tuple[Mark, ...]] = {
    "move": MOVE,
    "rotate": ROTATE,
    "scale": SCALE,
    "smooth": SMOOTH,
    "erase": ERASE,
    "rubber": RUBBER_TOOL,
    "info": INFO,
    "flippers": FLIPPERS,
    "ball_start": BALL_START,
    "drain": DRAIN,
    "walls": WALLS,
    "slingshots": SLINGSHOTS,
    "pops": POPS,
    "targets": TARGETS,
    "drop_targets": DROP_TARGETS,
    "rollovers": ROLLOVERS,
    "spinners": SPINNERS,
    "gates": GATES,
    "ramps": RAMPS,
    "posts": POSTS,
}
