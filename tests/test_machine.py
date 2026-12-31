"""The game's machine, as vuk me sees its table: read without starting it."""

from pathlib import Path

from vukery.testing import expect

from vukery_pg.machine import layout

COMETS = Path(__file__).parents[2] / "vukery" / "examples" / "comets"


def describe_the_layout():
    def it_reads_a_games_flippers_and_ball_devices_as_vuk_me_does():
        found, why = layout(COMETS)
        expect(why).to_equal("")
        expect(len(found["flippers"]) >= 2).to_be(True)
        expect(any(d["is_mechanical_eject"] for d in found["ball_devices"])).to_be(True)

    def it_says_why_not_without_a_games_config(tmp_path):
        expect(layout(tmp_path)).to_equal(
            (None, "no config/ here: flippers, the ball start and the drain need a game"),
        )

    def it_says_whats_wrong_with_a_games_config(tmp_path):
        (tmp_path / "config").mkdir()
        (tmp_path / "config" / "machine.yaml").write_text("not_a_section: 1\n")
        found, why = layout(tmp_path)
        expect((found, why.startswith("the game's config:"))).to_equal((None, True))
