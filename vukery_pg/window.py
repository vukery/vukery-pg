"""The editor's window, in pyglet: the table in 3D over the playfield's picture, and the mouse
and keys turned into edits (:mod:`vukery_pg.session`) and the camera's moves
(:mod:`vukery_pg.camera`).

- **Drag** a part to move it, rotate it or scale it, as the mode says: **M**, **R** or **S**,
  or its button. Moving, a picked wall's, slingshot's, ramp's or gate's point moves alone.
  It snaps to the grid, shown while it moves. **Drag** where there's no part (or
  **right-drag**) orbits, **shift and drag** (or the middle button) pans, and the **scroll
  wheel** zooms: a trackpad needs no second button.
- **The palette** down the left (or **1 to 9**) chooses a part to add
  (:mod:`vukery_pg.adding`): a wall or a ramp is drawn a point at a time, and finished with
  **Enter**; the others follow the mouse until a **click** places them. **Esc** stops. Its
  **E** tool erases a stretch of a drawn wall (:mod:`vukery_pg.erasing`), and its **ⓘ** opens
  the info panel. **The views** down the right move the camera to where they say.
- The keys (:mod:`vukery_pg.keys`) remove the picked part, snap or don't, move the camera,
  undo, save and play.

As vuk me's dashboard does, it imports pyglet only as the window opens, and keeps what pyglet
makes as ``Any``: the editing (:class:`Controls`) is plain Python, and specced without one.
"""

import time
from pathlib import Path
from typing import Any

from vukery.table.design import Design, Point

from vukery_pg.adding import Adding
from vukery_pg.camera import Camera
from vukery_pg.clipboard import Clipboard
from vukery_pg.drawing import Hud, Renderer
from vukery_pg.erasing import Eraser
from vukery_pg.geometry import LEVEL
from vukery_pg.handling import MODES
from vukery_pg.keys import pressed
from vukery_pg.palette import chosen, viewed
from vukery_pg.session import Session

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
    controls.scale = getattr(window, "scale", 1.0)
    window.handlers = _Handlers(window, controls, Renderer(game_dir), Hud())
    window.push_handlers(window.handlers)


