"""The table in 3D: each part of a design as triangles, for the window to draw. Plain Python,
no pyglet.

The world is in playfield widths: x across, y up the table (0 to 2: the table is 2 long), z up
from the playfield. A place ``[x, y]`` is at ``(x, 2 * y)``. Each level a ramp is on is
``LEVEL`` higher than the one under it. Heights aren't in the design yet: each kind of part
stands as tall as a real one usually does.
"""

import itertools
import math
from dataclasses import dataclass, field

from vukery.table.design import Box, Design, Disc, Line, Part, Point, Polygon, Strip
from vukery.table.rubber import outline

LEVEL = 0.12                  # widths between levels: about 2.7 inches
HEIGHTS = {                   # widths: about 22.5 inches to a width
    "walls": 0.05, "slingshots": 0.05, "pops": 0.07, "targets": 0.045, "drop_targets": 0.045,
    "rollovers": 0.003, "spinners": 0.04, "gates": 0.035, "ramps": 0.006, "posts": 0.05,
}
COLOURS = {                   # each kind's colour, RGBA, 0 to 1
    "walls": (0.42, 0.45, 0.52, 1.0), "slingshots": (0.25, 0.45, 0.9, 1.0),
    "pops": (0.2, 0.35, 1.0, 1.0), "targets": (1.0, 0.85, 0.1, 1.0),
    "drop_targets": (0.95, 0.2, 0.85, 1.0), "rollovers": (0.1, 0.9, 0.9, 1.0),
    "spinners": (0.1, 0.85, 0.2, 1.0), "gates": (0.9, 0.15, 0.15, 1.0),
    "ramps": (0.45, 0.7, 1.0, 0.75), "posts": (0.78, 0.8, 0.84, 1.0),
}
RUBBER = (0.1, 0.1, 0.12, 1.0)   # a wall's or a post's with a rubber on it
THROUGH, BACK = (0.1, 0.85, 0.3, 1.0), (0.9, 0.15, 0.15, 1.0)   # a one-way gate's two sides
PICKED = (1.0, 0.55, 0.1, 1.0)   # the part being edited
SIDES = 24                    # a pop bumper's sides

Vec = tuple[float, float, float]
Colour = tuple[float, float, float, float]


@dataclass
class Mesh:
    """Triangles: three points each, with their normals and colours, as the window draws them."""

    positions: list[float] = field(default_factory=list[float])
    normals: list[float] = field(default_factory=list[float])
    colours: list[float] = field(default_factory=list[float])

    @property
    def count(self) -> int:
        """How many points: three a triangle."""
        return len(self.positions) // 3

    def triangle(self, corners: tuple[Vec, Vec, Vec], colour: Colour) -> None:
        normal = _normal(*corners)
        for corner in corners:
            self.positions.extend(corner)
            self.normals.extend(normal)
            self.colours.extend(colour)

    def quad(self, corners: tuple[Vec, Vec, Vec, Vec], colour: Colour) -> None:
        a, b, c, d = corners
        self.triangle((a, b, c), colour)
        self.triangle((a, c, d), colour)

    def prism(self, outline: list[Point], bottom: float, top: float, colour: Colour) -> None:
        """An outline of places stood up from ``bottom`` to ``top``: its sides and its top."""
        flat = _counterclockwise([world(place) for place in outline])
        for (x1, y1), (x2, y2) in zip(flat, [*flat[1:], flat[0]], strict=True):
            self.quad(((x1, y1, bottom), (x2, y2, bottom), (x2, y2, top), (x1, y1, top)), colour)
        for a, b, c in ears(flat):
            self.triangle(((*a, top), (*b, top), (*c, top)), colour)


def scene(design: Design, picked: str | None = None) -> Mesh:
    """Every part of a design, as triangles: the one ``picked`` (by its name) in its own
    colour."""
    mesh = Mesh()
    heights = {level: index * LEVEL for index, level in enumerate(design.levels)}
    for part in design.parts:
        colour = PICKED if part.name == picked else _colour(part)
        add(mesh, part, heights[part.level], colour)
    return mesh


def _colour(part: Part) -> Colour:
    """A part's kind's colour: dark, a wall or a post with a rubber on it."""
    return RUBBER if part.is_rubber else COLOURS[part.kind]


def add(mesh: Mesh, part: Part, floor: float, colour: Colour) -> None:
    """One part, standing on ``floor``: a ramp, its floor's thickness under its level; a drawn
    wall along its line, each bend rounded with a post."""
    top = floor + HEIGHTS[part.kind]
    match part.shape:
        case Strip() as ramp if part.kind == "ramps":
            _rail(mesh, ramp, (floor - HEIGHTS["ramps"], floor), colour)
        case Line(way=float()) as gate:
            _gate(mesh, gate, (floor, top), colour == PICKED)
        case Strip() as rail:
            _drawn(mesh, rail, (floor, top), colour)
        case shape:
            mesh.prism(_outline(shape), floor, top, colour)


