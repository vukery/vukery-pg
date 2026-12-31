"""Drawing the editor's window, in pyglet: the playfield's picture as the floor, the design's
parts over it, lit from above, and the help and status over them. pyglet is imported as each is
made, and what it makes is kept as ``Any``, as vuk me's dashboard does."""

from pathlib import Path
from typing import Any

from vukery.core.assets import artwork
from vukery.table.design import Design

from vukery_pg.camera import Camera
from vukery_pg.geometry import Mesh, scene

NEAR, FAR = 0.01, 60.0        # widths: what the camera sees, from and to
BACKGROUND = (0.08, 0.08, 0.11, 1.0)
HELP = (
    "drag: move a part, or a picked wall's point   right-drag: orbit   "
    "shift+right-drag: pan   scroll: zoom\n"
    "1 wall  2 slingshot  3 pop  4 target  5 drop target  6 rollover  7 spinner  8 gate  "
    "9 ramp: added at the mouse   delete: remove it\n"
    "⌘Z / ⇧⌘Z: undo / redo   ⌘S: save, and draw the maps   P: save, and play in vuk me   "
    "T: from above   H: this help"
)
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
FLOOR_FRAGMENT = """#version 330 core
in vec2 uv;
out vec4 drawn;
uniform sampler2D picture;
void main() { drawn = texture(picture, uv); }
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

    def draw(self, window: Any, camera: Camera) -> None:
        """The floor and the parts, as the camera sees them."""
        from pyglet import gl

        _look(window, camera)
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
    """The help along the top, and what's picked and saved along the bottom."""

    def __init__(self) -> None:
        import pyglet

        self.batch: Any = pyglet.graphics.Batch()
        font: dict[str, Any] = {"font_size": 11, "color": (235, 235, 245, 255)}
        font["batch"] = self.batch
        self.help: Any = pyglet.text.Label(
            HELP,
            x=10,
            y=0,
            multiline=True,
            width=1400,
            anchor_y="top",
            **font,
        )
        self.status: Any = pyglet.text.Label("", x=10, y=10, **font)

    def draw(self, window: Any, controls: Any) -> None:
        """Over the table, flat: the help, if it's showing, and the status line."""
        from pyglet.math import Mat4

        width, height = window.get_size()
        window.projection = Mat4.orthogonal_projection(0, width, 0, height, -255, 255)
        window.view = Mat4()
        self.help.y, self.help.width = height - 10, max(200, width - 20)
        self.help.visible = controls.is_helping
        self.status.text = status(controls)
        self.batch.draw()


def status(controls: Any) -> str:
    """The status line: the picked part, whether it's saved, and what was said just now."""
    import time

    session = controls.session
    picked = session.part(session.picked) if session.picked else None
    part = f"{picked.name} ({picked.kind.replace('_', ' ')}, {picked.level})" if picked else ""
    saved = "changed: ⌘S to save" if session.is_changed else "saved"
    said = controls.said if time.monotonic() - controls.said_at < SAYING else ""
    return "   ".join(words for words in (part, saved, said) if words)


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