class Controls:
    """The mouse and keys, as edits and the camera's moves: plain Python, for any window."""

    def __init__(self, session: Session, game_dir: Path, size: Any):
        self.session, self.game_dir, self.size = session, game_dir, size
        self.camera = Camera()
        self.adding = Adding(session)
        self.clipboard = Clipboard(session)
        self.eraser = Eraser(session)
        self.mouse_at: Point | None = None
        self.pointer: tuple[float, float] = (0.0, 0.0)    # in points, as the palette's laid out
        self.scale, self.grabbed_level = 1.0, "playfield"  # scale: pixels a point (Retina: 2)
        self.is_informing = False   # the info panel open
        self.said, self.said_at = "", 0.0

    def say(self, words: str) -> None:
        """Words in the status line, for a few seconds."""
        self.said, self.said_at = words, time.monotonic()

    def press(self, x: float, y: float, button: int) -> None:
        """A mode or a part chosen from the palette; the part being added placed, or the pen's
        point put down; or a part taken: on the highest level with one under the mouse, else
        the playfield."""
        if button != LEFT or self._chose(x / self.scale, y / self.scale):
            return
        if self.adding.kind:
            at = self.camera.on(x, y, self.size())
            self._added(self.adding.click(at) if at else None)
        elif self.session.mode in ("smooth", "erase"):
            self._on_walls(x, y)
        else:
            self._take(x, y)

    def _chose(self, x: float, y: float) -> bool:
        """Was the press, at ``x``, ``y`` in points, on what's over the table: the info panel
        (closed, wherever it was), a view, or the palette?"""
        width, height = self.size()
        if self.is_informing:
            self.is_informing = False
        elif view := viewed(x, y, (width / self.scale, height / self.scale)):
            self.camera.view(view)
        elif kind := chosen(x, y, height / self.scale):
            self.choose(kind)
        else:
            return False
        return True

    def choose(self, kind: str) -> None:
        """A tool (:data:`vukery_pg.handling.MODES`); the info panel (``"info"``); or a kind
        of part to add: a wall or a ramp drawn with the pen, else a part placed with a click."""
        self.eraser.stop()
        if kind == "info":
            self.info()
        elif kind in MODES:
            self.session.mode = kind
            self.adding.stop()
        else:
            self.adding.start(kind)

    def shown(self) -> tuple[Design, str | None]:
        """The design to draw, and its part picked: with the part being added, if any."""
        design = self.session.design
        part = self.adding.sketched(self.mouse_at) or self.eraser.sketched(self.mouse_at)
        if part is None:
            return design, self.session.picked
        return Design(design.outline, (*design.parts, part)), part.name

    def finish(self) -> None:
        """The wall or the ramp being drawn, added: if it's a line yet."""
        name = self.adding.finish()
        self.say(f"added {name}" if name else "put down two points or more, then Enter")

    def delete(self) -> None:
        """The pen's last point taken back, drawing; else the picked part removed."""
        if not self.adding.back():
            self.session.remove()

    def _added(self, name: str | None) -> None:
        if name:
            self.say(f"added {name}")

    def _on_walls(self, x: float, y: float) -> None:
        """The sharp corners under the mouse rounded, smoothing: on the highest level with
        any. Erasing, the stretch of a drawn wall started there, or erased."""
        if self.session.mode == "erase":
            at = self.camera.on(x, y, self.size())
            self.say(self.eraser.click(at) if at else "")
            return
        for level, height in reversed(self._heights()):
            at = self.camera.on(x, y, self.size(), height)
            if at is not None and self.session.smooth(at, level):
                return

    def _take(self, x: float, y: float) -> None:
        for level, height in reversed(self._heights()):
            at = self.camera.on(x, y, self.size(), height)
            if at is not None and (self.session.press(at, level) or level == "playfield"):
                self.grabbed_level = level
                return

    def drag(self, x: float, y: float, moved: tuple[float, float], held: tuple[int, int]) -> None:
        """The mouse dragged ``moved`` pixels, with ``held`` its buttons and modifiers: the
        left button moves what's taken, or smooths (brushing); else, and with the other
        buttons, the camera."""
        if held[0] & LEFT and self.session.mode == "smooth":
            self._on_walls(x, y)
        elif held[0] & LEFT and self.session.grab is not None:
            height = dict(self._heights())[self.grabbed_level]
            if at := self.camera.on(x, y, self.size(), height):
                self.session.drag(at)
        else:
            _turned(self.camera, (moved, held), self.size()[1])
        self.hover(x, y)

    def hover(self, x: float, y: float) -> None:
        """Where the mouse is over the playfield: where a part's added."""
        self.mouse_at = self.camera.on(x, y, self.size())
        self.pointer = (x / self.scale, y / self.scale)

    def key(self, name: str, is_accel: bool = False, is_shift: bool = False) -> None:
        """A key, by its name (``"1"``, ``"z"``, ``"delete"``); ``is_accel``: with ⌘ (Ctrl
        on Linux) held. See :mod:`vukery_pg.keys`."""
        pressed(self, name, is_accel, is_shift)

    def info(self) -> None:
        """The info panel opened, or closed."""
        self.is_informing = not self.is_informing

    def let_go(self) -> None:
        """The info panel closed; else nothing picked, being added or being erased."""
        if self.is_informing:
            self.is_informing = False
            return
        self.session.picked = None
        self.adding.stop()
        self.eraser.stop()

    def _heights(self) -> list[tuple[str, float]]:
        """Each level, from the bottom up, and how high it is."""
        return [(level, index * LEVEL) for index, level in enumerate(self.session.design.levels)]


def _turned(camera: Camera, dragged: tuple[tuple[float, float], tuple[int, int]], high: int):
    """The camera moved for the mouse dragged ``(dx, dy)`` with ``(buttons, modifiers)`` held,
    in a window ``high`` pixels: with shift (or the middle button) it pans; else it orbits."""
    (dx, dy), (buttons, modifiers) = dragged
    if buttons & MIDDLE or modifiers & SHIFT:
        step = camera.distance / max(1, high)
        camera.pan(-dx * step, -dy * step)
    else:
        camera.orbit(dx * ORBIT, -dy * ORBIT)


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
        is_moving = controls.adding.kind or controls.session.grab
        grid = controls.session.grid if is_moving else None     # shown only while it snaps
        self.renderer.draw(self.window, controls.camera, grid)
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
    named |= {key.ENTER: "enter", key.RETURN: "enter"}
    named |= {key.LEFT: "left", key.RIGHT: "right", key.UP: "up", key.DOWN: "down"}
    letters = {getattr(key, letter.upper()): letter for letter in "zsptfhrgmocxvei"}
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
