# vukery-pg: notes for agents

vukery-pg is vukery's playground: a table designed in 3D, in pyglet, for balls in `vuk me`.
It's a plugin: `vuk playground` (in vukery) finds it by its entry point, `vukery.playground`.
It edits a game's `assets/table/design.yaml`, whose format is vukery's
(`vukery/table/design.py`), and draws the maps with vukery's `vuk out` code
(`vukery/table/maps.py`). The format and the maps belong to vukery, and only the editor lives here.

Follow vukery's `AGENTS.md` (`../vukery/AGENTS.md`): its readable layout, Sandi Metz's rules,
`match`/`case`, questions for yes or no, pytest-describe and `expect`, Linux and macOS only.

- Everything but the window is plain Python, with no pyglet: the scene's shapes
  (`geometry.py`), the camera (`camera.py`) and the editing (`session.py`). Specs cover all of
  them without a window. `window.py` draws them and turns the mouse and keys into edits.
- vukery comes from its git `main`, as games take it, so a game can add vukery-pg
  (`uv add --dev --editable ../vukery-pg`) beside its own vukery. To work against vukery
  changes that aren't pushed yet, `uv pip install -e ../vukery` (the next `uv sync` puts
  `main`'s back).
- Run `uv run ruff check vukery_pg tests`, `uv run pyright` and `uv run pytest` before
  committing.
- The build notes are in `notes/`: `notes/PLAN.md`.
- The guide to the editor is vukery's `docs/tools/playground.md`: update it with each change
  to the controls, in a vukery release (a worktree off vukery's `main`, never the checkout
  beside this one). `docs/GUIDE.md` here only points to it.
