"""vukery's playground: a table's design, edited in 3D. ``vuk playground`` calls :func:`main`
with the game's folder (its entry point: ``vukery.playground``, named ``editor``)."""

from pathlib import Path


def main(game_dir: Path) -> int:
    """Open the editor on the game in ``game_dir``, until its window is closed."""
    from vukery_pg.window import edit

    return edit(game_dir)
