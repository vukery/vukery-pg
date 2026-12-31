"""The palette, along the bottom of the window: a button for each kind of part, and one for
each mode. Choosing a part (clicking it, or its key, 1 to 9) adds one: a wall or a ramp is
drawn, a point at a time, and the others follow the mouse until a click places them. A mode
(M, R or S) says what dragging a part does. Plain Python: where the buttons go, and which one
a pixel is over."""

from dataclasses import dataclass

from vukery_pg.handling import MODES
from vukery_pg.session import KINDS

NAMES = {
    "walls": "wall",
    "slingshots": "slingshot",
    "pops": "pop bumper",
    "targets": "target",
    "drop_targets": "drop target",
    "rollovers": "rollover",
    "spinners": "spinner",
    "gates": "gate",
    "ramps": "ramp",
}
BOTTOM, HIGH = 34, 28         # pixels: the buttons' bottom edge, above the status line; tall
MARGIN, GAP, WIDEST = 10, 4, 120
SPLIT = 24                    # pixels between the parts and the modes
KEYS = {"move": "M", "rotate": "R", "scale": "S"}


@dataclass(frozen=True)
class Button:
    """A kind of part's button: its key and words, and where it is, in pixels."""

    kind: str
    words: str
    x: float
    width: float

    def is_under(self, x: float, y: float) -> bool:
        """Is the pixel at ``x``, ``y`` over the button?"""
        return self.x <= x <= self.x + self.width and BOTTOM <= y <= BOTTOM + HIGH


def buttons(width: float) -> list[Button]:
    """The buttons, left to right, as wide as fits a window ``width`` pixels across."""
    each = min(WIDEST, (width - 2 * MARGIN - SPLIT) / (len(KINDS) + len(MODES)) - GAP)
    parts = [
        Button(kind, f"{key} {NAMES[kind]}", MARGIN + (key - 1) * (each + GAP), each)
        for key, kind in enumerate(KINDS, start=1)
    ]
    after = MARGIN + len(KINDS) * (each + GAP) + SPLIT
    modes = [
        Button(mode, f"{KEYS[mode]} {mode}", after + index * (each + GAP), each)
        for index, mode in enumerate(MODES)
    ]
    return parts + modes


def chosen(x: float, y: float, width: float) -> str | None:
    """The kind whose button the pixel at ``x``, ``y`` is over, if any."""
    return next((b.kind for b in buttons(width) if b.is_under(x, y)), None)
