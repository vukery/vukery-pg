"""Rounding a wall's sharp corners."""

import math

from vukery.table.design import Disc, Polygon, Strip
from vukery.testing import expect

from vukery_pg.geometry import world
from vukery_pg.smoothing import rounded, sharp_corners

SQUARE = Polygon(((0.2, 0.2), (0.6, 0.2), (0.6, 0.4), (0.2, 0.4)))


def describe_finding_sharp_corners():
    def it_finds_the_corners_near_the_mouse():
        expect(sharp_corners(SQUARE, (0.6, 0.2))).to_equal([1])
        expect(sharp_corners(SQUARE, (0.4, 0.3))).to_equal([])

    def it_leaves_out_a_ramps_ends_and_a_pop(tmp_path):
        ramp = Strip(((0.2, 0.2), (0.6, 0.2), (0.6, 0.4)), 0.1)
        expect(sharp_corners(ramp, (0.2, 0.2))).to_equal([])
        expect(sharp_corners(ramp, (0.6, 0.2))).to_equal([1])
        expect(sharp_corners(Disc((0.5, 0.5), 0.04), (0.5, 0.5))).to_equal([])


def describe_rounding():
    def it_rounds_a_corner_into_an_arc_as_round_as_its_radius():
        corner = rounded(SQUARE, [1])
        arc = [world(point) for point in corner.points[1:-2]]
        centre = (0.6 - 0.03, 0.4 + 0.03)
        expect({round(math.dist(spot, centre), 6) for spot in arc}).to_equal({0.03})

    def it_leaves_a_rounded_corner_as_it_is_brushed_again():
        corner = rounded(SQUARE, [1])
        expect(sharp_corners(corner, (0.6, 0.2))).to_equal([])

    def it_rounds_no_more_than_the_sides_leave_room_for():
        thin = Polygon(((0.2, 0.2), (0.21, 0.2), (0.21, 0.4)))
        arc = rounded(thin, [1]).points
        expect(all(0.2 <= x <= 0.21 for x, _ in arc)).to_be(True)

    def it_keeps_a_ramp_a_ramp():
        ramp = rounded(Strip(((0.2, 0.2), (0.6, 0.2), (0.6, 0.4)), 0.1), [1])
        expect((type(ramp), ramp.width)).to_equal((Strip, 0.1))
