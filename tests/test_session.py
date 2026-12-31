"""Editing a table's design: picking, dragging, adding, removing, undoing and saving."""

import shutil
from pathlib import Path

from PIL import Image
from vukery.table.design import Disc, Polygon, read
from vukery.testing import expect

from vukery_pg.geometry import world
from vukery_pg.session import KINDS, Session
from vukery_pg.smoothing import sharp_corners

COMETS = Path(__file__).parents[2] / "vukery" / "tests" / "table" / "comets_design.yaml"


def _comets(tmp_path, grid=None):
    """Comet Chasers' design, being edited: with no grid, unless one's given."""
    table = tmp_path / "assets" / "table"
    table.mkdir(parents=True)
    shutil.copy(COMETS, table / "design.yaml")
    session = Session(tmp_path)
    session.grid = grid
    return session


def describe_picking_a_part():
    def it_picks_the_part_a_press_is_over(tmp_path):
        session = _comets(tmp_path)
        expect(session.press((0.33, 0.69))).to_equal("s_pop_left")
        expect(session.picked).to_equal("s_pop_left")

    def it_picks_nothing_far_from_every_part(tmp_path):
        session = _comets(tmp_path)
        session.press((0.33, 0.69))
        expect(session.press((0.6, 0.3))).to_be(None)
        expect(session.picked).to_be(None)

    def it_picks_on_the_level_its_asked_about(tmp_path):
        session = _comets(tmp_path)
        expect(session.press((0.45, 0.9), level="observatory")).to_equal("observatory")


def describe_dragging():
    def it_moves_a_part_as_far_as_the_mouse_goes(tmp_path):
        session = _comets(tmp_path)
        session.press((0.33, 0.69))
        session.drag((0.35, 0.6))
        expect(session.part("s_pop_left").shape).to_equal(Disc((0.35, 0.6), 0.04))

    def it_moves_one_point_of_the_picked_wall(tmp_path):
        session = _comets(tmp_path)
        session.press((0.27, 0.79))                          # over a top lane's post
        before = session.part("top_lane_post_1").shape.points
        session.release()
        session.press(before[0])                             # its first corner
        session.drag((before[0][0] - 0.01, before[0][1]))
        after = session.part("top_lane_post_1").shape.points
        expect(after[0]).to_equal((round(before[0][0] - 0.01, 10), before[0][1]))
        expect(after[1:]).to_equal(before[1:])

    def it_keeps_a_part_on_the_table(tmp_path):
        session = _comets(tmp_path)
        session.press((0.33, 0.69))
        session.drag((-5.0, 0.69))
        expect(session.part("s_pop_left").shape.at[0]).to_equal(0.0)

    def it_undoes_a_whole_drag_at_once(tmp_path):
        session = _comets(tmp_path)
        before = session.design
        session.press((0.33, 0.69))
        for x in (0.34, 0.35, 0.36):
            session.drag((x, 0.69))
        session.release()
        session.undo()
        expect(session.design).to_be(before)


def describe_snapping():
    def it_moves_a_part_so_its_middle_lands_on_the_grid(tmp_path):
        session = _comets(tmp_path, grid=0.025)
        session.press((0.33, 0.69))
        session.drag((0.341, 0.69))
        expect(session.part("s_pop_left").shape.at).to_equal((0.35, 0.6875))

    def it_adds_a_part_on_the_grid(tmp_path):
        session = Session(tmp_path)
        session.add("pops", (0.5123, 0.4971))
        expect(session.part("pops_1").shape.at).to_equal((0.51, 0.4975))


def describe_the_modes():
    def it_rotates_a_part_round_its_middle_as_far_as_the_mouse_goes_round(tmp_path):
        session = _comets(tmp_path, grid=0.005)
        session.mode = "rotate"
        session.press((0.246, 0.54))                         # near the star's top end
        session.drag((0.186, 0.51))                          # left of its middle: a quarter turn
        expect(session.part("s_star").shape.angle).to_equal(90.0)

    def it_scales_a_part_from_its_middle_as_far_as_the_mouse_goes_out(tmp_path):
        session = _comets(tmp_path, grid=0.005)
        session.mode = "scale"
        session.press((0.246, 0.54))
        session.drag((0.246, 0.57))                          # twice as far from its middle
        expect(round(session.part("s_star").shape.width, 4)).to_equal(0.32)

    def it_moves_no_single_point_but_in_move_mode(tmp_path):
        session = _comets(tmp_path)
        session.picked = "top_lane_post_1"
        session.mode = "rotate"
        session.press(session.part("top_lane_post_1").shape.points[0])
        expect(session.grab.point).to_be_none()


def describe_putting_a_shape():
    def it_adds_a_part_of_a_shape_picked_and_named_for_its_kind(tmp_path):
        session = Session(tmp_path)
        name = session.put("walls", Polygon(((0.1, 0.1), (0.2, 0.1), (0.2, 0.2))))
        expect((name, session.picked)).to_equal(("walls_1", "walls_1"))


