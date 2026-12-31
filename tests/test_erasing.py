"""Erasing a stretch of a wall: between its two points either side of a click."""

from vukery.table.design import Design, Outline, Part, Polygon, Strip
from vukery.testing import expect

from vukery_pg.erasing import as_rail, left, span_at
from vukery_pg.pen import RAIL

LINE = ((0.2, 0.3), (0.6, 0.3), (0.6, 0.5))
# a wall drawn before walls were rails: out along one side of LINE, back along the other
OUTLINED = ((0.2, 0.305), (0.59, 0.305), (0.59, 0.5), (0.61, 0.5), (0.61, 0.295), (0.2, 0.295))
BLOCK = ((0.7, 0.7), (0.8, 0.7), (0.8, 0.8), (0.7, 0.8))


def _design(*shapes):
    parts = tuple(Part(f"walls_{n}", "walls", "playfield", s) for n, s in enumerate(shapes, 1))
    return Design(Outline(0.02, 0.45), parts)


def _erased(shape, at):
    return [piece.points for piece in span_at(_design(shape), at).erased()]


def describe_a_wall_as_a_rail():
    def it_keeps_a_drawn_wall_as_it_is():
        expect(as_rail(Strip(LINE, RAIL))).to_equal(Strip(LINE, RAIL))

    def it_finds_the_line_an_old_drawn_walls_outline_was_drawn_round():
        expect(as_rail(Polygon(OUTLINED))).to_equal(Strip(LINE, 0.02))

    def it_goes_round_any_other_walls_outline():
        expect(as_rail(Polygon(BLOCK))).to_equal(Strip((*BLOCK, BLOCK[0]), RAIL))

    def it_never_erases_a_slingshot():
        expect(as_rail(Polygon(BLOCK[:3], 0.0185))).to_be_none()


def describe_erasing_a_stretch():
    def it_erases_only_between_the_two_points_either_side_of_the_click():
        expect(_erased(Strip(LINE, RAIL), (0.6, 0.4))).to_equal([((0.2, 0.3), (0.6, 0.3))])
        expect(_erased(Strip((*LINE, (0.3, 0.5)), RAIL), (0.6, 0.4))).to_equal(
            [((0.2, 0.3), (0.6, 0.3)), ((0.6, 0.5), (0.3, 0.5))],
        )

    def it_erases_a_stretch_of_an_old_drawn_wall_keeping_its_thickness():
        (rest,) = span_at(_design(Polygon(OUTLINED)), (0.4, 0.3)).erased()
        expect(rest).to_equal(Strip(LINE[1:], 0.02))

    def it_opens_a_closed_wall_where_its_clicked():
        expect(_erased(Polygon(BLOCK), (0.75, 0.7))).to_equal(
            [((0.8, 0.7), (0.8, 0.8), (0.7, 0.8), (0.7, 0.7))],
        )

    def it_finds_nothing_away_from_any_wall():
        expect(span_at(_design(Strip(LINE, RAIL)), (0.4, 0.4))).to_be_none()

    def it_keeps_the_first_pieces_name_and_names_the_rest_for_its_kind():
        design = _design(Polygon(BLOCK), Strip(LINE, RAIL))
        pieces = [Strip(LINE[:2], RAIL), Strip(LINE[1:], RAIL)]
        names = [part.name for part in left(design, "walls_2", pieces).parts]
        expect(names).to_equal(["walls_1", "walls_2", "walls_3"])
        expect([part.name for part in left(design, "walls_2", []).parts]).to_equal(["walls_1"])
