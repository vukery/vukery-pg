"""The keys, by name, as the controls' edits and the camera's moves. Plain Python.

- **M**, **R**, **S**, **O**, **E** and **U** choose the tool: dragging a part moves it,
  rotates it or scales it; brushing over a wall's corners rounds them; a click on a wall erases
  the stretch between its two points either side; a click on a wall or a post puts a rubber on
  it, or takes it off.
- **1 to 9, then 0** choose a part to add; **Enter** finishes a wall or a ramp being drawn; **Esc**
  stops adding, and lets go of the picked part. **Delete** removes the picked part, or takes
  back the pen's last point.
- **G** snaps to the grid, or stops. **The arrows** orbit the table; **F** looks from the
  front, **T** from straight above.
- **⌘C**, **⌘X** and **⌘V** copy, cut and paste the picked part, pasted where the mouse is.
  **⇧H** flips it left for right, **⇧V** top for bottom.
- **Space** pulls the plunger back, and letting go plunges a ball from the ball start; the
  game's flipper keys (**Z** and **/**, say) flip, as in vuk me. **Esc** stops playing.
- **⌘Z** undoes, **⇧⌘Z** redoes (Ctrl on Linux); **⌘S** saves; **P** saves and plays.
  **I** opens the info panel (and Esc, or a click, closes it).
"""

from collections.abc import Callable
from typing import TYPE_CHECKING

from vukery_pg.saving import play, save
from vukery_pg.session import KINDS
from vukery_pg.shaping import GRID

if TYPE_CHECKING:
    from vukery_pg.window import Controls

ARROW = 10.0                  # degrees the arrows orbit
Action = Callable[["Controls"], object]
ACCEL: dict[tuple[str, bool], Action] = {
    ("z", False): lambda c: c.session.undo(),
    ("z", True): lambda c: c.session.redo(),
    ("s", False): save,
    ("c", False): lambda c: c.clipboard.copy(),
    ("x", False): lambda c: c.clipboard.cut(),
    ("v", False): lambda c: c.clipboard.paste(c.mouse_at),
}
SHIFTED: dict[str, Action] = {
    "h": lambda c: c.session.flip(is_across=True),
    "v": lambda c: c.session.flip(is_across=False),
}
PLAIN: dict[str, Action] = {
    "m": lambda c: c.choose("move"),
    "r": lambda c: c.choose("rotate"),
    "s": lambda c: c.choose("scale"),
    "o": lambda c: c.choose("smooth"),
    "e": lambda c: c.choose("erase"),
    "u": lambda c: c.choose("rubber"),
    "enter": lambda c: _finish(c),
    "delete": lambda c: _delete(c),
    "g": lambda c: _snap(c),
    "left": lambda c: c.camera.orbit(-ARROW, 0.0),
    "right": lambda c: c.camera.orbit(ARROW, 0.0),
    "up": lambda c: c.camera.orbit(0.0, ARROW),
    "down": lambda c: c.camera.orbit(0.0, -ARROW),
    "f": lambda c: c.camera.front(),
    "t": lambda c: c.camera.top_down(),
    "p": play,
    "i": lambda c: c.info(),
    "escape": lambda c: c.let_go(),
}


def pressed(controls: Controls, name: str, is_accel: bool, is_shift: bool) -> None:
    """A key, by its name (``"1"``, ``"z"``, ``"delete"``), with ⌘ (Ctrl on Linux) or shift
    held, or not."""
    if not is_accel and _played(controls, name):
        return
    if name.isdigit() and not is_accel:
        controls.choose(KINDS[(int(name) - 1) % 10])       # 0 is the tenth
        return
    if is_accel:
        action = ACCEL.get((name, is_shift))
    else:
        action = (SHIFTED.get(name) if is_shift else None) or PLAIN.get(name)
    if action is not None:
        action(controls)


def _snap(controls: Controls) -> None:
    """Snapping to the grid, or not, whichever it wasn't."""
    session = controls.session
    session.grid = None if session.grid else GRID
    controls.say("snapping to the grid" if session.grid else "not snapping")


def _played(controls: Controls, name: str) -> bool:
    """Was it the plunger's key, or a flipper's? (Then the table's played.)"""
    said = controls.game.key(name, True, controls.session.design)
    if said is not None:
        controls.say(said)
    return said is not None


def _finish(controls: Controls) -> None:
    """The wall or the ramp being drawn, added: if it's a line yet."""
    name = controls.adding.finish()
    controls.say(f"added {name}" if name else "put down two points or more, then Enter")


def _delete(controls: Controls) -> None:
    """The pen's last point taken back, drawing; else the picked flipper or part removed."""
    if not controls.adding.back() and not controls.game.fixturing.delete():
        controls.session.remove()
