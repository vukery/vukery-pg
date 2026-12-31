"""Drawing the palette (:mod:`vukery_pg.palette`), in pyglet: a dark strip down the left side,
a button for each tool and part with its icon (:mod:`vukery_pg.icons`), the chosen ones lit,
and the name and key of the one under the mouse beside it. pyglet's shapes are made as it's
laid out, and kept as ``Any``."""

from typing import Any

from vukery_pg.icons import ICONS, Mark
from vukery_pg.palette import GAP, SIZE, WIDE, buttons, under

PANEL = (24, 24, 30, 235)
BUTTON, CHOSEN, OVER = (46, 46, 56), (226, 120, 40), (70, 70, 84)
TIP = (14, 14, 18, 230)
PAD = 6                       # pixels between a button's edge and its icon


class Toolbox:
    """The palette, drawn: laid out again whenever the window's height changes."""

    def __init__(self, batch: Any, font: dict[str, Any]):
        import pyglet

        self.batch = batch
        self.groups = [pyglet.graphics.Group(order=order) for order in range(4)]
        rectangle = pyglet.shapes.Rectangle
        self.panel: Any = rectangle(0, 0, WIDE, 1, PANEL, batch=batch, group=self.groups[0])
        self.tip_back: Any = rectangle(0, 0, 1, 26, TIP, batch=batch, group=self.groups[2])
        self.tip: Any = pyglet.text.Label("", anchor_y="center", group=self.groups[3], **font)
        self.backs: list[Any] = []
        self.marks: list[Any] = []
        self.height: float | None = None

    def draw(self, height: float, lit: set[str | None], pointer: tuple[float, float]) -> None:
        """The strip, ``height`` pixels high, with the ``lit`` kinds lit, and the tip for the
        button under ``pointer``."""
        if height != self.height:
            self._lay_out(height)
        over = under(*pointer, height)
        for button, back in zip(buttons(height), self.backs, strict=True):
            back.color = CHOSEN if button.kind in lit else OVER if button == over else BUTTON
        self._tip(over)

    def _tip(self, over: Any) -> None:
        """The name and key of the button under the mouse, beside it: or nothing."""
        self.tip.visible = self.tip_back.visible = over is not None
        if over is not None:
            self.tip.text = over.tip
            middle = over.y + over.size[1] / 2
            self.tip.x, self.tip.y = WIDE + 2 * GAP + 8, middle
            self.tip_back.x, self.tip_back.y = WIDE + 2 * GAP, middle - 13
            self.tip_back.width = self.tip.content_width + 16

    def _lay_out(self, height: float) -> None:
        """Each button and its icon made again, where they go in a window this high."""
        import pyglet

        for shape in (*self.backs, *self.marks):
            shape.delete()
        self.panel.height, self.height = height, height
        laid = buttons(height)
        kept: dict[str, Any] = {"batch": self.batch, "group": self.groups[0]}
        self.backs = [pyglet.shapes.Rectangle(b.x, b.y, *b.size, BUTTON, **kept) for b in laid]
        pad = PAD * laid[0].size[0] / SIZE
        icons: dict[str, Any] = {"batch": self.batch, "group": self.groups[1]}
        self.marks = [
            _shape(pyglet, mark, (b.x + pad, b.y + pad, b.size[0] - 2 * pad), icons)
            for b in laid
            for mark in ICONS[b.kind]
        ]


Square = tuple[float, float, float]   # a square's bottom left corner, and its side: pixels


def _shape(pyglet: Any, mark: Mark, square: Square, kept: dict[str, Any]) -> Any:
    """A mark, drawn in a square: its bottom left corner and its side, in pixels."""
    x, y, side = square
    at = [value * side + (x if index % 2 == 0 else y) for index, value in enumerate(mark.at)]
    return _made(pyglet.shapes, mark, (at, side), kept | {"color": mark.colour})


def _made(shapes: Any, mark: Mark, placed: tuple[list[float], float], kept: dict[str, Any]) -> Any:
    """The pyglet shape for a mark: ``placed`` its places in pixels, and the square's side."""
    (at, side), thick = placed, mark.thickness * placed[1]
    match mark.shape:
        case "line":
            return shapes.Line(*at, thickness=thick, **kept)
        case "circle":
            return shapes.Circle(at[0], at[1], mark.at[2] * side, **kept)
        case "arc":
            return shapes.Arc(
                at[0], at[1], mark.at[2] * side, thickness=thick,
                start_angle=mark.at[3], angle=mark.at[4], **kept,
            )
        case _:
            return shapes.Polygon(*zip(at[::2], at[1::2], strict=True), **kept)
