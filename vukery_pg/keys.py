"""The keys, by name, as the controls' edits and the camera's moves. Plain Python.

- **1 to 9** choose a part to add; **Esc** stops adding, and lets go of the picked part.
- **R** turns the picked part anticlockwise, **⇧R** clockwise: 15° at a time, snapping, else 1°.
  **=** and **-** make it bigger and smaller. **Delete** removes it.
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
SHIFTED: dict[str, Action] = {
    "r": lambda c: c.turn(-1),
}
PLAIN: dict[str, Action] = {
    "r": lambda c: c.turn(1),
    "equal": lambda c: c.resize(1),
    "minus": lambda c: c.resize(-1),
    "delete": lambda c: c.session.remove(),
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
    if is_accel:
        action = ACCEL.get((name, is_shift))
    else:
        action = SHIFTED.get(name) if is_shift else None
        action = action or PLAIN.get(name)
    if action is not None:
        action(controls)
