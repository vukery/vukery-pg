"""The keys, by name, as the controls' edits and the camera's moves. Plain Python.

- **M**, **R** and **S** choose what dragging a part does: move it, rotate it, scale it.
- **1 to 9** choose a part to add; **Enter** finishes a wall or a ramp being drawn; **Esc**
  stops adding, and lets go of the picked part. **Delete** removes the picked part, or takes
  back the pen's last point.
- **G** snaps to the grid, or stops. **The arrows** orbit the table; **F** looks from the
  front, **T** from straight above.
- **⌘Z** undoes, **⇧⌘Z** redoes (Ctrl on Linux); **⌘S** saves; **P** saves and plays.
  **H** hides the help.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING

from vukery_pg.session import KINDS

if TYPE_CHECKING:
    from vukery_pg.window import Controls

ARROW = 10.0                  # degrees the arrows orbit
Action = Callable[["Controls"], object]
ACCEL: dict[tuple[str, bool], Action] = {
    ("z", False): lambda c: c.session.undo(),
    ("z", True): lambda c: c.session.redo(),
    ("s", False): lambda c: c.save(),
}
PLAIN: dict[str, Action] = {
    "m": lambda c: c.choose("move"),
    "r": lambda c: c.choose("rotate"),
    "s": lambda c: c.choose("scale"),
    "enter": lambda c: c.finish(),
    "delete": lambda c: c.delete(),
    "g": lambda c: c.snap(),
    "left": lambda c: c.camera.orbit(-ARROW, 0.0),
    "right": lambda c: c.camera.orbit(ARROW, 0.0),
    "up": lambda c: c.camera.orbit(0.0, ARROW),
    "down": lambda c: c.camera.orbit(0.0, -ARROW),
    "f": lambda c: c.camera.front(),
    "t": lambda c: c.camera.top_down(),
    "p": lambda c: c.play(),
    "h": lambda c: c.help(),
    "escape": lambda c: c.let_go(),
}


def pressed(controls: Controls, name: str, is_accel: bool, is_shift: bool) -> None:
    """A key, by its name (``"1"``, ``"z"``, ``"delete"``), with ⌘ (Ctrl on Linux) or shift
    held, or not."""
    if name.isdigit() and name != "0" and not is_accel:
        controls.choose(KINDS[int(name) - 1])
        return
    action = ACCEL.get((name, is_shift)) if is_accel else PLAIN.get(name)
    if action is not None:
        action(controls)
