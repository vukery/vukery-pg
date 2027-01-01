"""The palette: a strip of square buttons down the window's left side, each with its icon
(:mod:`vukery_pg.icons`): the tools at the top, then the parts, then the info button. A tool
(M, R, S, O, E or U) says what a click or a drag does: move a part, rotate it, scale it, smooth
its corners, erase the stretch of a wall clicked, or put a rubber on a wall or post (or take it
off). A part (1 to 9, then 0) is added: a wall or a ramp is
drawn, a point at a time, and the others follow the mouse until a click places them. Over a
button, its name and key show beside it. Down the right side, the views to choose from
(:data:`vukery_pg.camera.VIEWS`). Plain Python: where the buttons go, and which one a pixel is
over."""

from dataclasses import dataclass

from vukery_pg.camera import VIEWS
from vukery_pg.fixtures import FIXTURES
from vukery_pg.handling import MODES
from vukery_pg.session import KINDS

NAMES = {
    "move": "Move",
    "rotate": "Rotate",
    "scale": "Scale",
    "smooth": "Smooth corners",
    "erase": "Erase a stretch of wall",
    "rubber": "Rubber on a wall or post, or off",
    "walls": "Wall",
    "slingshots": "Slingshot",
    "pops": "Pop bumper",
    "targets": "Target",
    "drop_targets": "Drop target",
    "rollovers": "Rollover",
    "spinners": "Spinner",
    "gates": "Gate",
    "ramps": "Ramp",
    "posts": "Post",
    "flippers": "Flipper",
    "ball_start": "Ball start (the shooter lane)",
    "drain": "Drain (the trough)",
    "info": "Keys, camera and saving",
}
KEYS = {
    "move": "M", "rotate": "R", "scale": "S", "smooth": "O", "erase": "E", "rubber": "U",
    "info": "I",
} | {kind: str(key % 10) for key, kind in enumerate(KINDS, start=1)}
LEFT_KINDS = (*MODES, *KINDS, *FIXTURES, "info")
VIEW_NAMES = {
    "front": "Front", "player": "Player", "top": "Top", "left": "Left", "right": "Right",
    "back": "Back", "plunge": "Plunge", "stop": "Stop",
}
PLAYING = ("plunge", "stop")  # under the views: the table played
SIZE, GAP = 40, 4             # pixels: a button's side, and between buttons
MARGIN, TOP, SPLIT = 8, 10, 16  # pixels: round the strip, above it, between tools and parts
WIDE = SIZE + 2 * MARGIN      # the strip's width: the help starts beyond it
VIEW_SIZE = (60, 30)          # pixels: a view's button, wide and high
VIEW_WIDE = VIEW_SIZE[0] + 2 * MARGIN   # the views' strip's width


@dataclass(frozen=True)
class Button:
    """A tool's or a part's button: its bottom left corner, in pixels."""

    kind: str
    x: float
    y: float
    size: tuple[float, float] = (SIZE, SIZE)

    @property
    def tip(self) -> str:
        """What shows beside it with the mouse over it: its name, and its key."""
        return f"{NAMES[self.kind]}   {KEYS.get(self.kind, '')}".strip()

    def is_under(self, x: float, y: float) -> bool:
        """Is the pixel at ``x``, ``y`` over the button?"""
        wide, high = self.size
        return self.x <= x <= self.x + wide and self.y <= y <= self.y + high


def buttons(height: float) -> list[Button]:
    """The buttons, top down, in a window ``height`` pixels high: the tools, the parts, and
    the info button; smaller, in a window too short for them all."""
    room = height - TOP - MARGIN - 3 * SPLIT
    side = max(16.0, min(SIZE, room / len(LEFT_KINDS) - GAP))
    top = height - TOP - side
    return [
        Button(kind, MARGIN, top - index * (side + GAP) - _split(index), (side, side))
        for index, kind in enumerate(LEFT_KINDS)
    ]


def view_buttons(width: float, height: float) -> list[Button]:
    """The views' buttons, top down the right side of a window ``width`` by ``height``."""
    high, x = VIEW_SIZE[1], width - VIEW_WIDE + MARGIN
    return [
        Button(name, x, height - TOP - high - index * (high + GAP) - SPLIT * (name in PLAYING),
               VIEW_SIZE)
        for index, name in enumerate((*VIEWS, *PLAYING))
    ]


def viewed(x: float, y: float, size: tuple[float, float]) -> str | None:
    """The view whose button the pixel at ``x``, ``y`` is over, in a window ``size``, if any."""
    hit = (button for button in view_buttons(*size) if button.is_under(x, y))
    return next((button.kind for button in hit), None)


def under(x: float, y: float, height: float) -> Button | None:
    """The button the pixel at ``x``, ``y`` is over, if any."""
    return next((button for button in buttons(height) if button.is_under(x, y)), None)


def chosen(x: float, y: float, height: float) -> str | None:
    """The tool or the part whose button the pixel at ``x``, ``y`` is over, if any."""
    button = under(x, y, height)
    return button.kind if button else None


def _split(index: int) -> int:
    """The gaps above a button: after the tools, the parts, and the game's fixtures."""
    after = (len(MODES), len(MODES) + len(KINDS), len(MODES) + len(KINDS) + len(FIXTURES))
    return SPLIT * sum(index >= gap for gap in after)
