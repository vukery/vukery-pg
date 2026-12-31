"""The game's own side of the table, beside the design: its flippers, ball start and drain,
edited with the mouse (:mod:`vukery_pg.fixturing`), and the table played with them
(:mod:`vukery_pg.playing`). Without a game's config, there's none of it, and it says why.
Plain Python.
"""

from pathlib import Path
from typing import Any

from vukery.table.design import Design

from vukery_pg.fixtures import Fixtures
from vukery_pg.fixturing import Fixturing
from vukery_pg.machine import layout
from vukery_pg.playing import Player, flip_keys
from vukery_pg.things import Things


class Game:
    def __init__(self, layout_: dict[str, Any] | None, why: str = ""):
        fixtures = Fixtures(layout_) if layout_ else None
        self.fixturing = Fixturing(fixtures, why)
        self.player = Player(fixtures) if fixtures else None

    @classmethod
    def load(cls, game_dir: Path) -> Game:
        """The game in ``game_dir``: its config read as vuk me reads it."""
        return cls(*layout(game_dir))

    @property
    def is_playing(self) -> bool:
        return self.player is not None and self.player.is_playing

    @property
    def is_changed(self) -> bool:
        fixtures = self.fixturing.fixtures
        return fixtures is not None and fixtures.is_changed

    def plunge(self, design: Design, pull: float | None = None) -> str:
        """The plunger let go (``pull`` of the way back, or as far as it was held): the table
        played from the design as it is now, if no ball's on it."""
        if self.player is None:
            return self.fixturing.why
        play = self.player.play
        if play is None or not play.table.balls:
            self.player.start(design)
        return self.player.plunge(pull)

    def key(self, name: str, is_down: bool, design: Design) -> str | None:
        """Space or a flipper's key, down or up: what to say, or None if it wasn't one."""
        player = self.player
        if player is None or (name != "space" and name not in self.flip_keys):
            return None
        if not player.is_playing:
            player.start(design)
        if name == "space":
            return self._plunger(is_down, design)
        player.flip(name, is_down)
        return ""

    def _plunger(self, is_down: bool, design: Design) -> str:
        """The plunger pulled back, or let go."""
        if is_down and self.player is not None:
            self.player.pull()
            return "pulling the plunger back: let go to plunge"
        return self.plunge(design)

    @property
    def flip_keys(self) -> list[str]:
        fixtures = self.fixturing.fixtures
        return list(flip_keys(fixtures.layout)) if fixtures else []

    def stop(self) -> bool:
        """Not played any more: was it?"""
        was = self.is_playing
        if self.player is not None:
            self.player.stop()
        return was

    def step(self, seconds: float) -> str:
        return self.player.step(seconds) if self.player else ""

    def save(self, game_dir: Path) -> Path | None:
        """The section saved, if it's changed: where."""
        fixtures = self.fixturing.fixtures
        return fixtures.save(game_dir) if fixtures and fixtures.is_changed else None

    def seen(self) -> Things:
        """What to draw of it: the flippers (swinging, while it's played), the ball start and
        the drain, and the balls."""
        fixtures = self.fixturing.fixtures
        if fixtures is None:
            return Things()
        made, play = fixtures.made, self.player.play if self.player else None
        flippers = play.table.flippers if play else made.flippers
        start, drain = (made.devices.get(fixtures.device(k) or "") for k in ("ball_start", "drain"))
        picked = self.fixturing.picked
        return Things(
            [(f.name, f.shape, f.angle) for f in flippers],
            _circle(start.rests if start else None), _circle(drain.mouth if drain else None),
            [(b.x, b.y) for b in play.table.balls] if play else [],
            picked[1] if picked else None,
        )


def _circle(spot: Any) -> tuple[float, float, float] | None:
    return (spot.x, spot.y, spot.radius) if spot is not None else None
