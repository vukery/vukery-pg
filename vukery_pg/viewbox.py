"""Drawing the views (:func:`vukery_pg.palette.view_buttons`), in pyglet: a dark strip down the
right side, a labelled button for each view, the one the camera's at lit. pyglet's shapes are
made as it's laid out, and kept as ``Any``."""

from typing import Any

from vukery_pg.palette import VIEW_NAMES, VIEW_WIDE, view_buttons
from vukery_pg.toolbox import BUTTON, CHOSEN, OVER, PANEL


class Viewbox:
    """The views' strip, drawn: laid out again whenever the window's size changes."""

    def __init__(self, batch: Any, font: dict[str, Any]):
        import pyglet

        self.batch, self.font = batch, font
        self.groups = [pyglet.graphics.Group(order=order) for order in range(2)]
        self.panel: Any = pyglet.shapes.Rectangle(
            0, 0, VIEW_WIDE, 1, PANEL, batch=batch, group=self.groups[0],
        )
        self.backs: list[Any] = []
        self.labels: list[Any] = []
        self.size: tuple[float, float] | None = None

    def draw(self, size: tuple[float, float], lit: set[str | None], pointer: tuple[float, float]):
        """The strip in a window ``size`` (points), the ``lit`` buttons lit (the view the
        camera's at, and the plunger's while it's played), the one under ``pointer`` brighter."""
        if size != self.size:
            self._lay_out(size)
        for button, back in zip(view_buttons(*size), self.backs, strict=True):
            is_over = button.is_under(*pointer)
            back.color = CHOSEN if button.kind in lit else OVER if is_over else BUTTON

    def _lay_out(self, size: tuple[float, float]) -> None:
        import pyglet

        for shape in (*self.backs, *self.labels):
            shape.delete()
        self.size, (width, height) = size, size
        self.panel.x, self.panel.height = width - VIEW_WIDE, height
        laid = view_buttons(width, height)
        kept: dict[str, Any] = {"batch": self.batch, "group": self.groups[0]}
        self.backs = [pyglet.shapes.Rectangle(b.x, b.y, *b.size, BUTTON, **kept) for b in laid]
        self.labels = [
            pyglet.text.Label(
                VIEW_NAMES[b.kind], x=b.x + b.size[0] / 2, y=b.y + b.size[1] / 2,
                anchor_x="center", anchor_y="center", group=self.groups[1], **self.font,
            )
            for b in laid
        ]
