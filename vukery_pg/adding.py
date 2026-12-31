"""Adding a part: a wall or a ramp drawn with the pen (:mod:`vukery_pg.pen`), a point at a
time; any other part placed with a click, following the mouse until then. Plain Python."""

from vukery.table.design import Part, Point, Shape

from vukery_pg.pen import DRAWN, Pen, landing
from vukery_pg.session import NEW, Session
from vukery_pg.shaping import snapped


class Adding:
    """The part being added, if one is: ``placing`` its kind, or the ``pen`` drawing it."""

    def __init__(self, session: Session):
        self.session = session
        self.placing: str | None = None
        self.pen: Pen | None = None

    @property
    def kind(self) -> str | None:
        """The kind of part being added, if one is."""
        return self.pen.kind if self.pen else self.placing

    def start(self, kind: str) -> None:
        """A part of ``kind`` to add: drawn, if it's a wall or a ramp, else placed."""
        self.placing, self.pen = (None, Pen(kind)) if kind in DRAWN else (kind, None)

    def stop(self) -> None:
        """Nothing being added."""
        self.placing, self.pen = None, None

    def sketched(self, at: Point | None) -> Part | None:
        """The part being added, as it would be with the mouse at ``at``: drawn to it, or
        under it."""
        session = self.session
        if self.pen is not None:
            shape = self.pen.shape(landing(at, session.design, session.grid) if at else None)
            return session.sketch(self.pen.kind, shape) if shape else None
        if self.placing is None or at is None:
            return None
        return session.sketch(self.placing, NEW[self.placing](snapped(at, session.grid)))

    def click(self, at: Point) -> str | None:
        """A click at ``at``: the part placed there; or the pen's point put down, or the wall
        closed on its first point. The name of the part added, if one was."""
        if self.placing is not None:
            return self._added(self.placing, NEW[self.placing](snapped(at, self.session.grid)))
        if self.pen is None:
            return None
        closed = self.pen.closed() if self.pen.is_closing(at) else None
        if closed:
            return self._added(self.pen.kind, closed)
        self.pen = self.pen.put(landing(at, self.session.design, self.session.grid))
        return None

    def finish(self) -> str | None:
        """The wall or the ramp being drawn, added, if it's a line yet: its name."""
        shape = self.pen.shape() if self.pen else None
        return self._added(self.pen.kind, shape) if self.pen and shape else None

    def back(self) -> bool:
        """The pen's last point taken back: False if it's not drawing."""
        if self.pen is None:
            return False
        self.pen = self.pen.back()
        return True

    def _added(self, kind: str, shape: Shape) -> str:
        self.stop()
        return self.session.put(kind, shape)
