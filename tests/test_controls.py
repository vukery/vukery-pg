"""The mouse and keys, as edits and the camera's moves, with no window."""

import shutil
from pathlib import Path

from vukery.testing import expect

from vukery_pg.drawing import status
from vukery_pg.palette import buttons
from vukery_pg.session import Session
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
        expect(status(controls)).to_contain("adding a pop bumper: click the playfield")
        controls.press(*_pixel(controls, (0.5, 0.5)), LEFT)
        pop = controls.session.part("pops_1").shape
        expect((round(pop.at[0], 1), round(pop.at[1], 1))).to_equal((0.5, 0.5))
        expect(controls.placing).to_be_none()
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
        controls.key("1")
        controls.press(*_pixel(controls, (0.5, 0.5)), LEFT)
        controls.key("s", is_accel=True)
        expect((tmp_path / "assets" / "table" / "playfield.png").exists()).to_be(True)
        expect(status(controls)).to_contain("saved design.yaml, drew playfield.png")

    def it_hides_the_help_and_lets_go_of_the_pick(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_pop_left"
        controls.key("h")
        controls.key("escape")
        expect((controls.is_helping, controls.session.picked)).to_equal((False, None))

    def it_says_whats_picked_and_whether_its_saved(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_meteor_1"
        expect(status(controls)).to_equal(
            "s_meteor_1 (drop targets, playfield)  at 0.580, 0.470  270°  0.055 × 0.028   saved",
        )

    def it_turns_and_resizes_the_picked_part_by_steps_while_snapping(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_meteor_1"
        controls.key("r")
        controls.key("r")
        controls.key("r", is_shift=True)
        controls.key("equal")
        box = controls.session.part("s_meteor_1").shape
        expect((box.angle, round(box.width, 4))).to_equal((285.0, 0.0605))

    def it_turns_by_a_degree_when_not_snapping(tmp_path):
        controls = _controls(tmp_path)
        controls.session.picked = "s_meteor_1"
        controls.key("g")
        controls.key("r")
        expect(controls.session.part("s_meteor_1").shape.angle).to_equal(271.0)
        expect(status(controls)).to_contain("not snapping (G)")

    def it_orbits_with_the_arrows_and_looks_from_the_front_again(tmp_path):
        controls = _controls(tmp_path)
        controls.key("left")
        controls.key("down")
        expect(controls.camera.yaw).to_equal(350.0)
        controls.key("f")
        expect((controls.camera.yaw, controls.camera.pitch)).to_equal((0.0, 55.0))


def describe_the_palette():
    def it_chooses_the_kind_whose_button_is_clicked(tmp_path):
        controls = _controls(tmp_path, design=False)
        gate = buttons(SIZE[0])[7]
        controls.press(gate.x + gate.width / 2, 40, LEFT)
        expect(controls.placing).to_equal("gates")
        expect(controls.session.design.parts).to_equal(())

    def it_lays_its_buttons_out_side_by_side_within_the_window(tmp_path):
        laid = buttons(SIZE[0])
        expect([b.words for b in laid][:3]).to_equal(["1 wall", "2 slingshot", "3 pop bumper"])
        expect(laid[-1].x + laid[-1].width <= SIZE[0]).to_be(True)
        expect(laid[1].x > laid[0].x + laid[0].width).to_be(True)
