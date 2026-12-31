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

## Parts

Keys 1 to 9: Wall, Slingshot, Pop bumper, Target, Drop target, Rollover, Spinner, Gate, Ramp.

- **Walls and ramps are drawn.** Click to put down each point, then **Enter** to finish. Delete
  takes back the last point; Esc throws the drawing away. A point lands on a nearby corner of
  another part, else on the grid.
  - A wall finished with Enter is a **drawn wall**: a rail 0.012 widths thick along the points.
  - Clicking a wall's first point again closes it into a **solid wall**: the points are its
    outline, filled.
- **The others are placed.** They follow the mouse; a click puts them down.
- **A slingshot** stands on three posts, ¾" across (0.0185 widths' radius), its rubber wrapped
  round them. Its points are the posts' middles: drag one to move that post, and the rubber
  follows. Scaling moves the posts apart and keeps them their size. Its kicking face runs from
  its first post to its last.

## Editing

| Keys | |
|---|---|
| Delete | Remove the picked part (drawing: take back the last point) |
| ⌘C ⌘X ⌘V | Copy, cut, paste at the mouse |
| ⇧H ⇧V | Flip the picked part left for right, top for bottom |
| ⌘Z ⇧⌘Z | Undo, redo |
| G | Snap to the grid (0.005 widths), or not |
| Esc | Close the info panel; stop adding or erasing, and let go of the pick |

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
