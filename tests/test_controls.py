"""The mouse and keys, as edits and the camera's moves, with no window."""

import shutil
from pathlib import Path

from PIL import Image
from vukery.table.design import Strip
from vukery.testing import expect

from vukery_pg.drawing import status
from vukery_pg.palette import buttons, view_buttons
from vukery_pg.pen import RAIL
from vukery_pg.session import Session
from vukery_pg.telling import usage
from vukery_pg.window import LEFT, RIGHT, SHIFT, Controls

COMETS = Path(__file__).parents[2] / "vukery" / "tests" / "table" / "comets_design.yaml"
SIZE = (800, 600)


def _controls(tmp_path, design=True):
    if design:
        (tmp_path / "assets" / "table").mkdir(parents=True)
        shutil.copy(COMETS, tmp_path / "assets" / "table" / "design.yaml")
    controls = Controls(Session(tmp_path), tmp_path, lambda: SIZE)
    controls.camera.top_down()
    return controls


def _pixel(controls, place):
    """The window's pixel over a place, looking from straight above: found by trying."""
    best = min(
        ((x, y) for x in range(0, SIZE[0], 4) for y in range(0, SIZE[1], 4)),
        key=lambda p: _off(controls.camera.on(*p, SIZE), place),
    )
    return best


def _off(at, place):
    return (at[0] - place[0]) ** 2 + (at[1] - place[1]) ** 2 if at else 9.0


def describe_the_mouse():
    def it_picks_the_part_under_it(tmp_path):
        controls = _controls(tmp_path)
        controls.press(*_pixel(controls, (0.33, 0.69)), LEFT)
        expect(controls.session.picked).to_equal("s_pop_left")

    def it_picks_a_ramp_over_the_playfield_under_it(tmp_path):
        controls = _controls(tmp_path)
        controls.press(*_pixel(controls, (0.45, 0.9)), LEFT)
        expect(controls.session.picked).to_equal("observatory")
        expect(controls.grabbed_level).to_equal("observatory")

    def it_drags_the_part_it_took(tmp_path):
        controls = _controls(tmp_path)
        x, y = _pixel(controls, (0.33, 0.69))
        controls.press(x, y, LEFT)
        controls.drag(x + 40, y, (40, 0), (LEFT, 0))
        expect(controls.session.part("s_pop_left").shape.at[0] > 0.36).to_be(True)

    def it_orbits_with_the_right_button_and_pans_with_shift(tmp_path):
        controls = _controls(tmp_path)
        controls.drag(400, 300, (50, 0), (RIGHT, 0))
        expect(controls.camera.yaw).to_equal(15.0)
        controls.drag(400, 300, (0, 100), (RIGHT, SHIFT))
        expect(controls.camera.target[1] < 1.0).to_be(True)

    def it_orbits_and_pans_when_dragged_from_where_nothing_is(tmp_path):
        controls = _controls(tmp_path)
        x, y = _pixel(controls, (0.5, 0.3))
        controls.press(x, y, LEFT)
        controls.drag(x + 50, y, (50, 0), (LEFT, 0))
        expect(controls.camera.yaw).to_equal(15.0)
        controls.drag(x + 50, y + 100, (0, 100), (LEFT, SHIFT))
        expect(controls.camera.target[1] < 1.0).to_be(True)

    def it_ignores_a_right_press(tmp_path):
        controls = _controls(tmp_path)
        controls.press(*_pixel(controls, (0.33, 0.69)), RIGHT)
        expect(controls.session.picked).to_be(None)


