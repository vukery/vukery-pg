"""Drawing the editor's window, in pyglet: the playfield's picture as the floor, the design's
parts over it, lit from above, and the help and status over them. pyglet is imported as each is
made, and what it makes is kept as ``Any``, as vuk me's dashboard does."""

from pathlib import Path
from typing import Any

from vukery.core.assets import artwork
from vukery.table.design import Box, Design, Disc, Part

from vukery_pg.camera import Camera
from vukery_pg.geometry import Mesh, scene
from vukery_pg.palette import NAMES, WIDE
from vukery_pg.toolbox import Toolbox

NEAR, FAR = 0.01, 60.0        # widths: what the camera sees, from and to
BACKGROUND = (0.08, 0.08, 0.11, 1.0)
HELP = (
    "tools: M move, R rotate, S scale (drag a part), O smooth (brush a wall's corners)   "
    "G: snap, or not\n"
    "parts, 1 to 9: walls and ramps are drawn, a click a point, then Enter; the others go where "
    "you click   Esc: stop   delete: remove\n"
    "⌘C ⌘X ⌘V: copy, cut, paste at the mouse   ⇧H ⇧V: flip across, up and down   "
    "⌘Z ⇧⌘Z: undo, redo\n"
    "drag the table: orbit   shift-drag: pan   scroll: zoom   arrows: orbit   F: front   "
    "T: above   ⌘S: save   P: play   H: help"
)
BAND = (16, 16, 22, 200)      # behind the help and the status line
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
    """Draws the playfield's picture, and the design's parts over it."""

    def __init__(self, game_dir: Path):
        import pyglet
        from pyglet.graphics.shader import Shader, ShaderProgram

        self.lit: Any = ShaderProgram(Shader(LIT, "vertex"), Shader(LIT_FRAGMENT, "fragment"))
        floor = (Shader(FLOOR, "vertex"), Shader(FLOOR_FRAGMENT, "fragment"))
        self.floor: Any = ShaderProgram(*floor)
        self.picture: Any = _picture(pyglet, artwork(game_dir, "playfield")[0])
        self.ground: Any = _ground(self.floor)
        self.parts: Any = None
        self.shown: tuple[Design, str | None] | None = None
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

    def draw(self, window: Any, camera: Camera, grid: float | None) -> None:
        """The floor, with the grid if there's one, and the parts, as the camera sees them."""
        from pyglet import gl

        _look(window, camera)
        self.floor.use()
        self.floor["spacing"] = grid or 0.0
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glEnable(gl.GL_BLEND)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        self._draw(self.floor, self.ground, self.picture)
        self._draw(self.lit, self.parts)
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
    """The palette down the left (:mod:`vukery_pg.toolbox`), the help along the top, and
    what's picked and saved along the bottom: each on a dark band, to read over the table."""

    def __init__(self) -> None:
        import pyglet

        self.batch: Any = pyglet.graphics.Batch()
        behind, front = pyglet.graphics.Group(order=0), pyglet.graphics.Group(order=1)
        font: dict[str, Any] = {"font_size": 11, "color": (235, 235, 245, 255)}
        font["batch"] = self.batch
        self.help: Any = pyglet.text.Label(
            HELP, x=WIDE + 12, y=0, multiline=True, width=1400, anchor_y="top", group=front, **font,
        )
        self.status: Any = pyglet.text.Label("", x=WIDE + 12, y=9, group=front, **font)
        self.help_band, self.status_band = _bands(pyglet, self.batch, behind)
        self.toolbox = Toolbox(self.batch, font)

    def draw(self, window: Any, controls: Any) -> None:
        """Over the table, flat: the palette, the help if it's showing, and the status line."""
        from pyglet.math import Mat4

        pixels = window.get_size()
        width, height = pixels[0] / controls.scale, pixels[1] / controls.scale   # points
        window.projection = Mat4.orthogonal_projection(0, width, 0, height, -255, 255)
        window.view = Mat4()
        self._bands(width, height, controls.is_helping)
        self.status.text = status(controls)
        lit = {controls.adding.kind, controls.session.mode}
        self.toolbox.draw(height, lit, controls.pointer)
        self.batch.draw()

    def _bands(self, width: float, height: float, is_helping: bool) -> None:
        """The help, and the bands behind it and the status line, as wide as the window."""
        self.help.y, self.help.width = height - 10, max(200, width - WIDE - 24)
        self.help.visible = self.help_band.visible = is_helping
        self.help_band.width = self.status_band.width = width - WIDE
        self.help_band.height = self.help.content_height + 18
        self.help_band.y = height - self.help_band.height

def _bands(pyglet: Any, batch: Any, group: Any) -> tuple[Any, Any]:
    """The dark bands behind the help and behind the status line."""
    band: dict[str, Any] = {"color": BAND, "batch": batch, "group": group}
    rectangle = pyglet.shapes.Rectangle
    return rectangle(WIDE, 0, 1, 1, **band), rectangle(WIDE, 0, 1, 30, **band)


def status(controls: Any) -> str:
    """The status line: the picked part, whether it's saved, and what was said just now."""
    import time

    session = controls.session
    if adding := _adding(controls):
        return adding
    part = described(session.part(session.picked)) if session.picked else session.mode
    saved = "changed: ⌘S to save" if session.is_changed else "saved"
    grid = "" if session.grid else "not snapping (G)"
    said = controls.said if time.monotonic() - controls.said_at < SAYING else ""
    return "   ".join(words for words in (part, saved, grid, said) if words)


def _adding(controls: Any) -> str:
    """What to do next, adding a part: or nothing, if one isn't being added."""
    adding = controls.adding
    if adding.placing:
        kind = NAMES[adding.placing].lower()
        return f"adding a {kind}: click the playfield where it goes (Esc: stop)"
    if adding.pen is None:
        return ""
    kind = NAMES[adding.pen.kind].lower()
    done = "Enter: finish" + (", or click the first point to close it" if kind == "wall" else "")
    steps = f"click to put down each point   {done}   delete: undo a point   Esc: stop"
    return f"drawing a {kind}: {steps}"


def described(part: Part) -> str:
    """A part: its name, kind and level, where it is, and how it's turned and how big."""
    named = f"{part.name} ({part.kind.replace('_', ' ')}, {part.level})"
    match part.shape:
        case Box((x, y), width, depth, angle):
            return f"{named}  at {x:.3f}, {y:.3f}  {angle:.0f}°  {width:.3f} × {depth:.3f}"
        case Disc((x, y), radius):
            return f"{named}  at {x:.3f}, {y:.3f}  radius {radius:.3f}"
        case _:
            return named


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
