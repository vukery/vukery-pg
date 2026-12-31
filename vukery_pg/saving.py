"""Saving the design, and playing it: what the keys ⌘S and P do. Plain Python, but for the
game it starts, in vuk me, beside the editor."""

import subprocess
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vukery_pg.window import Controls


def save(controls: Controls) -> None:
    """The design saved, and its maps drawn: and the status line says what it wrote."""
    written = controls.session.save()
    kept = ", ".join(path.name for path in controls.session.kept)
    drew = f"saved {written[0].name}, drew {', '.join(p.name for p in written[1:])}"
    table = controls.game.save(controls.game_dir)
    drew += f", and the flippers, ball start and drain in {table.name}" if table else ""
    controls.say(f"{drew} (the maps there before kept as {kept})" if kept else drew)


def play(controls: Controls) -> None:
    """Saved, and played in vuk me, beside the editor."""
    save(controls)
    command = [sys.executable, "-m", "vukery.cli", "-C", str(controls.game_dir), "me"]
    subprocess.Popen(command)
    controls.say("playing it in vuk me")
