"""Copying, cutting and pasting parts. Plain Python."""

from vukery.table.design import Part, Point

from vukery_pg.session import Session
from vukery_pg.shaping import middle, moved, snapped

BESIDE = (0.03, 0.015)        # a paste with the mouse off the table: this far from the copied


class Clipboard:
    """The part copied (or cut) last, to paste."""

    def __init__(self, session: Session):
        self.session = session
        self.copied: Part | None = None

    def copy(self) -> str | None:
        """The picked part, copied: its name, if one's picked."""
        session = self.session
        self.copied = session.part(session.picked) if session.picked else self.copied
        return session.picked

    def cut(self) -> str | None:
        """The picked part, copied and removed: its name, if one's picked."""
        name = self.copy()
        self.session.remove()
        return name

    def paste(self, at: Point | None) -> str | None:
        """A copy of the part copied, its middle at ``at`` (on the grid), or beside the
        original: picked, and its name."""
        if self.copied is None:
            return None
        kind, shape, level = self.copied.kind, self.copied.shape, self.copied.level
        was = middle(shape)
        to = snapped(at, self.session.grid) if at else (was[0] + BESIDE[0], was[1] + BESIDE[1])
        return self.session.put(kind, moved(shape, to[0] - was[0], to[1] - was[1], None), level)