def describe_the_keys():
    def it_chooses_a_part_and_places_it_where_the_playfield_is_clicked(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("3")
        expect(usage(controls)).to_contain("Adding a pop bumper: click the playfield")
        controls.press(*_pixel(controls, (0.5, 0.5)), LEFT)
        pop = controls.session.part("pops_1").shape
        expect((round(pop.at[0], 1), round(pop.at[1], 1))).to_equal((0.5, 0.5))
        expect(controls.adding.placing).to_be_none()
        expect(status(controls)).to_contain("added pops_1")

    def it_shows_the_chosen_part_under_the_mouse_before_its_placed(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("3")
        expect(controls.shown()[1]).to_be_none()
        controls.hover(*_pixel(controls, (0.5, 0.5)))
        design, picked = controls.shown()
        expect((picked, len(design.parts))).to_equal(("pops_1", 1))
        expect(controls.session.design.parts).to_equal(())

    def it_stops_placing_with_escape(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("1")
        controls.key("escape")
        controls.press(*_pixel(controls, (0.5, 0.5)), LEFT)
        expect(controls.session.design.parts).to_equal(())

    def it_removes_undoes_and_redoes(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_pop_left"
        controls.key("delete")
        controls.key("z", is_accel=True)
        expect(controls.session.part("s_pop_left").kind).to_equal("pops")
        controls.key("z", is_accel=True, is_shift=True)
        expect([p.name for p in controls.session.design.parts]).not_to_contain("s_pop_left")

    def it_saves_with_the_accelerator(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("3")
        controls.press(*_pixel(controls, (0.5, 0.5)), LEFT)
        controls.key("s", is_accel=True)
        expect((tmp_path / "assets" / "table" / "playfield.png").exists()).to_be(True)
        expect(status(controls)).to_contain("saved design.yaml, drew playfield.png")

    def it_says_where_it_kept_the_maps_there_before_its_first_save(tmp_path):
        controls = _controls(tmp_path, design=False)
        table = tmp_path / "assets" / "table"
        table.mkdir(parents=True)
        Image.new("RGB", (400, 800), (0, 0, 0)).save(table / "playfield.png")
        controls.key("s", is_accel=True)
        expect(status(controls)).to_contain("the maps there before kept as playfield.hand.png")

    def it_opens_the_info_panel_and_esc_closes_it_before_letting_go(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_pop_left"
        controls.key("i")
        expect(controls.is_informing).to_be(True)
        controls.key("escape")
        expect((controls.is_informing, controls.session.picked)).to_equal((False, "s_pop_left"))
        controls.key("escape")
        expect(controls.session.picked).to_be_none()

    def it_closes_the_info_panel_with_a_click_anywhere_doing_nothing_else(tmp_path):
        controls = _controls(tmp_path)
        controls.choose("info")
        controls.press(*_pixel(controls, (0.33, 0.69)), LEFT)
        expect((controls.is_informing, controls.session.picked)).to_equal((False, None))

    def it_tells_how_to_use_the_tool_chosen(tmp_path):
        controls = _controls(tmp_path)
        expect(usage(controls)).to_contain("Move: drag a part")
        controls.key("e")
        expect(usage(controls)).to_contain("Erase: click a drawn wall")

    def it_says_whats_picked_and_whether_its_saved(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_meteor_1"
        expect(status(controls)).to_equal(
            "s_meteor_1 (drop targets, playfield)  at 0.580, 0.470  270°  0.055 × 0.028   saved",
        )

    def it_switches_modes_with_m_r_and_s(tmp_path):
        controls = _controls(tmp_path)
        controls.key("r")
        expect(controls.session.mode).to_equal("rotate")
        controls.key("s")
        expect(controls.session.mode).to_equal("scale")
        controls.key("m")
        expect(controls.session.mode).to_equal("move")
        controls.key("g")
        expect(status(controls)).to_contain("not snapping (G)")

    def it_orbits_with_the_arrows_and_looks_from_the_front_again(tmp_path):
        controls = _controls(tmp_path)
        controls.key("left")
        controls.key("down")
        expect(controls.camera.yaw).to_equal(350.0)
        controls.key("f")
        expect((controls.camera.yaw, controls.camera.pitch)).to_equal((0.0, 55.0))


def describe_the_pen():
    def it_draws_a_wall_a_point_at_a_time_and_finishes_it_with_enter(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("1")
        for place in ((0.2, 0.3), (0.5, 0.3), (0.5, 0.5)):
            controls.press(*_pixel(controls, place), LEFT)
        expect(usage(controls)).to_contain("Drawing a wall: click to put down each point")
        controls.key("enter")
        wall = controls.session.part("walls_1").shape
        expect((type(wall), len(wall.points), wall.width)).to_equal((Strip, 3, RAIL))
        expect(controls.adding.pen).to_be_none()

    def it_closes_a_wall_with_a_click_on_its_first_point(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("1")
        for place in ((0.2, 0.3), (0.5, 0.3), (0.5, 0.5), (0.2, 0.3)):
            controls.press(*_pixel(controls, place), LEFT)
        expect(len(controls.session.part("walls_1").shape.points)).to_equal(3)

    def it_takes_back_a_point_and_wont_finish_without_two(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("9")
        controls.press(*_pixel(controls, (0.5, 0.3)), LEFT)
        controls.press(*_pixel(controls, (0.5, 0.6)), LEFT)
        controls.key("delete")
        controls.key("enter")
        expect(controls.said).to_contain("two points or more")
        expect(controls.session.design.parts).to_equal(())

    def it_shows_the_line_drawn_so_far_to_the_mouse(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("9")
        controls.press(*_pixel(controls, (0.5, 0.3)), LEFT)
        expect(controls.shown()[1]).to_be_none()
        controls.hover(*_pixel(controls, (0.5, 0.6)))
        design, picked = controls.shown()
        expect((picked, design.parts[0].kind)).to_equal(("ramps_1", "ramps"))


def describe_the_palette():
    def it_chooses_the_part_whose_button_is_clicked(tmp_path):
        controls = _controls(tmp_path, design=False)
        gate = next(b for b in buttons(SIZE[1]) if b.kind == "gates")
        controls.press(gate.x + 20, gate.y + 20, LEFT)
        expect(controls.adding.placing).to_equal("gates")
        expect(controls.session.design.parts).to_equal(())

    def it_chooses_the_tool_whose_button_is_clicked(tmp_path):
        controls = _controls(tmp_path, design=False)
        smooth = next(b for b in buttons(SIZE[1]) if b.kind == "smooth")
        controls.press(smooth.x + 20, smooth.y + 20, LEFT)
        expect(controls.session.mode).to_equal("smooth")

    def it_finds_its_buttons_in_points_on_a_screen_with_two_pixels_a_point(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.scale = 2.0
        pop = next(b for b in buttons(SIZE[1] / 2) if b.kind == "pops")
        controls.press((pop.x + pop.size[0] / 2) * 2, (pop.y + pop.size[1] / 2) * 2, LEFT)
        expect(controls.adding.placing).to_equal("pops")
        controls.hover(80, 60)
        expect(controls.pointer).to_equal((40.0, 30.0))

    def it_stacks_its_tools_then_its_parts_down_the_left(tmp_path):
        laid = buttons(SIZE[1])
        kinds = [b.kind for b in laid]
        expect(kinds[:6]).to_equal(["move", "rotate", "scale", "smooth", "erase", "walls"])
        expect(kinds[-1]).to_equal("info")
        expect(all(b.x < 60 for b in laid)).to_be(True)
        expect(laid[-1].y > 0).to_be(True)
        expect(laid[5].tip).to_equal("Wall   1")

    def it_moves_the_camera_to_the_view_clicked_down_the_right(tmp_path):
        controls = _controls(tmp_path)
        left = next(b for b in view_buttons(*SIZE) if b.kind == "left")
        expect(left.x > SIZE[0] - 80).to_be(True)
        controls.press(left.x + 5, left.y + 5, LEFT)
        expect((controls.camera.seen, controls.camera.yaw)).to_equal(("left", 90.0))
        controls.camera.orbit(5.0, 0.0)
        expect(controls.camera.seen).to_be_none()


def describe_smoothing_flipping_and_the_clipboard():
    def it_rounds_the_corner_brushed_with_the_smoothing_tool(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("1")
        for place in ((0.2, 0.3), (0.5, 0.3), (0.5, 0.5), (0.2, 0.3)):
            controls.press(*_pixel(controls, place), LEFT)
        controls.key("o")
        controls.press(*_pixel(controls, (0.5, 0.3)), LEFT)
        expect(len(controls.session.part("walls_1").shape.points) > 3).to_be(True)

    def it_copies_and_pastes_the_picked_part_at_the_mouse(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_pop_left"
        controls.key("c", is_accel=True)
        controls.hover(*_pixel(controls, (0.7, 0.3)))
        controls.key("v", is_accel=True)
        pasted = controls.session.part(controls.session.picked)
        expect((pasted.kind, round(pasted.shape.at[0], 1))).to_equal(("pops", 0.7))

    def it_cuts_the_picked_part(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_pop_left"
        controls.key("x", is_accel=True)
        expect([p.name for p in controls.session.design.parts]).not_to_contain("s_pop_left")

    def it_flips_the_picked_part_with_shift_h_and_v(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_star"
        controls.key("h", is_shift=True)
        expect(controls.session.part("s_star").shape.angle).to_equal(180.0)
        controls.key("v", is_shift=True)
        expect(controls.session.part("s_star").shape.angle).to_equal(180.0)
        controls.key("h")
        expect(controls.is_informing).to_be(False)


def describe_erasing():
    def it_erases_the_stretch_of_a_drawn_wall_between_two_clicks(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("1")
        for place in ((0.2, 0.3), (0.8, 0.3)):
            controls.press(*_pixel(controls, place), LEFT)
        controls.key("enter")
        controls.key("e")
        controls.press(*_pixel(controls, (0.4, 0.3)), LEFT)
        expect(status(controls)).to_contain("erasing walls_1 from there")
        controls.hover(*_pixel(controls, (0.6, 0.3)))
        expect(controls.shown()[1]).to_equal("erasing")
        controls.press(*_pixel(controls, (0.6, 0.3)), LEFT)
        walls = {p.name: p.shape.points for p in controls.session.design.parts}
        expect(sorted(walls)).to_equal(["walls_1", "walls_2"])
        ends = [round(x, 1) for x in (walls["walls_1"][0][0], walls["walls_1"][-1][0])]
        expect(ends + [round(x, 1) for x, _ in walls["walls_2"]]).to_equal([0.2, 0.4, 0.6, 0.8])
        controls.key("z", is_accel=True)
        expect(len(controls.session.design.parts)).to_equal(1)

    def it_says_a_solid_wall_cant_be_cut(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.session.add("walls", (0.5, 0.5))
        controls.key("e")
        controls.press(*_pixel(controls, (0.5, 0.5)), LEFT)
        expect(status(controls)).to_contain("solid walls can't be cut")

