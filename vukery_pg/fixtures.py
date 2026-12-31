"""What the game's ``table:`` section places, that the design doesn't: its flippers, where its
ball starts (its shooter lane's ball) and its drain (its trough's mouth). It's the section vuk
me plays from and its F3 saves, in ``config/environments/development.yaml``: set in either, it's
set in both. Plain Python.

Places are fractions of the playfield, as in the section; vukery's table works in widths, two
to the table's length.
"""

import copy
import itertools
import math
from pathlib import Path
from typing import Any

from vukery.core.yaml_values import mapping
from vukery.media.table_file import table_file, write_table
from vukery.table.play import table_section
from vukery.table.setup import Setup, setup

from vukery_pg.geometry import world

FIXTURES = ("flippers", "ball_start", "drain")
LENGTH = 2.0                  # widths: the table's length
LEFT = {"length": 0.15, "rest": -30.0, "up": 30.0}      # a new flipper, left of the middle
RIGHT = {"length": 0.15, "rest": 210.0, "up": 150.0}    # and right of it
SHORTEST, LONGEST = 0.05, 0.3   # widths: a flipper's length
REACH = 0.03                  # widths: this near a flipper or a circle, a press takes it

Handle = tuple[str, str]      # ("flippers" or "devices", its name)


class Fixtures:
    """The section, being edited."""

    def __init__(self, layout: dict[str, Any]):
        self.layout = layout
        self.section = copy.deepcopy(table_section(layout))
        self.saved = copy.deepcopy(self.section)

    @property
    def is_changed(self) -> bool:
        return self.section != self.saved

    @property
    def made(self) -> Setup:
        """What vukery's table makes of the section: the flippers and devices, in widths."""
        return setup(self.section, self.layout, LENGTH)

    def device(self, kind: str) -> str | None:
        """The ball device a fixture is: the shooter lane (a mechanical eject) for the ball
        start, the one tagged trough or drain for the drain."""
        for found in (mapping(d) for d in self.layout.get("ball_devices", [])):
            tags = set(found.get("tags", ()))
            is_it = found.get("is_mechanical_eject") if kind == "ball_start" else tags & {
                "trough", "drain"}
            if is_it:
                return str(found["name"])
        return None

    def place(self, kind: str, at: tuple[float, float]) -> str:
        """A flipper put down at a place, or the ball start or the drain moved there: what
        happened."""
        if kind == "flippers":
            has_flippers = bool(self.layout.get("flippers"))
            return f"added {self._new_flipper(at)}" if has_flippers else "the game has no flippers"
        device = self.device(kind)
        if device is None:
            return f"the game has no {'shooter lane' if kind == 'ball_start' else 'trough'}"
        self.move(("devices", device), at)
        return f"moved {device} ({kind.replace('_', ' ')})"

    def near(self, at: tuple[float, float]) -> Handle | None:
        """The flipper, or the ball start's or drain's circle, nearest a place, if it's near."""
        spot, made = world(at), self.made
        found = [(_off_flipper(f.shape, spot), ("flippers", f.name)) for f in made.flippers]
        found += [
            (math.dist(spot, (circle.x, circle.y)) - circle.radius, ("devices", name))
            for name, d in made.devices.items()
            if name in (self.device("ball_start"), self.device("drain"))
            and (circle := d.rests or d.mouth)
        ]
        off, handle = min(found, key=lambda pair: pair[0], default=(math.inf, None))
        return handle if off <= REACH else None

    def settings(self, handle: Handle) -> dict[str, Any]:
        """A flipper's or a device's settings, to change: made, if the section hasn't any."""
        group = self.section.setdefault(handle[0], {})
        group[handle[1]] = dict(mapping(group.get(handle[1])))
        return group[handle[1]]

    def move(self, handle: Handle, at: tuple[float, float]) -> None:
        """A flipper's pivot, or a device's mouth, moved to a place."""
        key = "pivot" if handle[0] == "flippers" else "mouth"
        self.settings(handle)[key] = [round(at[0], 4), round(at[1], 4)]

    def turn(self, handle: Handle, degrees: float) -> None:
        """A flipper turned on its pivot, at rest and up alike."""
        if handle[0] == "flippers":
            shape = self._shape(handle[1])
            settings = self.settings(handle)
            settings["rest"] = round(shape.rest + degrees, 1)
            settings["up"] = round(shape.up + degrees, 1)

    def stretch(self, handle: Handle, times: float) -> None:
        """A flipper longer or shorter, or the drain's circle bigger or smaller."""
        if handle[0] == "flippers":
            longer = self._shape(handle[1]).length * times
            self.settings(handle)["length"] = round(min(LONGEST, max(SHORTEST, longer)), 4)
        elif (device := self.made.devices.get(handle[1])) and device.mouth:
            self.settings(handle)["radius"] = round(max(0.01, device.mouth.radius * times), 4)

    def remove(self, handle: Handle) -> bool:
        """A flipper taken away: was it one? (The ball start and the drain stay.)"""
        if handle[0] != "flippers":
            return False
        self.section.get("flippers", {}).pop(handle[1], None)
        return True

    def save(self, game_dir: Path) -> Path:
        """Saved where vuk me's F3 saves it: the file."""
        path = table_file(game_dir)
        write_table(path, self.section)
        self.saved = copy.deepcopy(self.section)
        return path

    def _shape(self, name: str) -> Any:
        return next(f.shape for f in self.made.flippers if f.name == name)

    def _new_flipper(self, at: tuple[float, float]) -> str:
        """A machine's flipper not yet placed, or one more following the nearest side's."""
        flippers = self.section.setdefault("flippers", {})
        machine = [str(mapping(f)["name"]) for f in self.layout.get("flippers", [])]
        side = LEFT if at[0] < 0.5 else RIGHT
        free = [name for name in machine if name not in flippers]
        follows = (free or [_sided(machine, at[0] < 0.5)])[0]
        name = follows if free else next(
            f"{follows}_{n}" for n in itertools.count(2) if f"{follows}_{n}" not in flippers
        )
        flippers[name] = {"pivot": [round(at[0], 4), round(at[1], 4)], **side}
        if not free:
            flippers[name]["follows"] = follows
        return name


def _sided(machine: list[str], is_left: bool) -> str:
    """The machine's flipper for a side: by its name, else the first (left) or the last."""
    word = "left" if is_left else "right"
    named = [name for name in machine if word in name]
    return (named or machine[:1] if is_left else named or machine[-1:])[0]


def _off_flipper(shape: Any, spot: tuple[float, float]) -> float:
    """How far a spot is from a flipper at rest: from its middle line, less its base's radius."""
    (px, py), angle = shape.pivot, math.radians(shape.rest)
    tx, ty = px + shape.length * math.cos(angle), py + shape.length * math.sin(angle)
    dx, dy = tx - px, ty - py
    share = max(0.0, min(1.0, ((spot[0] - px) * dx + (spot[1] - py) * dy) / (dx * dx + dy * dy)))
    return math.dist(spot, (px + dx * share, py + dy * share)) - shape.base
