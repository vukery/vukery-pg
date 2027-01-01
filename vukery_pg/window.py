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
  **E** tool erases the stretch of a wall clicked (:mod:`vukery_pg.erasing`), and its **ⓘ** opens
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
from vukery_pg.fixtures import FIXTURES
from vukery_pg.game import Game
from vukery_pg.geometry import LEVEL
from vukery_pg.handling import MODES
from vukery_pg.keys import pressed
from vukery_pg.overlay import pressed_over
from vukery_pg.rubbering import rubbered
from vukery_pg.session import Session

TITLE = "vuk playground"
LEFT, MIDDLE, RIGHT = 1, 2, 4  # pyglet's mouse buttons
SHIFT = 1                     # pyglet's shift key, among the modifiers
ORBIT = 0.3                   # degrees a pixel dragged
TICKS = 120                   # times a second the table's played on, while it's played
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
    import pyglet

    clock: Any = pyglet.clock
    clock.schedule_interval(window.handlers.tick, 1 / TICKS)


class Controls:
    """The mouse and keys, as edits and the camera's moves: plain Python, for any window."""

    def __init__(self, session: Session, game_dir: Path, size: Any):
        self.session, self.game_dir, self.size = session, game_dir, size
        self.camera = Camera()
        self.adding, self.clipboard = Adding(session), Clipboard(session)
        self.eraser = Eraser(session)
        self.game = Game.load(game_dir)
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
        if button != LEFT or pressed_over(self, (x / self.scale, y / self.scale)):
            return
        if self.game.fixturing.placing or self.adding.kind:
            self._put(self.camera.on(x, y, self.size()))
        elif self.session.mode in ("smooth", "erase", "rubber"):
            self._on_walls(x, y)
        else:
            self._take(x, y)

    def choose(self, kind: str) -> None:
        """A tool (:data:`vukery_pg.handling.MODES`); the info panel (``"info"``); or a kind
        of part to add: a wall or a ramp drawn with the pen, else a part placed with a click."""
        self.game.fixturing.placing = None
        if kind == "info":
            self.info()
        elif kind in FIXTURES:
            self.adding.stop()
            self.say(self.game.fixturing.choose(kind))
        elif kind in MODES:
            self.session.mode = kind
            self.adding.stop()
        else:
            self.adding.start(kind)

    def _put(self, at: Point | None) -> None:
        """The flipper, ball start or drain, or the part, being added: put down at a place."""
        if at and self.game.fixturing.placing:
            self.say(self.game.fixturing.click(at))
        elif at and (added := self.adding.click(at)):
            self.say(f"added {added}")

    def shown(self) -> tuple[Design, str | None]:
        """The design to draw, and its part picked: with the part being added, if any."""
        design = self.session.design
        part = self.adding.sketched(self.mouse_at) or self.eraser.sketched(self.mouse_at)
        if part is None:
            return design, self.session.picked
        return Design(design.outline, (*design.parts, part)), part.name

    def _on_walls(self, x: float, y: float) -> None:
        """The sharp corners under the mouse rounded, smoothing: on the highest level with
        any. Erasing, the stretch of a wall there erased; rubbering, a rubber put on the wall or
        post there, or taken off."""
        if self.session.mode in ("erase", "rubber"):
            at = self.camera.on(x, y, self.size())
            if at is not None:
                erasing = self.session.mode == "erase"
                self.say(self.eraser.click(at) if erasing else rubbered(self.session, at))
            return
        for level, height in reversed(self._heights()):
            at = self.camera.on(x, y, self.size(), height)
            if at is not None and self.session.smooth(at, level):
                return

    def _take(self, x: float, y: float) -> None:
        """A fixture taken, if one's under the mouse; else the part there, if any."""
        at = self.camera.on(x, y, self.size())
        if at and self.game.fixturing.press(at):
            self.session.picked = None
            return
        for level, height in reversed(self._heights()):
            at = self.camera.on(x, y, self.size(), height)
            if at is not None and (self.session.press(at, level) or level == "playfield"):
                self.grabbed_level = level
                return

    def drag(self, x: float, y: float, moved: tuple[float, float], held: tuple[int, int]) -> None:
        """The mouse dragged ``moved`` pixels, with ``held`` its buttons and modifiers: the
        left button moves what's taken, or smooths (brushing); else, and with the other
        buttons, the camera."""
        self.hover(x, y)
        if held[0] & LEFT and self.session.mode == "smooth":
            self._on_walls(x, y)
        elif held[0] & LEFT and self.game.fixturing.taken and self.mouse_at:
            self.game.fixturing.drag(self.mouse_at, self.session.mode)
        elif held[0] & LEFT and self.session.grab is not None:
            height = dict(self._heights())[self.grabbed_level]
            if at := self.camera.on(x, y, self.size(), height):
                self.session.drag(at)
        else:
            _turned(self.camera, (moved, held), self.size()[1])

    def hover(self, x: float, y: float) -> None:
        """Where the mouse is over the playfield: where a part's added."""
        self.mouse_at = self.camera.on(x, y, self.size())
        self.pointer = (x / self.scale, y / self.scale)

    def key(self, name: str, is_accel: bool = False, is_shift: bool = False) -> None:
        """A key, by its name (``"1"``, ``"z"``, ``"delete"``); ``is_accel``: with ⌘ (Ctrl
        on Linux) held. See :mod:`vukery_pg.keys`."""
        pressed(self, name, is_accel, is_shift)

    def key_up(self, name: str) -> None:
        """A key let go: the plunger's, or a flipper's."""
        if (said := self.game.key(name, False, self.session.design)) is not None:
            self.say(said)

    def info(self) -> None:
        """The info panel opened, or closed."""
        self.is_informing = not self.is_informing

    def let_go(self) -> None:
        """The info panel closed; else the playing stopped; else nothing picked, or being
        added."""
        if self.is_informing or self.game.stop():
            self.is_informing = False
            return
        self.session.picked = self.game.fixturing.picked = self.game.fixturing.placing = None
        self.adding.stop()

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
        self.controls.game.fixturing.let_go()

    def on_mouse_motion(self, x: int, y: int, dx: int, dy: int) -> None:
        self.controls.hover(x, y)

    def on_mouse_scroll(self, x: int, y: int, scroll_x: float, scroll_y: float) -> None:
        self.controls.camera.zoom(0.9**scroll_y)

    def on_key_press(self, symbol: int, modifiers: int) -> bool:
        from pyglet.window import key

        name = self.names.get(symbol, "")
        self.controls.key(name, bool(modifiers & key.MOD_ACCEL), bool(modifiers & SHIFT))
        return True                   # Escape too: it never closes the window

    def on_key_release(self, symbol: int, modifiers: int) -> None:
        self.controls.key_up(self.names.get(symbol, ""))

    def tick(self, seconds: float) -> None:
        """The table played on, while it's played: and what happened said."""
        if said := self.controls.game.step(seconds):
            self.controls.say(said)

    def on_draw(self) -> None:
        controls = self.controls
        self.window.clear()
        self.renderer.show(*controls.shown())
        self.renderer.show_things(controls.game.seen())
        is_moving = controls.adding.kind or controls.session.grab
        grid = controls.session.grid if is_moving else None     # shown only while it snaps
        self.renderer.draw(self.window, controls.camera, grid)
        self.hud.draw(self.window, controls)

    def on_close(self) -> bool:
        """Closed: unless the design's changed, when it's closed only if asked again soon."""
        import pyglet

        now = time.monotonic()
        is_changed = self.controls.session.is_changed or self.controls.game.is_changed
        if is_changed and now - self.closing_at > CLOSE_AGAIN:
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
    named |= {key.SPACE: "space", key.LSHIFT: "lshift", key.RSHIFT: "rshift"}
    named |= {key.SLASH: "/", key.PERIOD: ".", key.COMMA: ",", key.SEMICOLON: ";"}
    letters = {getattr(key, letter.upper()): letter for letter in "abcdefghijklmnopqrstuvwxyz"}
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
