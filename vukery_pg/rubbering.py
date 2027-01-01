"""Rubbers: a wall or a post with a rubber on it is livelier, a ball coming off it at 0.8 of its
speed into it (a bare one, 0.45), and vuk out paints it navy. The rubber tool puts one on the
wall or post clicked, or takes it off. Plain Python."""

from dataclasses import replace

from vukery.table.design import Design, Point

from vukery_pg.session import Session, nearest

RUBBERED = ("walls", "posts")  # the kinds a rubber goes on


def rubbered(session: Session, at: Point, level: str = "playfield") -> str:
    """A rubber put on the wall or post at a place on a level, or taken off, as one edit
    (picked): what happened, or that there's none there."""
    design = session.design
    takes = Design(design.outline, tuple(p for p in design.parts if p.kind in RUBBERED))
    name = nearest(takes, at, level)
    if name is None:
        return ""
    part = session.part(name)
    changed = replace(part, is_rubber=not part.is_rubber)
    parts = tuple(changed if p.name == name else p for p in design.parts)
    session.change(replace(design, parts=parts), name)
    return f"{name}: {'rubber' if changed.is_rubber else 'bare'}"