def _drawn(mesh: Mesh, rail: Strip, span: tuple[float, float], colour: Colour) -> None:
    """A drawn wall, along its line, each bend rounded with a post."""
    _rail(mesh, rail, span, colour)
    for bend in rail.points[1:-1]:
        mesh.prism(_circle(bend, rail.width / 2), *span, colour)


def _gate(mesh: Mesh, gate: Line, span: tuple[float, float], is_picked: bool) -> None:
    """A one-way gate, as its map paints it: green on the side a ball comes through from, red
    on the side it goes to (tinted, picked)."""
    (x1, y1), (x2, y2) = world(gate.ends[0]), world(gate.ends[1])
    length = math.hypot(x2 - x1, y2 - y1) or 1.0
    nx, ny = -(y2 - y1) / length, (x2 - x1) / length     # its left
    turned = math.radians(gate.way or 0.0)
    goes = 1 if math.cos(turned) * nx + math.sin(turned) * ny > 0 else -1
    for side, colour in ((-goes, THROUGH), (goes, BACK)):
        ox, oy = nx * side * gate.thickness, ny * side * gate.thickness
        half = [(x1, y1), (x2, y2), (x2 + ox, y2 + oy), (x1 + ox, y1 + oy)]
        mesh.prism([place(x, y) for x, y in half], *span, _tinted(colour, is_picked))


def _tinted(colour: Colour, is_picked: bool) -> Colour:
    """A colour, halfway to the picked part's, if it's picked."""
    if not is_picked:
        return colour
    r, g, b, a = (c / 2 + p / 2 for c, p in zip(colour, PICKED, strict=True))
    return r, g, b, a


def _rail(mesh: Mesh, rail: Strip, span: tuple[float, float], colour: Colour) -> None:
    """Each stretch of a rail stood up from the bottom of ``span`` to its top."""
    for ends in itertools.pairwise(rail.points):
        mesh.prism(_thick(ends, rail.width), *span, colour)


def _outline(shape: Polygon | Disc | Box | Line) -> list[Point]:
    """A part's outline, seen from above, as places: a slingshot's rubber round its posts."""
    match shape:
        case Polygon():
            return list(outline(shape))
        case Disc(at, radius):
            return _circle(at, radius)
        case Box():
            return list(shape.corners())
        case Line(ends, thickness):
            return _thick(ends, thickness)


def world(place: Point) -> tuple[float, float]:
    """A place, ``[x, y]`` fractions of the playfield, in widths across and up it."""
    return place[0], place[1] * 2


def place(x: float, y: float) -> Point:
    """Widths across and up the playfield, as a place."""
    return x, y / 2


def ears(outline: list[tuple[float, float]]) -> list[tuple[tuple[float, float], ...]]:
    """A polygon, counterclockwise, cut into triangles by clipping its ears: any polygon whose
    sides don't cross, convex or not."""
    left, found = list(outline), list[tuple[tuple[float, float], ...]]()
    while len(left) > 3:
        index = next((i for i in range(len(left)) if _is_ear(left, i)), 0)
        found.append((left[index - 1], left[index], left[(index + 1) % len(left)]))
        del left[index]
    return [*found, tuple(left)] if len(left) == 3 else found


def _is_ear(outline: list[tuple[float, float]], index: int) -> bool:
    """Is the corner at ``index`` an ear: convex, with no other corner inside it?"""
    a, b, c = outline[index - 1], outline[index], outline[(index + 1) % len(outline)]
    if _turn(a, b, c) <= 0:
        return False
    others = (p for p in outline if p not in (a, b, c))
    return not any(_inside(p, a, b, c) for p in others)


def _turn(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    """More than 0 when a, b, c turn left (counterclockwise)."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _inside(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float],
            c: tuple[float, float]) -> bool:
    return _turn(a, b, p) >= 0 and _turn(b, c, p) >= 0 and _turn(c, a, p) >= 0


def _counterclockwise(outline: list[tuple[float, float]]) -> list[tuple[float, float]]:
    pairs = zip(outline, [*outline[1:], outline[0]], strict=True)
    area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in pairs)
    return outline if area > 0 else outline[::-1]


def _circle(at: Point, radius: float) -> list[Point]:
    x, y = world(at)
    turns = [math.tau * i / SIDES for i in range(SIDES)]
    return [place(x + radius * math.cos(t), y + radius * math.sin(t)) for t in turns]


def _thick(ends: tuple[Point, ...], thickness: float) -> list[Point]:
    """A line between two places, ``thickness`` wide, as its four corners."""
    (x1, y1), (x2, y2) = world(ends[0]), world(ends[1])
    length = math.hypot(x2 - x1, y2 - y1) or 1.0
    nx, ny = -(y2 - y1) / length * thickness / 2, (x2 - x1) / length * thickness / 2
    corners = ((x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny))
    return [place(x, y) for x, y in corners]


def _normal(a: Vec, b: Vec, c: Vec) -> Vec:
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    size = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / size, ny / size, nz / size
