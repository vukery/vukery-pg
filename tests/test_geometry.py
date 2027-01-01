"""The table in 3D: each part of a design as triangles."""

from vukery.table.design import checked
from vukery.testing import expect

from vukery_pg.geometry import BACK, COLOURS, HEIGHTS, LEVEL, PICKED, THROUGH, ears, scene

SQUARE = [[0.4, 0.4], [0.6, 0.4], [0.6, 0.6], [0.4, 0.6]]


def _scene(picked=None, **sections):
    return scene(checked({"design": 1, **sections}), picked)


def _heights(mesh):
    return sorted({round(z, 4) for z in mesh.positions[2::3]})


def describe_a_part_in_3d():
    def it_stands_a_wall_up_from_the_playfield():
        mesh = _scene(walls={"post": {"points": SQUARE}})
        expect(mesh.count).to_equal(3 * (8 + 2))           # four sides, a top of two
        expect(_heights(mesh)).to_equal([0.0, HEIGHTS["walls"]])

    def it_faces_every_top_up():
        mesh = _scene(walls={"post": {"points": SQUARE[::-1]}})   # clockwise
        tops = [n for i, n in enumerate(mesh.normals[2::3]) if mesh.positions[3 * i + 2] > 0
                and mesh.normals[3 * i + 2] != 0]
        expect(all(n > 0.99 for n in tops)).to_be(True)

    def it_puts_a_ramp_a_level_up():
        mesh = _scene(ramps={"ramp": {"points": [[0.2, 0.3], [0.2, 0.8]]}})
        expect(max(mesh.positions[2::3])).to_equal(LEVEL)

    def it_colours_the_picked_part_its_own_colour():
        mesh = _scene("s_pop", pops={"s_pop": {"at": [0.5, 0.5]}})
        expect(tuple(mesh.colours[:4])).to_equal(PICKED)

    def it_draws_every_kind():
        mesh = _scene(
            slingshots={"s": {"points": [[0.17, 0.32], [0.17, 0.215], [0.25, 0.175]]}},
            targets={"t": {"at": [0.3, 0.5]}},
            gates={"g": {"ends": [[0.4, 0.5], [0.5, 0.5]], "way": 90}},
        )
        expect(mesh.count > 0).to_be(True)


def describe_a_gate():
    def _sides(mesh):
        """Each colour's points' heights up the table (world y)."""
        ys: dict[tuple[float, ...], list[float]] = {}
        for index in range(mesh.count):
            colour = tuple(mesh.colours[index * 4:index * 4 + 4])
            ys.setdefault(colour, []).append(mesh.positions[index * 3 + 1])
        return ys

    def it_is_green_on_the_side_a_ball_comes_from_and_red_on_the_side_it_goes_to():
        for way, is_up in ((90, True), (270, False)):
            gate = {"g": {"ends": [[0.4, 0.5], [0.5, 0.5]], "way": way}}
            ys = _sides(_scene(None, gates=gate))
            below, above = (ys[THROUGH], ys[BACK]) if is_up else (ys[BACK], ys[THROUGH])
            expect(max(below) <= 1.0 <= min(above)).to_be(True)

    def it_is_red_alone_shut_both_ways():
        ys = _sides(_scene(None, gates={"g": {"ends": [[0.4, 0.5], [0.5, 0.5]]}}))
        expect(list(ys)).to_equal([COLOURS["gates"]])


def describe_cutting_an_outline_into_triangles():
    def it_cuts_a_concave_outline_into_as_many_as_it_has_corners_less_two():
        notched = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 0.4), (0.0, 1.0)]
        expect(len(ears(notched))).to_equal(3)

    def it_covers_a_concave_outline_and_no_more():
        notched = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 0.4), (0.0, 1.0)]
        area = sum(abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
                   for a, b, c in ears(notched))
        expect(round(area, 6)).to_equal(0.7)       # the square, less its notch
