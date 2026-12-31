"""The editor's window, in pyglet: the table in 3D over the playfield's picture, and the mouse
and keys turned into edits (:mod:`vukery_pg.session`) and the camera's moves
(:mod:`vukery_pg.camera`).

- **Drag** a part to move it; a picked wall's, slingshot's, ramp's or gate's point to move just
  that point. **Right-drag** orbits, **shift and right-drag** (or the middle button) pans, and
  the **scroll wheel** zooms.
- **The palette** along the bottom (or **1 to 9**) chooses a part to add: a wall, a slingshot,
  a pop bumper, a target, a drop target, a rollover, a spinner, a gate or a ramp. It follows
  the mouse until a **click** on the playfield places it; **Esc** stops. **Delete** removes
  the picked part.
- **⌘Z** undoes, **⇧⌘Z** redoes (Ctrl on Linux). **⌘S** saves the design and draws its maps.
  **P** saves and plays the game in vuk me. **T** looks from straight above. **H** hides
  the help.

As vuk me's dashboard does, it imports pyglet only as the window opens, and keeps what pyglet
makes as ``Any``: the editing (:class:`Controls`) is plain Python, and specced without one.
"""

import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from vukery.table.design import Design, Point

from vukery_pg.camera import Camera
from vukery_pg.drawing import Hud, Renderer
from vukery_pg.geometry import LEVEL
from vukery_pg.palette import chosen
from vukery_pg.session import KINDS, Session

TITLE = "vuk playground"
LEFT, MIDDLE, RIGHT = 1, 2, 4  # pyglet's mouse buttons
SHIFT = 1                     # pyglet's shift key, among the modifiers
ORBIT = 0.3                   # degrees a pixel dragged
CLOSE_AGAIN = 3.0             # seconds: closing again this soon, with changes, loses them


def edit(game_dir: Path) -> int:
    """The editor, open on the game in ``game_dir`` until its window is closed."""
    import pyglet

    attach(_open(game_dir), game_dir)
    pyglet.app.run()
    return 0


def attach(window: Any, game_dir: Path) -> None:
    """The window's events handed to the editor's controls. pyglet holds the handlers it's
    given only weakly, so the window keeps them too: else they'd go at once, and nothing
    would draw."""
    controls = Controls(Session(game_dir), game_dir, window.get_size)
    window.handlers = _Handlers(window, controls, Renderer(game_dir), Hud())
    window.push_handlers(window.handlers)


class Controls:
    """The mouse and keys, as edits and the camera's moves: plain Python, for any window."""

    def __init__(self, session: Session, game_dir: Path, size: Any):
        self.session, self.game_dir, self.size = session, game_dir, size
        self.camera = Camera()
        self.mouse_at: Point | None = None
        self.placing: str | None = None
        self.grabbed_level = "playfield"
        self.is_helping = True
        self.said, self.said_at = "", 0.0

    def say(self, words: str) -> None:
        """Words in the status line, for a few seconds."""
        self.said, self.said_at = words, time.monotonic()

    def press(self, x: float, y: float, button: int) -> None:
        """A kind chosen from the palette; the chosen part placed; or a part taken: on the
        highest level with one under the mouse, else the playfield."""
        if button != LEFT:
            return
        if kind := chosen(x, y, self.size()[0]):
            self.choose(kind)
        elif self.placing:
            self._place(self.camera.on(x, y, self.size()))
        else:
            self._take(x, y)

    def choose(self, kind: str) -> None:
        """A kind of part chosen to place: shown under the mouse until it's placed."""
        self.placing = kind

    def shown(self) -> tuple[Design, str | None]:
        """The design to draw, and its part picked: with the part being placed, if any."""
        session = self.session
        if self.placing is None or self.mouse_at is None:
            return session.design, session.picked
        part = session.sketch(self.placing, self.mouse_at)
        return Design(session.design.outline, (*session.design.parts, part)), part.name

    def _take(self, x: float, y: float) -> None:
        for level, height in reversed(self._heights()):
            at = self.camera.on(x, y, self.size(), height)
            if at is not None and (self.session.press(at, level) or level == "playfield"):
                self.grabbed_level = level
                return

    def drag(self, x: float, y: float, moved: tuple[float, float], held: tuple[int, int]) -> None:
        """The mouse dragged ``moved`` pixels, with ``held`` its buttons and modifiers: the
        left button moves what's taken, the others the camera."""
        if held[0] & LEFT:
            height = dict(self._heights())[self.grabbed_level]
            if at := self.camera.on(x, y, self.size(), height):
                self.session.drag(at)
        else:
            self._turn(moved, held)
        self.hover(x, y)

    def _turn(self, moved: tuple[float, float], held: tuple[int, int]) -> None:
        """Shift and the right button (or the middle one) pans; the right one orbits."""
        (dx, dy), (buttons, modifiers) = moved, held
        if buttons & MIDDLE or (buttons & RIGHT and modifiers & SHIFT):
            step = self.camera.distance / max(1, self.size()[1])
            self.camera.pan(-dx * step, -dy * step)
        elif buttons & RIGHT:
            self.camera.orbit(dx * ORBIT, -dy * ORBIT)

    def hover(self, x: float, y: float) -> None:
        """Where the mouse is over the playfield: where a part's added."""
        self.mouse_at = self.camera.on(x, y, self.size())

    def key(self, name: str, is_accel: bool = False, is_shift: bool = False) -> None:
        """A key, by its name (``"1"``, ``"z"``, ``"delete"``); ``is_accel``: with ⌘ (Ctrl
        on Linux) held."""
        if name.isdigit() and name != "0" and not is_accel:
            self.choose(KINDS[int(name) - 1])
        elif is_accel:
            self._accel(name, is_shift)
        else:
            self._plain(name)

    def _accel(self, name: str, is_shift: bool) -> None:
        match name:
            case "z":
                self.session.redo() if is_shift else self.session.undo()
            case "s":
                self.save()
            case _:
                pass

    def _plain(self, name: str) -> None:
        plain = {
            "delete": self.session.remove,
            "p": self.play,
            "t": self.camera.top_down,
            "h": self._toggle_help,
            "escape": self._let_go,
        }
        plain.get(name, lambda: None)()

    def _toggle_help(self) -> None:
        self.is_helping = not self.is_helping

    def _let_go(self) -> None:
        self.session.picked, self.placing = None, None

    def save(self) -> None:
        written = self.session.save()
        self.say(f"saved {written[0].name}, drew {', '.join(p.name for p in written[1:])}")

    def play(self) -> None:
        """Saved, and played in vuk me, beside the editor."""
        self.save()
        command = [sys.executable, "-m", "vukery.cli", "-C", str(self.game_dir), "me"]
        subprocess.Popen(command)
        self.say("playing it in vuk me")

    def _place(self, at: Point | None) -> None:
        if self.placing is None or at is None:
            return
        self.say(f"added {self.session.add(self.placing, at)}")
        self.placing = None

    def _heights(self) -> list[tuple[str, float]]:
        """Each level, from the bottom up, and how high it is."""
        return [(level, index * LEVEL) for index, level in enumerate(self.session.design.levels)]


