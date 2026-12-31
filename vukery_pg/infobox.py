"""Drawing the info panel (:data:`vukery_pg.telling.INFO`), in pyglet: over everything, the
table dimmed behind it, until a click or Esc closes it."""

from typing import Any

from vukery_pg.telling import INFO

DIM = (0, 0, 0, 150)
PANEL = (28, 28, 36, 245)
PAD = 24                      # points round the words


class Infobox:
    """The info panel, in the middle of the window."""

    def __init__(self, batch: Any, font: dict[str, Any]):
        import pyglet

        behind, front = pyglet.graphics.Group(order=8), pyglet.graphics.Group(order=9)
        rectangle = pyglet.shapes.Rectangle
        self.dim: Any = rectangle(0, 0, 1, 1, DIM, batch=batch, group=behind)
        self.panel: Any = rectangle(0, 0, 1, 1, PANEL, batch=batch, group=behind)
        larger: dict[str, Any] = font | {"font_size": 12}
        self.words: Any = pyglet.text.Label(
            INFO, multiline=True, width=680, anchor_y="top", group=front, **larger,
        )

    def draw(self, size: tuple[float, float], is_shown: bool) -> None:
        """Shown, or not, in a window ``size`` points."""
        for shape in (self.dim, self.panel, self.words):
            shape.visible = is_shown
        if not is_shown:
            return
        (width, height), words = size, self.words
        self.dim.width, self.dim.height = width, height
        wide, high = words.content_width + 2 * PAD, words.content_height + 2 * PAD
        self.panel.x, self.panel.y = (width - wide) / 2, (height - high) / 2
        self.panel.width, self.panel.height = wide, high
        words.x, words.y = self.panel.x + PAD, self.panel.y + high - PAD
