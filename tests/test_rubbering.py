"""Rubbers on walls and posts: the post added with 0, and the rubber tool (U) putting a rubber
on what's clicked, or taking it off."""

from vukery.testing import expect

from vukery_pg.geometry import COLOURS, RUBBER, scene
from vukery_pg.rubbering import rubbered
from vukery_pg.session import Session
from vukery_pg.window import LEFT

from .test_controls import _controls, _pixel

POST = (0.5, 0.5)


def _colours(design):
    mesh = scene(design)
    colours = mesh.colours
    return {tuple(round(c, 2) for c in colours[i:i + 4]) for i in range(0, len(colours), 4)}


def describe_the_rubber_tool():
    def it_puts_a_rubber_on_a_post_then_takes_it_off(tmp_path):
        session = Session(tmp_path)
        session.add("posts", POST)
        expect(rubbered(session, POST)).to_equal("posts_1: rubber")
        expect(session.part("posts_1").is_rubber).to_be(True)
        expect(rubbered(session, POST)).to_equal("posts_1: bare")
        session.undo()
        expect(session.part("posts_1").is_rubber).to_be(True)

    def it_rubbers_only_walls_and_posts(tmp_path):
        session = Session(tmp_path)
        session.add("pops", POST)
        expect(rubbered(session, POST)).to_equal("")
        expect(session.part("pops_1").is_rubber).to_be(False)

    def it_draws_a_rubber_dark(tmp_path):
        session = Session(tmp_path)
        session.add("posts", POST)
        expect(_colours(session.design)).to_equal({COLOURS["posts"]})
        rubbered(session, POST)
        expect(_colours(session.design)).to_equal({RUBBER})

    def it_keeps_a_rubber_on_a_pasted_copy(tmp_path):
        session = Session(tmp_path)
        session.add("posts", POST)
        rubbered(session, POST)
        copied = session.part("posts_1")
        pasted = session.copy_of(copied, copied.shape)
        expect(session.part(pasted).is_rubber).to_be(True)


def describe_the_keys():
    def it_adds_a_post_with_0_and_rubbers_it_with_u(tmp_path):
        controls = _controls(tmp_path, design=False)
        controls.key("0")
        controls.press(*_pixel(controls, POST), LEFT)
        controls.key("escape")
        controls.key("u")
        controls.press(*_pixel(controls, POST), LEFT)
        (post,) = controls.session.design.parts
        expect((post.kind, post.is_rubber)).to_equal(("posts", True))
        expect(controls.said).to_equal(f"{post.name}: rubber")
