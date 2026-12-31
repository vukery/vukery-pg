"""The pen: walls and ramps drawn a point at a time."""

from vukery.table.design import Design, Outline, Part, Polygon, Strip
from vukery.testing import expect

from vukery_pg.pen import Pen, landing

POST = Part("post", "walls", "playfield", Polygon(((0.3, 0.3), (0.32, 0.3), (0.32, 0.32))))


def describe_the_pen():
    def it_draws_a_ramp_along_its_points():
        pen = Pen("ramps").put((0.5, 0.3)).put((0.5, 0.6))
        expect(pen.shape()).to_equal(Strip(((0.5, 0.3), (0.5, 0.6)), 0.11))

    def it_has_no_shape_until_its_a_line():
        expect(Pen("walls").put((0.5, 0.3)).shape()).to_be_none()
        expect(Pen("walls").closed()).to_be_none()

    def it_closes_a_wall_only_on_its_first_point():
        pen = Pen("walls").put((0.2, 0.3)).put((0.5, 0.3)).put((0.5, 0.5))
        expect((pen.is_closing((0.2, 0.3)), pen.is_closing((0.4, 0.4)))).to_equal((True, False))
        expect(Pen("ramps", pen.points).is_closing((0.2, 0.3))).to_be(False)

    def it_takes_back_its_last_point():
        expect(Pen("walls").put((0.2, 0.3)).put((0.5, 0.3)).back().points).to_equal(((0.2, 0.3),))


def describe_landing():
    def it_lands_on_a_parts_corner_near_it_else_on_the_grid():
        design = Design(Outline(0.02, 0.45), (POST,))
        expect(landing((0.305, 0.302), design, 0.005)).to_equal((0.3, 0.3))
        expect(landing((0.6012, 0.6), design, 0.005)).to_equal((0.6, 0.6))
