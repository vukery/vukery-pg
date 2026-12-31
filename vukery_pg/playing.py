"""Playing the table in the playground, as vuk me plays it: vukery's table (``Play``) made from
the design as it is now (its maps drawn afresh, saved or not) and the game's section
(:mod:`vukery_pg.fixtures`). Plain Python.

With no game running to say so, every flipper is on and every rubber kicks, as in a game.
**Space** pulls the plunger back (the longer it's held, the harder, up to ``FULL`` seconds),
and letting go plunges: a ball's put at the ball start first, if there's none there. The
flippers flip on the game's own keys (``z`` and ``/``, say), as in vuk me. A ball rolling into
the drain, or another device's mouth, goes.
"""

import copy
import math
import tempfile
from pathlib import Path
from typing import Any

from vukery.core.yaml_values import mapping
from vukery.table.ball import RADIUS
from vukery.table.config import slopes
from vukery.table.design import Design
from vukery.table.maps import maps
from vukery.table.play import Play, from_layout

from vukery_pg.fixtures import Fixtures

FULL = 0.6                    # seconds the plunger's pulled back to pull it all the way
SLOWEST = 0.05                # seconds: a longer frame is played as this long


class Player:
    """The table being played, while it is."""

    def __init__(self, fixtures: Fixtures):
        self.fixtures = fixtures
        self.play: Play | None = None
        self.pulled = 0.0             # seconds the plunger's been held back
        self.is_pulling = False
        self.folder = Path(tempfile.mkdtemp(prefix="vukery-pg-"))

    @property
    def is_playing(self) -> bool:
        return self.play is not None

    def start(self, design: Design) -> None:
        """Played from the design as it is now, with no ball yet."""
        self.play = _played(design, self.fixtures, self.folder)

    def stop(self) -> None:
        self.play, self.is_pulling, self.pulled = None, False, 0.0

    def pull(self) -> None:
        """The plunger held back, from now."""
        self.is_pulling, self.pulled = True, 0.0

    def plunge(self, pull: float | None = None) -> str:
        """The plunger let go: pulled back ``pull`` of the way, or as far as it was held. A ball
        put at the ball start first, if there's none there. What happened."""
        play, strength = self.play, min(1.0, self.pulled / FULL) if pull is None else pull
        self.is_pulling, self.pulled = False, 0.0
        lane = None if play is None else _lane(play)
        if play is None or lane is None:
            return "the game has no ball start (a shooter lane): place one"
        if not any(math.dist((b.x, b.y), lane) < 4 * RADIUS for b in play.table.balls):
            play.table.add(*lane)
        play.plunge(strength)
        return f"plunged, {strength:.0%} of the way back"

    def flip(self, key: str, is_down: bool) -> bool:
        """A key down or up: a flipper's? (Then its flippers flip, or fall.)"""
        flips = flip_keys(self.fixtures.layout)
        if self.play is None or key not in flips:
            return False
        self.play.heard({"type": "switch", "name": flips[key], "state": int(is_down)})
        return True

    def step(self, seconds: float) -> str:
        """On by ``seconds``: what to say of it (a ball gone into the drain, say), if anything."""
        if self.play is None:
            return ""
        self.pulled += seconds if self.is_pulling else 0.0
        play, was = self.play, list(self.play.table.balls)
        play.step(min(seconds, SLOWEST) * play.setup.pace)
        gone = [ball for ball in was if ball not in play.table.balls]
        play.active.clear()                 # a device's switches free again, for the next ball
        return "   ".join(self._gone(ball.x, ball.y) for ball in gone)

    def _gone(self, x: float, y: float) -> str:
        """Where a ball that went from (x, y) went: the drain, or another device."""
        assert self.play is not None
        mouths = [(d.name, d.mouth) for d in self.play.setup.devices.values() if d.mouth]
        name = min(mouths, key=lambda pair: math.dist((x, y), (pair[1].x, pair[1].y)))[0]
        return "drained" if name == self.fixtures.device("drain") else f"into {name}"


def _played(design: Design, fixtures: Fixtures, folder: Path) -> Play:
    """vukery's table: the design's maps, drawn now, and the section; everything on."""
    section = copy.deepcopy(fixtures.section)
    layout = fixtures.layout | {"table": {
        "section": section, "is_vukerys": False, "levels": _levels(design, section, folder),
        "cache": str(folder),
    }}
    play = from_layout(layout)
    kicks = {rule for rule, _ in play.setup.parts.kicks.values()}
    play.rules = dict.fromkeys({*play.setup.follows.values(), *kicks}, True)
    return play


def _levels(design: Design, section: dict[str, Any], folder: Path) -> dict[str, Any]:
    """Each level the section names, its map drawn from the design now, in ``folder``."""
    drawn, levels = maps(design), dict[str, Any]()
    for level, slope in slopes(section).items():
        if level in drawn:
            path = folder / f"{level}.png"
            drawn[level].save(path)
            levels[level] = {"map": str(path), "slope": slope, "over": ""}
    return levels


def _lane(play: Play) -> tuple[float, float] | None:
    """Where the shooter lane keeps its ball, in widths."""
    rests = next((d.rests for d in play.setup.devices.values() if d.rests), None)
    return (rests.x, rests.y) if rests else None


def flip_keys(layout: dict[str, Any]) -> dict[str, str]:
    """The keys that hold a flipper's switch, and the switch: from the game's keyboard; or, as
    vuk me does, left and right shift, if it gives the flippers none."""
    flippers = [str(mapping(f).get("switch")) for f in layout.get("flippers", [])]
    keyboard = mapping(layout.get("keyboard"))
    held = {str(key): str(mapping(value).get("switch")) for key, value in keyboard.items()}
    found = {key: switch for key, switch in held.items() if switch in flippers}
    return found or dict(zip(("lshift", "rshift"), flippers, strict=False))