class _Handlers:
    """pyglet's events, handed to the controls; and each frame drawn."""

    def __init__(self, window: Any, controls: Controls, renderer: Renderer, hud: Hud):
        self.window, self.controls, self.renderer, self.hud = window, controls, renderer, hud
        self.names = _key_names()
        self.closing_at = 0.0

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int) -> None:
        self.controls.press(x, y, button)

    def on_mouse_drag(self, x: int, y: int, dx: int, dy: int, *held: int) -> None:
        buttons, modifiers = held
        self.controls.drag(x, y, (dx, dy), (buttons, modifiers))

    def on_mouse_release(self, x: int, y: int, button: int, modifiers: int) -> None:
        self.controls.session.release()

    def on_mouse_motion(self, x: int, y: int, dx: int, dy: int) -> None:
        self.controls.hover(x, y)

    def on_mouse_scroll(self, x: int, y: int, scroll_x: float, scroll_y: float) -> None:
        self.controls.camera.zoom(0.9**scroll_y)

    def on_key_press(self, symbol: int, modifiers: int) -> bool:
        from pyglet.window import key

        name = self.names.get(symbol, "")
        self.controls.key(name, bool(modifiers & key.MOD_ACCEL), bool(modifiers & SHIFT))
        return True                   # Escape too: it never closes the window

    def on_draw(self) -> None:
        controls = self.controls
        self.window.clear()
        self.renderer.show(*controls.shown())
        self.renderer.draw(self.window, controls.camera)
        self.hud.draw(self.window, controls)

    def on_close(self) -> bool:
        """Closed: unless the design's changed, when it's closed only if asked again soon."""
        import pyglet

        now = time.monotonic()
        if self.controls.session.is_changed and now - self.closing_at > CLOSE_AGAIN:
            self.closing_at = now
            self.controls.say("not saved: ⌘S to save it, or close again to lose the changes")
            return True               # handled: the window stays open
        self.window.close()
        pyglet.app.exit()
        return True


def _key_names() -> dict[int, str]:
    """pyglet's keys, by the names the controls know them by."""
    from pyglet.window import key

    digits = {getattr(key, f"_{n}"): str(n) for n in range(1, 10)}
    named = {key.BACKSPACE: "delete", key.DELETE: "delete", key.ESCAPE: "escape"}
    letters = {getattr(key, letter.upper()): letter for letter in "zspth"}
    return {**digits, **named, **letters}


def _open(game_dir: Path) -> Any:
    """The window, with a depth buffer, and smoothed edges if the graphics card has them."""
    import pyglet

    caption = f"{TITLE}: {game_dir.resolve().name}"
    for samples in (4, 0):
        config = pyglet.gl.Config(
            double_buffer=True,
            depth_size=24,
            sample_buffers=int(bool(samples)),
            samples=samples,
        )
        try:
            return pyglet.window.Window(1280, 860, caption=caption, resizable=True, config=config)
        except pyglet.window.NoSuchConfigException:
            continue
    return pyglet.window.Window(1280, 860, caption=caption, resizable=True)
