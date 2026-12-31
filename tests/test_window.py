"""The window: it opens on a game and draws the table. Skipped with no screen to draw on."""

import shutil
from pathlib import Path

import pytest
from vukery.testing import expect

COMETS = Path(__file__).parents[2] / "vukery" / "tests" / "table" / "comets_design.yaml"


@pytest.fixture
def window(tmp_path):
    try:
        import pyglet

        from vukery_pg.window import _open

        opened = _open(tmp_path)
    except Exception as error:  # noqa: BLE001 no display, or no OpenGL 3.3: whatever pyglet raises
        pytest.skip(f"no window here: {error}")
    yield pyglet, opened
    opened.close()


def describe_the_window():
    def it_keeps_its_handlers_and_draws_with_them(tmp_path, window):
        import gc

        from vukery_pg.window import attach

        _, opened = window
        attach(opened, tmp_path)
        gc.collect()
        opened.draw(0)
        opened.dispatch_pending_events()
        expect(opened.handlers.renderer.shown is not None).to_be(True)

    def it_draws_the_table_and_its_parts(tmp_path, window):
        from vukery_pg.drawing import Hud, Renderer
        from vukery_pg.session import Session
        from vukery_pg.window import Controls, _Handlers

        pyglet, opened = window
        (tmp_path / "assets" / "table").mkdir(parents=True)
        shutil.copy(COMETS, tmp_path / "assets" / "table" / "design.yaml")
        controls = Controls(Session(tmp_path), tmp_path, opened.get_size)
        handlers = _Handlers(opened, controls, Renderer(tmp_path), Hud())
        handlers.on_draw()
        handlers.on_key_press(pyglet.window.key.T, 0)
        handlers.on_draw()
        expect(handlers.renderer.parts is not None).to_be(True)
        expect(controls.camera.pitch > 89).to_be(True)

    def it_stays_open_once_when_closed_with_changes(tmp_path, window):
        from vukery_pg.drawing import Hud, Renderer
        from vukery_pg.session import Session
        from vukery_pg.window import Controls, _Handlers

        _, opened = window
        controls = Controls(Session(tmp_path), tmp_path, opened.get_size)
        controls.session.add("pops", (0.5, 0.5))
        handlers = _Handlers(opened, controls, Renderer(tmp_path), Hud())
        handlers.on_close()
        expect(controls.said).to_contain("close again to lose the changes")
