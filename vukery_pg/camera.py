"""The camera: it orbits the table, looking at a point on it, and says which place on a level
the mouse is over. Plain Python, no pyglet: the window gives pyglet the same eye, target and
field of view, so what's drawn and what's picked agree.

Angles are in degrees. ``yaw`` 0 looks up the table from where the player stands; ``pitch`` is
how far above the playfield the eye is, 90 straight down.
"""

import math
from dataclasses import dataclass

from vukery.table.design import Point

from vukery_pg.geometry import Vec, place

UP: Vec = (0.0, 0.0, 1.0)
LOWEST, HIGHEST = 8.0, 89.5   # degrees of pitch: never under the table, nor quite overhead
NEAREST, FARTHEST = 0.4, 8.0  # widths from the target
MIDDLE: Vec = (0.5, 1.0, 0.0)  # the playfield's middle
# the views to choose from, by name: what it looks at, how far from it, and the yaw and pitch
VIEWS: dict[str, tuple[Vec, float, float, float]] = {
    "front": (MIDDLE, 2.6, 0.0, 55.0),            # from where the player stands, as it opens
    "player": ((0.5, 0.75, 0.0), 2.0, 0.0, 22.0),   # low, the player's eye
    "top": (MIDDLE, 2.8, 0.0, HIGHEST),           # straight down, the right way up
    "left": (MIDDLE, 2.6, 90.0, 35.0),
    "right": (MIDDLE, 2.6, 270.0, 35.0),
    "back": (MIDDLE, 2.6, 180.0, 45.0),
}


@dataclass
class Camera:
    """Where the eye is, round its ``target``: in widths, and degrees."""

    target: Vec = (0.5, 1.0, 0.0)
    distance: float = 2.6
    yaw: float = 0.0
    pitch: float = 55.0
    fov: float = 45.0         # degrees, top to bottom
    seen: str | None = "front"  # the view it's at, if it hasn't moved since

    @property
    def eye(self) -> Vec:
        """Where the eye is: back from the target, ``yaw`` round and ``pitch`` up."""
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        across = math.cos(pitch) * self.distance
        x, y, z = self.target
        up = math.sin(pitch) * self.distance
        return x - math.sin(yaw) * across, y - math.cos(yaw) * across, z + up

    def orbit(self, yaw: float, pitch: float) -> None:
        """Round the target by ``yaw`` degrees, and ``pitch`` degrees up."""
        self.seen = None
        self.yaw = (self.yaw + yaw) % 360
        self.pitch = min(HIGHEST, max(LOWEST, self.pitch + pitch))

    def zoom(self, times: float) -> None:
        """Nearer the target (``times`` under 1) or farther (over 1)."""
        self.seen = None
        self.distance = min(FARTHEST, max(NEAREST, self.distance * times))

    def pan(self, right: float, ahead: float) -> None:
        """The target moved along the table: ``right`` and ``ahead`` as the eye sees them."""
        self.seen, yaw = None, math.radians(self.yaw)
        x, y, z = self.target
        dx = math.cos(yaw) * right + math.sin(yaw) * ahead
        dy = -math.sin(yaw) * right + math.cos(yaw) * ahead
        self.target = (min(1.0, max(0.0, x + dx)), min(2.0, max(0.0, y + dy)), z)

    def ray(self, x: float, y: float, size: tuple[int, int]) -> tuple[Vec, Vec]:
        """From the eye, through the pixel at ``x``, ``y`` (from the bottom left) of a window
        ``size`` wide and high: where it starts, and its way."""
        width, height = size
        forward = _unit(_minus(self.target, self.eye))
        right = _unit(_cross(forward, UP))
        up = _cross(right, forward)
        reach = math.tan(math.radians(self.fov) / 2)
        across, down = (2 * x / width - 1) * reach * width / height, (2 * y / height - 1) * reach
        way = tuple(f + across * r + down * u for f, r, u in zip(forward, right, up, strict=True))
        return self.eye, (way[0], way[1], way[2])

    def on(self, x: float, y: float, size: tuple[int, int], height: float = 0.0) -> Point | None:
        """The place on a level ``height`` up that the pixel at ``x``, ``y`` is over: None if it
        looks away from it."""
        (ex, ey, ez), (wx, wy, wz) = self.ray(x, y, size)
        if abs(wz) < 1e-9 or (height - ez) / wz <= 0:
            return None
        along = (height - ez) / wz
        return place(ex + wx * along, ey + wy * along)

    def view(self, name: str) -> None:
        """One of the views (:data:`VIEWS`), by its name."""
        self.target, self.distance, self.yaw, self.pitch = VIEWS[name]
        self.seen = name

    def front(self) -> None:
        """From the front, where the player stands, as it opens."""
        self.view("front")

    def top_down(self) -> None:
        """Straight down over the whole table, the right way up."""
        self.view("top")


def _minus(a: Vec, b: Vec) -> Vec:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _cross(a: Vec, b: Vec) -> Vec:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _unit(a: Vec) -> Vec:
    size = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return a[0] / size, a[1] / size, a[2] / size
