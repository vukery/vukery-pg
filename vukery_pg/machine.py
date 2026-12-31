"""The game's machine, as vuk me sees its table: its layout (``vukery.media.dashboard.layout``),
with its flippers and their keys, its ball devices, and the ``table:`` section vuk me plays
from. Made without starting the machine: its config read, and its devices made, as its start
would make them.
"""

from pathlib import Path
from typing import Any

from vukery.core.errors import VukeryError

ENVIRONMENT = "development"   # vuk me's: a simulated machine, with balls on its playfield


def layout(game_dir: Path) -> tuple[dict[str, Any] | None, str]:
    """The machine's layout, and nothing to say; or None, and why not."""
    if not (game_dir / "config").is_dir():
        return None, "no config/ here: flippers, the ball start and the drain need a game"
    try:
        return _made(game_dir), ""
    except (VukeryError, OSError, KeyError, ValueError) as error:
        return None, f"the game's config: {error}"


def _made(game_dir: Path) -> dict[str, Any]:
    from vukery.core.devices import create_devices
    from vukery.core.machine import Machine
    from vukery.media import dashboard

    machine = Machine.from_folder(game_dir, env=ENVIRONMENT, dashboard=True)
    try:
        machine.loop.run_until_complete(machine.platform.initialize())
        create_devices(machine)
        return dashboard.layout(machine)
    finally:
        machine.loop.close()
