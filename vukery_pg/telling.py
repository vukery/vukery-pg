"""What the editor tells: along the top, how to use the tool that's chosen (or the part being
added), and in the info panel (the palette's ⓘ, or I), what goes for every tool: the keys,
the camera, and saving. Plain Python: the words, not their drawing."""

from typing import Any

from vukery_pg.palette import NAMES

USAGE = {
    "move": "Move: drag a part to move it. Pick a wall, slingshot, ramp or gate, then drag one "
    "of its points to move just that point.",
    "rotate": "Rotate: drag a part round its middle (5° at a time, snapping).",
    "scale": "Scale: drag away from a part's middle to grow it, toward it to shrink it. A "
    "slingshot's posts stay their size.",
    "smooth": "Smooth corners: click, or brush, over a sharp corner of a wall to round it: a "
    "solid wall's corners, a drawn wall's or a ramp's bends. Again to round it more.",
    "erase": "Erase: click a wall between two of its points to erase that stretch (lit "
    "under the mouse). A closed wall opens there.",
    "rubber": "Rubber: click a wall or a post to put a rubber on it (dark, and a ball comes off "
    "it livelier), or again to take it off.",
}
INFO = """vuk playground

THE PALETTE, down the left: hover a button for its name and key
    Tools   M move   R rotate   S scale   O smooth corners   E erase a stretch of a wall
            U rubber on a wall or post, or off
    Parts   1 to 9, 0: a wall or a ramp is drawn a click at a time, then Enter (click a wall's
              first point to close it, solid); the others go where you click.   Esc: stop

EDITING
    Delete   remove the picked part (drawing: take back the last point)
    ⌘C  ⌘X  ⌘V   copy, cut, paste at the mouse        ⇧H  ⇧V   flip across, top for bottom
    ⌘Z  ⇧⌘Z   undo, redo        G   snap to the grid, or not

THE GAME'S OWN, at the palette's foot: Flipper, Ball start, Drain
    Shared with vuk me (its F3): set here or there, it's set in both.  Drag, turn, scale as parts.

PLAYING
    Space: hold to pull the plunger back, let go to plunge (or the Plunge button, down the right)
    The game's flipper keys flip, as in vuk me.   Esc: stop

THE CAMERA
    The views down the right: Front, Player (low), Top, Left, Right, Back.   F front, T top
    Drag the table: orbit    shift-drag or middle-drag: pan    scroll: zoom    arrows: orbit

SAVING AND PLAYING
    ⌘S   saves assets/table/design.yaml, and draws the maps vuk me plays on from it:
          playfield.png, and one for each ramp's level. The first save keeps the maps
          already there beside them, as playfield.hand.png.
    P   saves, and plays it in vuk me.     Closing with changes not saved asks again.

Click anywhere, or Esc, to close."""


def usage(controls: Any) -> str:
    """How to use what's chosen: the table being played, a fixture or a part being added, or
    the tool."""
    game = controls.game
    if game.is_playing:
        keys = " and ".join(key.upper() if len(key) == 1 else key for key in game.flip_keys)
        return (f"Playing: hold Space to pull the plunger back, and let go to plunge.   {keys}: "
                "the flippers.   Esc: stop")
    if placing := game.fixturing.placing:
        return f"Adding a {NAMES[placing].lower()}: click the playfield where it goes.   Esc: stop"
    return _adding(controls) or USAGE[controls.session.mode]


def _adding(controls: Any) -> str:
    """What to do next, adding a part: or nothing, if one isn't being added."""
    adding = controls.adding
    if adding.placing:
        kind = NAMES[adding.placing].lower()
        return f"Adding a {kind}: click the playfield where it goes.   Esc: stop"
    if adding.pen is None:
        return ""
    kind = NAMES[adding.pen.kind].lower()
    done = "Enter: finish" + (", or click the first point to close it" if kind == "wall" else "")
    steps = f"click to put down each point.   {done}   Delete: undo a point   Esc: stop"
    return f"Drawing a {kind}: {steps}"
