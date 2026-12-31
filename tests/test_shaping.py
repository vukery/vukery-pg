"""Turning and resizing shapes, and snapping places to the grid."""

import math

from vukery.table.design import Box, Disc, Line, Polygon, Strip
from vukery.testing import expect

from vukery_pg.geometry import world
from vukery_pg.shaping import mirrored, railed, resized, snapped, turned


def _rounded(points):
    return tuple((round(x, 6), round(y, 6)) for x, y in points)


def describe_snapping():
    def it_moves_a_place_to_the_nearest_crossing_in_widths(tmp_path):
        expect(snapped((0.512, 0.4987), 0.025)).to_equal((0.5, 0.5))
        expect(snapped((0.512, 0.4937), None)).to_equal((0.512, 0.4937))


def describe_turning():
    def it_turns_a_box_by_its_angle(tmp_path):
        expect(turned(Box((0.5, 0.5), 0.05, 0.01, 350.0), 15.0).angle).to_equal(5.0)

    def it_turns_a_wall_round_its_middle_keeping_its_shape(tmp_path):
        wall = Polygon(((0.4, 0.5), (0.6, 0.5), (0.6, 0.55)))
        quarter = turned(wall, 90.0)
        sides = [math.dist(world(a), world(b)) for a, b in zip(quarter.points, quarter.points[1:])]
        expect([round(side, 6) for side in sides]).to_equal([0.2, 0.1])
        expect(_rounded(turned(quarter, -90.0).points)).to_equal(_rounded(wall.points))

    def it_turns_a_gate_and_the_way_through_it(tmp_path):
        gate = turned(Line(((0.4, 0.5), (0.6, 0.5)), 0.01, 90.0), 90.0)
        expect((_rounded(gate.ends), gate.way)).to_equal((((0.5, 0.45), (0.5, 0.55)), 180.0))
        expect(turned(Line(((0.4, 0.5), (0.6, 0.5)), 0.01, None), 90.0).way).to_be_none()

    def it_leaves_a_pop_as_it_is(tmp_path):
        expect(turned(Disc((0.5, 0.5), 0.04), 45.0)).to_equal(Disc((0.5, 0.5), 0.04))


def describe_resizing():
    def it_makes_each_kind_of_shape_bigger_round_its_middle(tmp_path):
        expect(resized(Box((0.5, 0.5), 0.05, 0.01, 0.0), 2.0).depth).to_equal(0.02)
        expect(resized(Disc((0.5, 0.5), 0.04), 0.5).radius).to_equal(0.02)
        ramp = resized(Strip(((0.4, 0.5), (0.6, 0.5)), 0.1), 2.0)
        expect((_rounded(ramp.points), ramp.width)).to_equal((((0.3, 0.5), (0.7, 0.5)), 0.2))
        gate = resized(Line(((0.4, 0.5), (0.6, 0.5)), 0.01, None), 0.5)
        expect(_rounded(gate.ends)).to_equal(((0.45, 0.5), (0.55, 0.5)))


def describe_a_drawn_wall():
    def it_runs_out_along_one_side_of_the_line_and_back_along_the_other():
        rail = railed(((0.2, 0.3), (0.6, 0.3)), 0.02)
        expect(_rounded(rail)).to_equal(((0.2, 0.305), (0.6, 0.305), (0.6, 0.295), (0.2, 0.295)))

    def it_mitres_a_corner_so_the_rail_keeps_its_thickness():
        rail = railed(((0.2, 0.3), (0.6, 0.3), (0.6, 0.5)), 0.02)
        expect(_rounded(rail)[1]).to_equal((0.59, 0.305))


def describe_flipping():
    def it_flips_a_wall_where_it_is():
        wall = Polygon(((0.2, 0.3), (0.4, 0.3), (0.4, 0.4)))
        expect(_rounded(mirrored(wall, is_across=True).points)).to_equal(
            ((0.4, 0.3), (0.2, 0.3), (0.2, 0.4)),
        )
        expect(_rounded(mirrored(wall, is_across=False).points)).to_equal(
            ((0.2, 0.4), (0.4, 0.4), (0.4, 0.3)),
        )

    def it_flips_a_boxs_angle_and_a_gates_way():
        expect(mirrored(Box((0.5, 0.5), 0.05, 0.01, 30.0), is_across=True).angle).to_equal(150.0)
        expect(mirrored(Box((0.5, 0.5), 0.05, 0.01, 30.0), is_across=False).angle).to_equal(330.0)
        gate = mirrored(Line(((0.4, 0.5), (0.6, 0.5)), 0.01, 90.0), is_across=False)
        expect(gate.way).to_equal(270.0)
        expect(mirrored(Disc((0.5, 0.5), 0.04), is_across=True)).to_equal(Disc((0.5, 0.5), 0.04))
