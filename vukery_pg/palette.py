"""The palette: a strip of square buttons down the window's left side, each with its icon
(:mod:`vukery_pg.icons`): the tools at the top, then the parts. A tool (M, R, S or O) says
what dragging does: move a part, rotate it, scale it, or smooth its corners. A part (1 to 9) is
added: a wall or a ramp is drawn, a point at a time, and the others follow the mouse until a
click places them. Over a button, its name and key show beside it. Plain Python: where the
buttons go, and which one a pixel is over."""

from dataclasses import dataclass

from vukery_pg.handling import MODES
from vukery_pg.session import KINDS

NAMES = {
    "move": "Move",
    "rotate": "Rotate",
    "scale": "Scale",
    "smooth": "Smooth corners",
    "walls": "Wall",
    "slingshots": "Slingshot",
    "pops": "Pop bumper",
    "targets": "Target",
    "drop_targets": "Drop target",
    "rollovers": "Rollover",
    "spinners": "Spinner",
    "gates": "Gate",
    "ramps": "Ramp",
}
KEYS = {"move": "M", "rotate": "R", "scale": "S", "smooth": "O"} | {
    kind: str(key) for key, kind in enumerate(KINDS, start=1)
}
SIZE, GAP = 40, 4             # pixels: a button's side, and between buttons
MARGIN, TOP, SPLIT = 8, 10, 16  # pixels: round the strip, above it, between tools and parts
WIDE = SIZE + 2 * MARGIN      # the strip's width: the help starts beyond it


@dataclass(frozen=True)
class Button:
    """A tool's or a part's button: its bottom left corner, in pixels."""

    kind: str
    x: float
    y: float

    @property
    def tip(self) -> str:
        """What shows beside it with the mouse over it: its name, and its key."""
        return f"{NAMES[self.kind]}   {KEYS[self.kind]}"

    def is_under(self, x: float, y: float) -> bool:
        """Is the pixel at ``x``, ``y`` over the button?"""
        return self.x <= x <= self.x + SIZE and self.y <= y <= self.y + SIZE


def buttons(height: float) -> list[Button]:
    """The buttons, top down, in a window ``height`` pixels high: the tools, then the parts."""
    kinds = (*MODES, *KINDS)
    return [
        Button(kind, MARGIN, height - TOP - SIZE - index * (SIZE + GAP) - _split(index))
        for index, kind in enumerate(kinds)
    ]


def under(x: float, y: float, height: float) -> Button | None:
    """The button the pixel at ``x``, ``y`` is over, if any."""
    return next((button for button in buttons(height) if button.is_under(x, y)), None)


def chosen(x: float, y: float, height: float) -> str | None:
    """The tool or the part whose button the pixel at ``x``, ``y`` is over, if any."""
    button = under(x, y, height)
    return button.kind if button else None


def _split(index: int) -> int:
    return SPLIT if index >= len(MODES) else 0