def describe_adding_and_removing():
    def it_adds_a_part_of_every_kind_picked_and_named_for_its_kind(tmp_path):
        session = Session(tmp_path)
        names = [session.add(kind, (0.5, 0.5)) for kind in KINDS]
        expect(names[2]).to_equal("pops_1")
        expect(session.picked).to_equal("ramps_1")
        expect(len(session.design.parts)).to_equal(len(KINDS))

    def it_adds_a_slingshot_rounded_round_its_posts_its_face_kept(tmp_path):
        session = Session(tmp_path)
        sling = session.part(session.add("slingshots", (0.5, 0.5))).shape
        corners = ((0.46, 0.55), (0.46, 0.49), (0.54, 0.47))      # where its points would be
        expect([sharp_corners(sling, corner) for corner in corners]).to_equal([[], [], []])
        (x1, y1), (x2, y2) = world(sling.points[0]), world(sling.points[-1])
        (fx1, fy1), (fx2, fy2) = world(corners[0]), world(corners[2])
        across = (x1 - fx1) * (fy2 - fy1) - (y1 - fy1) * (fx2 - fx1)
        along = (x2 - fx1) * (fy2 - fy1) - (y2 - fy1) * (fx2 - fx1)
        expect((round(across, 9), round(along, 9))).to_equal((0.0, 0.0))       # on its face

    def it_names_a_second_part_of_a_kind_apart_from_the_first(tmp_path):
        session = Session(tmp_path)
        session.add("pops", (0.3, 0.5))
        expect(session.add("pops", (0.6, 0.5))).to_equal("pops_2")

    def it_puts_a_new_ramp_on_its_own_level(tmp_path):
        session = Session(tmp_path)
        session.add("ramps", (0.5, 0.5))
        expect(session.design.levels).to_equal(("playfield", "ramps_1"))

    def it_keeps_a_new_part_on_the_table(tmp_path):
        session = Session(tmp_path)
        session.add("walls", (0.0, 0.0))
        expect(min(min(point) for point in session.part("walls_1").shape.points)).to_equal(0.0)

    def it_removes_the_picked_part(tmp_path):
        session = _comets(tmp_path)
        session.press((0.33, 0.69))
        session.remove()
        expect([p.name for p in session.design.parts]).not_to_contain("s_pop_left")
        session.undo()
        expect(session.part("s_pop_left").kind).to_equal("pops")

    def it_picks_nothing_once_an_undo_takes_the_picked_part_away(tmp_path):
        session = Session(tmp_path)
        session.add("pops", (0.3, 0.5))
        session.undo()
        expect(session.picked).to_be_none()
        expect(session.press((0.3, 0.5))).to_be_none()

    def it_picks_nothing_once_a_redo_takes_the_picked_part_away(tmp_path):
        session = _comets(tmp_path)
        session.press((0.33, 0.69))
        session.remove()
        session.undo()
        session.press((0.33, 0.69))
        session.redo()
        expect(session.picked).to_be_none()

    def it_redoes_what_it_undid_until_theres_a_new_edit(tmp_path):
        session = Session(tmp_path)
        session.add("pops", (0.3, 0.5))
        session.undo()
        session.redo()
        expect(len(session.design.parts)).to_equal(1)
        session.undo()
        session.add("walls", (0.3, 0.5))
        session.redo()
        expect([p.kind for p in session.design.parts]).to_equal(["walls"])


def describe_saving():
    def it_writes_the_design_and_draws_each_levels_map(tmp_path):
        session = _comets(tmp_path)
        session.press((0.33, 0.69))
        session.drag((0.3, 0.69))
        written = session.save()
        table = tmp_path / "assets" / "table"
        expect([path.name for path in written]).to_equal(
            ["design.yaml", "playfield.png", "observatory.png"],
        )
        expect(read(table / "design.yaml")).to_equal(session.design)
        with Image.open(table / "playfield.png") as drawn:
            expect(drawn.getpixel((round(0.3 * 400), round(0.31 * 800)))).to_equal((0, 0, 255))

    def it_keeps_the_maps_there_before_its_first_save_as_they_were(tmp_path):
        table = tmp_path / "assets" / "table"
        table.mkdir(parents=True)
        Image.new("RGB", (400, 800), (0, 0, 0)).save(table / "playfield.png")
        painted = (table / "playfield.png").read_bytes()
        session = Session(tmp_path)
        session.add("pops", (0.5, 0.5))
        session.save()
        expect(session.kept).to_equal([table / "playfield.hand.png"])
        expect((table / "playfield.hand.png").read_bytes()).to_equal(painted)
        expect((table / "playfield.png").read_bytes() == painted).to_be(False)
        session.save()
        expect(session.kept).to_equal([])

    def it_keeps_a_map_beside_one_kept_before(tmp_path):
        table = tmp_path / "assets" / "table"
        table.mkdir(parents=True)
        for name in ("playfield.png", "playfield.hand.png"):
            Image.new("RGB", (400, 800), (0, 0, 0)).save(table / name)
        session = Session(tmp_path)
        session.save()
        expect(session.kept).to_equal([table / "playfield.hand.2.png"])

    def it_says_its_changed_until_its_saved(tmp_path):
        session = Session(tmp_path)
        expect(session.is_changed).to_be(False)
        session.add("walls", (0.5, 0.5))
        expect(session.is_changed).to_be(True)
        session.save()
        expect(session.is_changed).to_be(False)

    def it_starts_a_game_with_no_design_with_the_outer_wall(tmp_path):
        session = Session(tmp_path)
        expect(session.design.outline is not None).to_be(True)
        expect(isinstance(session.design.parts, tuple)).to_be(True)


def describe_a_new_wall():
    def it_is_a_post_round_where_its_put(tmp_path):
        session = Session(tmp_path)
        session.add("walls", (0.5, 0.5))
        shape = session.part("walls_1").shape
        expect(isinstance(shape, Polygon)).to_be(True)
        expect(session.press((0.5, 0.5))).to_equal("walls_1")
