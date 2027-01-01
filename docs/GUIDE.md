# vuk playground: the guide

A running guide to the editor, kept here while it changes fast. vukery's own docs cover the
design format (`assets/table/design.yaml`) and `vuk out`; this covers the editor.

Run it from a game: `uv run vuk playground`.

## The window

- **Down the left, the palette.** The tools, then the parts, then **ⓘ**. Hover a button for its
  name and key. The chosen one is lit orange.
- **Along the top, how to use what's chosen.** One line for the tool, or for the part being
  added.
- **Down the right, the views.** Front, Player (low, the player's eye), Top, Left, Right and Back.
  The one the camera's at is lit, until the camera moves.
- **Along the bottom, the status.** What's picked, whether it's saved, and what just happened.
- **ⓘ (or I)** opens a panel with the keys, the camera and saving. Click anywhere, or Esc, to
  close it.

## Tools

| Tool | Key | What it does |
|---|---|---|
| Move | M | Drag a part to move it. Pick a wall, slingshot, ramp or gate, then drag one of its points to move just that point. |
| Rotate | R | Drag a part round its middle, 5° at a time while snapping. |
| Scale | S | Drag away from a part's middle to grow it, toward it to shrink it. |
| Smooth corners | O | Click, or brush, over a sharp corner of a wall to round it, 0.03 widths round. Again to round it more. |
| Erase | E | Click a wall between two of its points: that stretch goes, and only that. |
| Rubber | U | Click a wall or a post to put a rubber on it, or again to take it off. |

### Smoothing

Smoothing rounds a corner where two straight sides meet into an arc. Choose **O**, then click
right on the corner, or drag over several. It works on:

- a **solid wall's** corners (one you closed, or placed with the wall button's click);
- a **drawn wall's** bends, and a **ramp's** bends (not their ends).

A corner that's already round, or nearly straight, is left alone. A slingshot doesn't need it:
its rubber already wraps round its posts.

### Erasing

Choose **E**, and the stretch of wall under the mouse, between two of its points, is lit. Click
and it goes, and only it: one stretch a click. Undo puts it back.

- **An open wall** is left in two pieces, or one if the stretch was at an end. The first keeps
  the wall's name; the other gets the next free one (`walls_2`…).
- **A closed wall** (one you closed, or placed) opens where it's clicked, and becomes a line
  round where its outline was, 0.012 thick.
- **A wall drawn before walls were lines** (saved as an outline round its line) is its line
  again, as thick as it was, and loses the stretch clicked.
- A slingshot is never erased.

### Rubbers

A wall or a post with a rubber on it is drawn dark, and the map paints it navy (0, 0, 128). A
ball comes off a rubber livelier: at 0.8 of the speed it hit with, to a bare wall's 0.45. A
slingshot's or a pop bumper's kicking blue counts as rubber too. Choose **U**, then click a wall
(any kind: drawn, solid, or a rail) or a post; click again to take the rubber off. The status
line says which it is now, and the part's name says `rubber` while it's picked. A copy keeps
its rubber. In `design.yaml` it's `rubber: true`.

## Parts

Keys 1 to 9, then 0 (the game's Flipper, Ball start and Drain are below them, mouse only): Wall, Slingshot, Pop bumper, Target, Drop target, Rollover, Spinner, Gate, Ramp, Post.

- **Walls and ramps are drawn.** Click to put down each point, then **Enter** to finish. Delete
  takes back the last point; Esc throws the drawing away. A point lands on a nearby corner of
  another part, else on the grid.
  - A wall finished with Enter is a **drawn wall**: a rail 0.012 widths thick along the points.
  - Clicking a wall's first point again closes it into a **solid wall**: the points are its
    outline, filled.
- **The others are placed.** They follow the mouse; a click puts them down.
- **A gate** is drawn as its map paints it. A one-way gate is green on the side a ball comes
  through from and red on the side it can't come back through; rotate it to turn which way it
  lets a ball through. A gate shut both ways is red alone.
- **A post** is bare metal, ¾" across (0.0185 widths' radius): scale it for a bigger one, and
  put a rubber on it with the Rubber tool.
- **A slingshot** stands on three posts, ¾" across (0.0185 widths' radius), its rubber wrapped
  round them. Its points are the posts' middles: drag one to move that post, and the rubber
  follows. Scaling moves the posts apart and keeps them their size. Its kicking face runs from
  its first post to its last.

## The game's flippers, ball start and drain

At the foot of the palette: **Flipper**, **Ball start** and **Drain**. They aren't in the
design: they're the game's own `table:` section, the one vuk me plays from and its F3 saves
(`config/environments/development.yaml`). Set them here or in vuk me, and they're set in both.

- **A flipper** is put down where you click: the machine's next flipper not placed yet (left of
  the middle, it rests pointing right and down; right of it, left and down), or, once they all
  are, one more that follows the machine's flipper on that side. Drag it to move it, turn it in
  Rotate, lengthen it in Scale; Delete takes it away.
- **The ball start** is the shooter lane's ball (the game's mechanical-eject device): click to
  move it there.
- **The drain** is the trough's mouth (the device tagged trough or drain): click to move it;
  scale it to make it bigger or smaller.
- They need the game's config (`config/`): without one, they say so.
- ⌘S saves them with the design. Undo doesn't cover them yet.

## Playing

The table can be played as vuk me plays it, from the design as it is now (saved or not), with
no game running: every flipper's on and every slingshot and pop bumper kicks.

- **Space**: hold to pull the plunger back (all the way in 0.6 seconds), let go to plunge. A
  ball's put at the ball start first, if there's none there. **Plunge**, down the right,
  plunges all the way.
- **The game's flipper keys** flip (Z and / in COMBAT), from its `keyboard:` config; left and
  right shift, if it gives the flippers none.
- A ball into the drain goes, and the status says "drained"; into another device's mouth, it
  says which.
- **Esc** or **Stop** stops playing. Plunging with no ball on the table plays the design as it
  is then, so edits show at the next plunge.

## Editing

| Keys | |
|---|---|
| Delete | Remove the picked part (drawing: take back the last point) |
| ⌘C ⌘X ⌘V | Copy, cut, paste at the mouse |
| ⇧H ⇧V | Flip the picked part left for right, top for bottom |
| ⌘Z ⇧⌘Z | Undo, redo |
| G | Snap to the grid (0.005 widths), or not |
| Esc | Close the info panel; stop playing; stop adding, and let go of the pick |

(Ctrl in place of ⌘ on Linux.)

## Camera

- The **views** down the right, or **F** (front) and **T** (top).
- **Drag** where there's no part: orbit. **Shift-drag** or middle-drag: pan. **Scroll**: zoom.
- **The arrows** orbit 10° at a time.

## Saving and playing

- **⌘S** saves `assets/table/design.yaml`, and draws the maps vuk me plays on from it:
  `playfield.png`, and one for each ramp's level.
- **The first save** in a game with no design yet keeps each map already there beside it, as
  `playfield.hand.png` (or `.hand.2.png`, if that's taken), and the status line says so.
- **P** saves, and plays it in vuk me beside the editor.
- Closing with changes not saved asks again: close a second time, soon, to lose them.
