"""The game's flippers, ball start and drain, edited, and the table played with them."""

import math

from vukery.testing import expect

from vukery_pg.game import Game
from vukery_pg.session import Session
from vukery_pg.things import things

LAYOUT = {
    "flippers": [
        {"name": "left_flipper", "coil": "c_left", "switch": "s_left"},
        {"name": "right_flipper", "coil": "c_right", "switch": "s_right"},
    ],
    "ball_devices": [
        {"name": "bd_trough", "switches": ["s_trough_1"], "tags": ["trough", "drain"],
         "eject_targets": ["bd_lane"], "is_mechanical_eject": False, "eject_coil": "c_eject"},
        {"name": "bd_lane", "switches": ["s_lane"], "tags": [], "eject_targets": ["playfield"],
         "is_mechanical_eject": True, "eject_coil": ""},
    ],
    "switches": [{"name": n, "number": "", "tags": []} for n in
                 ("s_left", "s_right", "s_trough_1", "s_lane")],
    "keyboard": {"z": {"switch": "s_left"}, "/": {"switch": "s_right"}},
    "positions": {"playfield": {}},
    "table": {"section": {
        "devices": {"bd_trough": {"mouth": [0.5, 0.05], "radius": 0.06},
                    "bd_lane": {"mouth": [0.93, 0.1]}},
        "flippers": {"left_flipper": {"pivot": [0.3, 0.15], "rest": -30, "up": 30}},
    }},
}


def _game():
    return Game(LAYOUT)


def describe_the_fixtures():
    def it_finds_the_ball_start_and_the_drain_among_the_devices():
        fixtures = _game().fixturing.fixtures
        expect((fixtures.device("ball_start"), fixtures.device("drain"))).to_equal(
            ("bd_lane", "bd_trough"),
        )

    def it_puts_down_the_machines_next_flipper_then_more_following_a_side():
        fixtures = _game().fixturing.fixtures
        expect(fixtures.place("flippers", (0.7, 0.15))).to_equal("added right_flipper")
        expect(fixtures.section["flippers"]["right_flipper"]["rest"]).to_equal(210.0)
        expect(fixtures.place("flippers", (0.2, 0.6))).to_equal("added left_flipper_2")
        expect(fixtures.section["flippers"]["left_flipper_2"]["follows"]).to_equal("left_flipper")

    def it_moves_the_drain_where_its_put_and_takes_it_with_a_press():
        fixtures = _game().fixturing.fixtures
        fixtures.place("drain", (0.4, 0.08))
        expect(fixtures.section["devices"]["bd_trough"]["mouth"]).to_equal([0.4, 0.08])
        expect(fixtures.near((0.41, 0.08))).to_equal(("devices", "bd_trough"))
        expect(fixtures.is_changed).to_be(True)

    def it_turns_a_flipper_and_scales_it_in_bounds():
        game = _game()
        fixturing = game.fixturing
        expect(fixturing.press((0.33, 0.14))).to_be(True)
        fixturing.drag((0.33, 0.24), "rotate")
        flipper = fixturing.fixtures.section["flippers"]["left_flipper"]
        expect(round(flipper["up"] - flipper["rest"], 6)).to_equal(60.0)
        expect(flipper["rest"] > -30).to_be(True)
        fixturing.drag((0.9, 0.14), "scale")
        expect(fixturing.fixtures.section["flippers"]["left_flipper"]["length"]).to_equal(0.3)

    def it_removes_a_flipper_but_not_the_drain():
        fixturing = _game().fixturing
        fixturing.press((0.33, 0.14))
        expect(fixturing.delete()).to_be(True)
        expect(fixturing.fixtures.section["flippers"]).to_equal({})
        fixturing.press((0.5, 0.05))
        expect(fixturing.delete()).to_be(False)

    def it_saves_where_vuk_mes_f3_saves(tmp_path):
        fixtures = _game().fixturing.fixtures
        fixtures.place("flippers", (0.7, 0.15))
        path = fixtures.save(tmp_path)
        expect(path.relative_to(tmp_path).as_posix()).to_equal("config/environments/development.yaml")
        expect(path.read_text()).to_contain("right_flipper")
        expect(fixtures.is_changed).to_be(False)


def describe_playing():
    def it_plunges_a_ball_from_the_ball_start_and_drains_it(tmp_path):
        game, design = _game(), Session(tmp_path).design
        expect(game.key("space", True, design)).to_contain("pulling the plunger back")
        game.step(0.3)
        expect(game.key("space", False, design)).to_equal("plunged, 50% of the way back")
        (ball,) = game.player.play.table.balls
        expect((ball.x, round(ball.y, 2), ball.vy > 0)).to_equal((0.93, 0.2, True))
        said = [game.step(1 / 60) for _ in range(60 * 12)]
        expect([words for words in said if words]).to_equal(["drained"])

    def it_flips_on_the_games_keys_and_stops_on_esc(tmp_path):
        game, design = _game(), Session(tmp_path).design
        expect(game.key("z", True, design)).to_equal("")
        game.step(0.1)
        (flipper,) = game.player.play.table.flippers
        expect(round(math.degrees(flipper.angle))).to_equal(30)
        expect(game.key("q", True, design)).to_be_none()
        expect((game.stop(), game.is_playing)).to_equal((True, False))

    def it_draws_the_flippers_circles_and_balls(tmp_path):
        game = _game()
        game.plunge(Session(tmp_path).design, 1.0)
        seen = game.seen()
        expect((len(seen.flippers), seen.start is not None, len(seen.balls))).to_equal((1, True, 1))
        expect(things(seen).count > 0).to_be(True)


def describe_without_a_game():
    def it_says_why_theres_nothing_to_place(tmp_path):
        game = Game.load(tmp_path)
        expect(game.fixturing.choose("flippers")).to_contain("need a game")
        expect(game.key("space", True, Session(tmp_path).design)).to_be_none()
        expect(game.seen().flippers).to_equal([])
