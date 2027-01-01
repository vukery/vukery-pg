"""Drawing the editor's window, in pyglet: the playfield's picture as the floor, the design's
parts over it, lit from above, and the help and status over them. pyglet is imported as each is
made, and what it makes is kept as ``Any``, as vuk me's dashboard does."""

from pathlib import Path
from typing import Any

from vukery.core.assets import artwork
from vukery.table.design import Box, Design, Disc, Part

from vukery_pg.camera import Camera
from vukery_pg.geometry import Mesh, scene
from vukery_pg.infobox import Infobox
from vukery_pg.palette import VIEW_WIDE, WIDE
from vukery_pg.telling import usage
from vukery_pg.things import Things, things
from vukery_pg.toolbox import Toolbox
from vukery_pg.viewbox import Viewbox

NEAR, FAR = 0.01, 60.0        # widths: what the camera sees, from and to
BACKGROUND = (0.08, 0.08, 0.11, 1.0)
BAND = (16, 16, 22, 200)      # behind the tool's usage and the status line
SAYING = 4.0                  # seconds a status message shows
WINDOW_BLOCK = "uniform WindowBlock { mat4 projection; mat4 view; } window;"
LIT = f"""#version 330 core
in vec3 position;
in vec3 normal;
in vec4 colours;
out vec4 colour;
out vec3 facing;
{WINDOW_BLOCK}
void main() {{
    gl_Position = window.projection * window.view * vec4(position, 1.0);
    colour = colours;
    facing = normal;
}}
"""
LIT_FRAGMENT = """#version 330 core
in vec4 colour;
in vec3 facing;
out vec4 drawn;
void main() {
    float light = max(dot(normalize(facing), normalize(vec3(-0.35, -0.55, 1.0))), 0.0);
    drawn = vec4(colour.rgb * (0.4 + 0.6 * light), colour.a);
}
"""
FLOOR = f"""#version 330 core
in vec3 position;
in vec2 corner;
out vec2 uv;
{WINDOW_BLOCK}
void main() {{
    gl_Position = window.projection * window.view * vec4(position, 1.0);
    uv = corner;
}}
"""
# the grid, over the picture: lines ``spacing`` widths apart (none, at 0), and bolder every ten,
# a pixel wide however near they're seen
FLOOR_FRAGMENT = """#version 330 core
in vec2 uv;
out vec4 drawn;
uniform sampler2D picture;
uniform float spacing;
// how much of a grid line a pixel is on: faded out where the lines are under 6 pixels apart
float lines(vec2 across) {
    vec2 step = fwidth(across);
    vec2 off = abs(fract(across - 0.5) - 0.5) / step;
    float line = 1.0 - min(min(off.x, off.y), 1.0);
    return line * clamp(1.0 / max(step.x, step.y) / 6.0 - 1.0, 0.0, 1.0);
}
void main() {
    drawn = texture(picture, uv);
    if (spacing > 0.0) {
        vec2 at = vec2(uv.x, uv.y * 2.0);
        drawn.rgb = mix(drawn.rgb, vec3(1.0), lines(at / (spacing * 10.0)) * 0.4);
        drawn.rgb = mix(drawn.rgb, vec3(1.0), lines(at / spacing) * 0.25);
    }
}
"""
# the floor: two triangles, the table's width and its length, a little under the parts
GROUND = (0, 0, -0.001, 1, 0, -0.001, 1, 2, -0.001, 0, 0, -0.001, 1, 2, -0.001, 0, 2, -0.001)
CORNERS = (0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1)


class Renderer:
    """Draws the playfield's picture, the design's parts over it, and the game's things."""

    parts: Any                # the parts' triangles, as pyglet has them: None, with none
    things: Any               # and the game's flippers, circles and balls'
    shown: tuple[Design, str | None] | None
    seen: Things | None

    def __init__(self, game_dir: Path):
        import pyglet
        from pyglet.graphics.shader import Shader, ShaderProgram

        self.lit: Any = ShaderProgram(Shader(LIT, "vertex"), Shader(LIT_FRAGMENT, "fragment"))
        floor = (Shader(FLOOR, "vertex"), Shader(FLOOR_FRAGMENT, "fragment"))
        self.floor: Any = ShaderProgram(*floor)
        self.picture: Any = _picture(pyglet, artwork(game_dir, "playfield")[0])
        self.ground: Any = _ground(self.floor)
        self.parts = self.things = self.shown = self.seen = None
        pyglet.gl.glClearColor(*BACKGROUND)

    def show(self, design: Design, picked: str | None) -> None:
        """The parts drawn as they are now: built again only when they've changed."""
        if self.shown == (design, picked):
            return
        if self.parts is not None:
            self.parts.delete()
        mesh = scene(design, picked)
        self.parts = _vertices(self.lit, mesh) if mesh.count else None
        self.shown = (design, picked)

    def show_things(self, seen: Things) -> None:
        """The game's flippers, ball start and drain, and the balls: built again as they move."""
        if self.seen == seen:
            return
        if self.things is not None:
            self.things.delete()
        mesh = things(seen)
        self.things = _vertices(self.lit, mesh) if mesh.count else None
        self.seen = seen

    def draw(self, window: Any, camera: Camera, grid: float | None) -> None:
        """The floor, with the grid if there's one, and the parts, as the camera sees them."""
        from pyglet import gl

        _look(window, camera)
        self.floor.use()
        self.floor["spacing"] = grid or 0.0
        _blended(gl)
        self._draw(self.floor, self.ground, self.picture)
        self._draw(self.lit, self.parts)
        self._draw(self.lit, self.things)
        gl.glDisable(gl.GL_DEPTH_TEST)

    def _draw(self, program: Any, vertices: Any, picture: Any = None) -> None:
        from pyglet import gl

        if vertices is None:
            return
        program.use()
        if picture is not None:
            picture.bind(0)
        vertices.draw(gl.GL_TRIANGLES)
        program.stop()


