"""Erasing a stretch of a drawn wall."""

from vukery.table.design import Design, Outline, Part, Polygon, Strip
from vukery.testing import expect

from vukery_pg.erasing import along, cut, left, rail_at

RAIL = Strip(((0.2, 0.3), (0.6, 0.3), (0.6, 0.5)), 0.012)     # 0.4 across, then 0.4 up
RING = Strip(((0.2, 0.2), (0.6, 0.2), (0.6, 0.4), (0.2, 0.4), (0.2, 0.2)), 0.012)


def _rounded(rail):
    return tuple((round(x, 6), round(y, 6)) for x, y in rail.points)


def describe_cutting_a_rail():
    def it_measures_along_the_line_in_widths():
        expect(round(along(RAIL, (0.4, 0.31)), 6)).to_equal(0.2)
        expect(round(along(RAIL, (0.61, 0.4)), 6)).to_equal(0.6)

    def it_leaves_the_rail_either_side_of_the_stretch():
        pieces = cut(RAIL, 0.6, 0.2)
        expect([_rounded(piece) for piece in pieces]).to_equal([
            ((0.2, 0.3), (0.4, 0.3)),
            ((0.6, 0.4), (0.6, 0.5)),
        ])

    def it_leaves_nothing_where_the_stretch_reaches_an_end():
        expect([_rounded(piece) for piece in cut(RAIL, 0.0, 0.4)]).to_equal([
            ((0.6, 0.3), (0.6, 0.5)),
        ])

    def it_opens_a_closed_rail_going_on_round_past_its_first_point():
        (opened,) = cut(RING, 0.1, 0.3)                            # along its bottom side
        expect(_rounded(opened)).to_equal(
            ((0.5, 0.2), (0.6, 0.2), (0.6, 0.4), (0.2, 0.4), (0.2, 0.2), (0.3, 0.2)),
        )


def describe_finding_and_leaving_a_drawn_wall():
    design = Design(Outline(0.02, 0.45), (
        Part("walls_1", "walls", "playfield", RAIL),
        Part("block", "walls", "playfield", Polygon(((0.7, 0.7), (0.8, 0.7), (0.8, 0.8)))),
    ))

    def it_finds_a_drawn_wall_near_its_line_not_a_solid_one():
        expect(rail_at(design, (0.4, 0.305)).name).to_equal("walls_1")
        expect(rail_at(design, (0.78, 0.72))).to_be_none()
        expect(rail_at(design, (0.4, 0.4))).to_be_none()

    def it_keeps_the_first_pieces_name_and_names_the_rest_for_its_kind():
        names = [part.name for part in left(design, "walls_1", cut(RAIL, 0.1, 0.3)).parts]
        expect(names).to_equal(["block", "walls_1", "walls_2"])
        expect([part.name for part in left(design, "walls_1", []).parts]).to_equal(["block"])
