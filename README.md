# vukery-pg

vukery's playground: design a pinball table in 3D, and play it in `vuk me`.

vukery-pg edits a game's table design, `assets/table/design.yaml`: its walls, slingshots, pop
bumpers, targets, drop targets, rollovers, spinners, gates and ramps. Saving draws the maps that
[vukery](https://github.com/vukery/vukery)'s balls roll on in `vuk me`, as `vuk out` does.

In the game's folder, with vukery 0.4.6 or later:

```console
uv add --dev "vukery-pg @ git+https://github.com/vukery/vukery-pg@main"
uv run vuk playground
```

The design's format and the rest of the editor's keys are in vukery's docs:
[Editing the design in 3D](https://vukery.com/tools/table/#editing-the-design-in-3d-vuk-playground).

**Status: early.** Parts are moved, added and removed on the playfield, and a wall's points are
dragged one at a time. Not yet: heights, flippers and devices, the switch and coil names from
the game's config, and the art.