class Hud:
    """Over the table, flat: the palette down the left (:mod:`vukery_pg.toolbox`), the views
    down the right (:mod:`vukery_pg.viewbox`), how to use the chosen tool along the top, what's
    picked and saved along the bottom, and the info panel (:mod:`vukery_pg.infobox`) over all,
    when it's open."""

    def __init__(self) -> None:
        import pyglet

        self.batch: Any = pyglet.graphics.Batch()
        behind, front = pyglet.graphics.Group(order=0), pyglet.graphics.Group(order=1)
        font: dict[str, Any] = {"font_size": 11, "color": (235, 235, 245, 255)}
        font["batch"] = self.batch
        self.usage: Any = pyglet.text.Label(
            "", x=WIDE + 12, y=0, multiline=True, width=900, anchor_y="top", group=front, **font,
        )
        self.status: Any = pyglet.text.Label("", x=WIDE + 12, y=9, group=front, **font)
        self.usage_band, self.status_band = _bands(pyglet, self.batch, behind)
        self.toolbox, self.viewbox = Toolbox(self.batch, font), Viewbox(self.batch, font)
        self.infobox = Infobox(self.batch, font)

    def draw(self, window: Any, controls: Any) -> None:
        """The palette, the views, the usage, the status line, and the info panel if open."""
        size = _flat(window, controls.scale)
        self.usage.text, self.status.text = usage(controls), status(controls)
        self._bands(*size)
        lit = {controls.adding.kind, controls.session.mode}
        self.toolbox.draw(size[1], lit, controls.pointer)
        lit_views = {controls.camera.seen, "plunge" if controls.game.is_playing else None}
        self.viewbox.draw(size, lit_views, controls.pointer)
        self.infobox.draw(size, controls.is_informing)
        self.batch.draw()

    def _bands(self, width: float, height: float) -> None:
        """The usage, and the bands behind it and the status line, between the strips."""
        between = width - WIDE - VIEW_WIDE
        self.usage.y, self.usage.width = height - 10, max(200, between - 24)
        self.usage_band.width = self.status_band.width = between
        self.usage_band.height = self.usage.content_height + 18
        self.usage_band.y = height - self.usage_band.height


def _flat(window: Any, scale: float) -> tuple[float, float]:
    """The window drawn on flat, in points (``scale`` pixels each): how big it is in them."""
    from pyglet.math import Mat4

    pixels = window.get_size()
    size = (pixels[0] / scale, pixels[1] / scale)
    window.projection = Mat4.orthogonal_projection(0, size[0], 0, size[1], -255, 255)
    window.view = Mat4()
    return size


def _bands(pyglet: Any, batch: Any, group: Any) -> tuple[Any, Any]:
    """The dark bands behind the usage and behind the status line."""
    band: dict[str, Any] = {"color": BAND, "batch": batch, "group": group}
    rectangle = pyglet.shapes.Rectangle
    return rectangle(WIDE, 0, 1, 1, **band), rectangle(WIDE, 0, 1, 30, **band)


def status(controls: Any) -> str:
    """The status line: the picked part, whether it's saved, and what was said just now."""
    import time

    session = controls.session
    part = described(session.part(session.picked)) if session.picked else ""
    saved = "changed: ⌘S to save" if session.is_changed else "saved"
    grid = "" if session.grid else "not snapping (G)"
    said = controls.said if time.monotonic() - controls.said_at < SAYING else ""
    return "   ".join(words for words in (part, saved, grid, said) if words)


def described(part: Part) -> str:
    """A part: its name, kind and level, where it is, and how it's turned and how big."""
    rubber = ", rubber" if part.is_rubber else ""
    named = f"{part.name} ({part.kind.replace('_', ' ')}{rubber}, {part.level})"
    match part.shape:
        case Box((x, y), width, depth, angle):
            return f"{named}  at {x:.3f}, {y:.3f}  {angle:.0f}°  {width:.3f} × {depth:.3f}"
        case Disc((x, y), radius):
            return f"{named}  at {x:.3f}, {y:.3f}  radius {radius:.3f}"
        case _:
            return named


def _blended(gl: Any) -> None:
    """Depth tested, and see-through colours blended."""
    gl.glEnable(gl.GL_DEPTH_TEST)
    gl.glEnable(gl.GL_BLEND)
    gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)


def _look(window: Any, camera: Camera) -> None:
    """The window's projection and view, as the camera sees."""
    from pyglet.math import Mat4, Vec3

    width, height = window.get_size()
    aspect = width / max(1, height)
    window.projection = Mat4.perspective_projection(aspect, NEAR, FAR, camera.fov)
    window.view = Mat4.look_at(Vec3(*camera.eye), Vec3(*camera.target), Vec3(0.0, 0.0, 1.0))


def _ground(program: Any) -> Any:
    """The floor: the table's width and length, for the playfield's picture."""
    from pyglet import gl

    return program.vertex_list(6, gl.GL_TRIANGLES, position=("f", GROUND), corner=("f", CORNERS))


def _picture(pyglet: Any, path: Path) -> Any:
    """The playfield's picture, as a texture: the file closed after."""
    with path.open("rb") as opened:
        return pyglet.image.load(str(path), file=opened).get_texture()


def _vertices(program: Any, mesh: Mesh) -> Any:
    from pyglet import gl

    return program.vertex_list(
        mesh.count,
        gl.GL_TRIANGLES,
        position=("f", mesh.positions),
        normal=("f", mesh.normals),
        colours=("f", mesh.colours),
    )
