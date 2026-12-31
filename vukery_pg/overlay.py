"""A press on what's drawn over the table, in points: the info panel (a press anywhere closes
it), the views and the plunger's buttons down the right, or the palette down the left. Plain
Python."""

from typing import TYPE_CHECKING

from vukery_pg.palette import chosen, viewed

if TYPE_CHECKING:
    from vukery_pg.window import Controls


def pressed_over(controls: Controls, at: tuple[float, float]) -> bool:
    """Was a press, ``at`` in points, on what's over the table? (Then it's done.)"""
    width, height = controls.size()
    size = (width / controls.scale, height / controls.scale)
    if controls.is_informing:
        controls.is_informing = False
    elif view := viewed(*at, size):
        _view(controls, view)
    elif kind := chosen(*at, size[1]):
        controls.choose(kind)
    else:
        return False
    return True


def _view(controls: Controls, name: str) -> None:
    """A view chosen: the camera moved; or the plunger let go, or the playing stopped."""
    match name:
        case "plunge":
            controls.say(controls.game.plunge(controls.session.design, 1.0))
        case "stop":
            controls.game.stop()
        case _:
            controls.camera.view(name)
