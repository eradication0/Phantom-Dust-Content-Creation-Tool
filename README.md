# Phantom Dust Blender Add-On

Build custom maps for **Phantom Dust** (2017 Windows release) in **Blender 5.3** and play them in the game.
You model the map in Blender, tag a few collections, and export. The add-on writes the game's own map
files (`stNN.dat` and `stNN.alr`) and can install them for you.

| Map feature | Status |
|---|---|
| Visible stage with your own textures and baked lighting | Works in game |
| Collision with surface types (floors, walls, slopes) | Works in game |
| Spawn points and orb points (several layouts) | Works in game |
| Character shadows | Works in game |
| Props and breakables (hits to break, debris damage, debris stays) | Works in game |
| Jump pads | Works in game |
| Effects: steam, sparks, smoke | Works in game |
| Your own sky and background | Works in game |
| Game lighting for the stage and characters (sun direction and colours) | Works in game |
| Fog | Not possible: the PC version ignores fog |
| Materials: highlight colour and shininess, shine mask, normal maps, reflection maps | New in 1.1, in-game test pending |
| Transparent materials (checkbox and slider) | New in 1.3 |
| Scrolling textures (water, lava, glow; speeds per layer) | New in 1.3, works in game |
| Stage shadow casters (import, Stretch/Fix Shadow Casters) | New in 1.3 |
| Scale guides: the player model on spawns, the aura capsule on orbs (viewport only) | New in 1.3 |
| Characters: load, animate, export over a battle character | Works in game |
| Characters: texture export / extract / import, readable bone names, shine paint, extended Check | New in 1.3 |

Skill animations/projectiles are planned later.

## What's new in 1.7.0

- **Game Destructibles** (Add at 3D cursor): a dropdown of all 209 breakable objects from the game's own maps,
  grouped by map. **Paste** puts the chosen one at the 3D cursor with its model, colliders, broken pieces, debris,
  behaviour and sounds, in a collection of its own under Objects; pasting it again adds another copy to that
  collection.
- **Map limits** at the bottom of the Map section: visual and collision triangles, the debris grid, placed objects,
  stage models, spawns, materials, textures, draws and the last export's model file size, against the game's limits.
- **Model file too big**: a big red warning when the exported .alr is over the game's safe size (about 26 MB).
- **Debris grid**: large maps no longer crash on load. The breakable-object grid is only used when the map has
  breakable objects and fits the game's grid; otherwise collision is written without it (with a warning when
  breakables lose their debris collision).
- **Bake broken pieces** (checkbox, on by default): break_, stay_ and debris_ parts are baked in a second pass with
  their own object hidden, inside the same progress bar. The viewports switch to wireframe while baking (no more
  stalls after the UV step) and come back afterwards.
- **Wireframes come back**: an object that stops being a collider or shadow caster (moved to Visuals, renamed)
  is drawn solid again.
- Smoother viewport with Game Preview on (no more per-frame updates of the view direction).
- Jump pads show their purple particles again.

## What's new in 1.6.0

- **Moving objects**: two new object types, **Always Animate** (moves all the time) and **Break to Animate** (stands
  still until it is broken, then plays its animation). Animate them with ordinary Blender keyframes (location,
  rotation); their collision moves with them. Needs a Phantom Dust: Rebirth build with the moving-objects patch.
- **Fast keyframe export**: moving objects are sampled only where their motion curves, not every 2 frames across
  the whole action; two keyframes minutes apart export instantly instead of taking minutes.
- **Add at 3D cursor in categories**: Misc (Jump Pad, Steam Pipe VFX, Restriction Wall), Breakables (Inertia,
  Fall Down, Collider) and Animateables (Always Animate, Break to Animate). The old Breakable Box is gone.
- **Jump pads**: a viewport gizmo shows how high a pad launches the character, and a checkbox adds the purple
  particle effect around it.
- **Fix Lighting** button, always available in the panel.
- **Baking**: point lights are baked into the light maps again (broken by the normal-map update).
- **Collider objects** keep their collider look; they no longer get their surface texture back.
- **Game Preview** closer to the game: scrolling textures, glow and real-time lights match the baked look.
- **Publish**: clearer error when the GitHub token can't create releases on the mod's repository.

## What's new in 1.5.1

- **Show Baked Lighting keeps material slots**: each slot's link (Data / Object) and Object-level material are saved
  before the preview and put back exactly when it ends (Bake Lighting ends it when it starts); a temporary copy picked
  from the browse list gives way to the real material it stands for. Fix found by a friend of the project.
- **Show Baked Lighting in Edit Mode** no longer fails on normal-mapped / shiny materials: they show the plain
  light-map preview there, the full one again in Object Mode.
- **Black objects**: a selected mesh whose PD material reads PD_Light but has none gets a white one; the material
  panel warns when PD_Light is black all over, with **Reset PD_Light to White** (keeps the shine mask).
- **Install into the game** is on by default when exporting.

## What's new in 1.5.0

- **Object Behaviour dropdown**: every game object type (category-type) is listed with a short description, measured
  in game on a 51-pad debris test map; hover for details. Usable types first, the ones that don't work marked.
  Types that move their debris instead of their pieces export the `break_` parts as that debris (one body players
  can stand on); `stay_` parts appear after breaking and stay.
- **Add at 3D cursor**: Inertia Breakable (pieces fly, 5 s), Fall Down Breakable (pieces fall, 3 s) and Collider
  Breakable (one walkable body falls, a few seconds) at the top of the list.
- **Export warnings** for two map problems that stop broken pieces and debris from showing or make them fall through
  the floor: breakables more than 720 game units from the map centre along X or Z, and collision triangles far away
  from the rest of the map (shown with their Blender location).
- The export keeps the game original's OC / OE / OA sections, writes new pieces with value 3 and new debris with
  root values 0, and no longer turns an imported piece value of 0 into 4. Notes: the project's DEBRIS_BEHAVIOUR doc,
  tools/debris_test_map.py and tools/debris_diag_map.py.

## What's new in 1.4.1

- **Shininess** works the other way round: higher = a stronger, wider shine (stored as the game's specular power,
  127 - Shininess). Materials from older files are converted when they open.
- **Bake Lighting keeps normal maps and shine**: the game's light-map shader (lbts) has no sun term, so materials with
  a normal map or a Specular Color now keep their own shader (sbts / sbtsrefs) and get the bake as vertex shade, in
  game and in Show Baked Lighting. Other materials still use the light map.

## What's new in 1.4

- **Round-trip rebuild**: a game map imported and exported again is built entirely from the Blender scene and comes
  back equal to the original (all 37 stage files tested); see `ROUNDTRIP_FIXES.md` and `FIELD_MAP.md`.
- **AI Nav Mesh** (`com/stNN/comdataV.cad`): imported with maps into a Nav_Mesh collection (drawn pink), exported and
  installed with the map, and **Generate Nav Mesh** builds one from the collision for maps that have none.
- **Release** panel: preview.png, the mod-info.ini fields and the map file name; **Build Release Zip** packs the map
  as a Rebirth mod release, **Publish to GitHub** makes the release (GitHub token in the add-on preferences).
- Limits in the Map panel: destructibles, placed objects, nav mesh; the collision guide is 40k triangles.
- Destructibles without a `collider_` part use their own mesh as the collider (the old default box also took in the
  shadow volume and came out too big).
- Scrolling textures: speeds named after the material slots (Diffuse, Normal Map, Normal Map 2); Glow drawn
  additively in Blender. The scale guide's dummy faces the spawn direction.

## What's new in 1.3

- **Transparent** checkbox and **Transparency** slider on the Phantom Dust material (the game's see-through
  shaders; survives import and export of the game's own maps).
- **Scrolling Textures** on the Phantom Dust material: colour, normal map A and normal map B each with an X / Y
  speed; Solid, See-through or Glow. Uses the sky's cloud shader, lit by the map's light.
- The 20 MiB model data limit is checked on export, and unused textures and vertex data of the replaced map are
  stripped.
- Light baking: point lights in the Lighting collection, over-bright light in the light map's alpha, a more
  faithful preview; fixed a crash at the end of a bake.
- Shadow casters: imported with maps, **Stretch/Fix Shadow Casters** stretches them away from the sun.
- Breakable objects: break and debris sounds to pick per collection.
- Hide / Show Broken Parts button; colliders drawn as light-green wireframes.
- Scale guides: Edgar T-posing on every spawn and the aura capsule on every orb (never exported).
- Characters: **Export Textures of Selected**, **Extract All** / **Import** textures (converted to the game's
  format), cut-out and shine alpha shown correctly, the lighting lookup and the shine mask kept on export,
  **Readable Bones** (game names kept and exported), **Shine Paint** vertex paint layer, and a **Check** that
  covers textures, bones, weights, UVs and materials.

You need your own copy of the game. This repository contains no game files.

## Install

1. Get `phantom_dust_stage-<version>.zip` (from the releases, or build it: `python tools/build_addon.py`
   writes it to `dist/`).
2. Blender 5.3: **Edit > Preferences > Get Extensions**, menu (top right) **> Install from Disk**, pick the zip.
3. **Edit > Preferences > Add-ons > Phantom Dust Stage**: set **Game data folder** to the game's
   `Assets\Data` folder (the one with `Map\st04.dat` in it).

Everything is in the 3D View sidebar: press **N**, tab **Phantom Dust**.

## Quick start

1. **New Map Setup** (sidebar). In an empty scene it makes the tagged collections, a 30 m floor with its
   collider, one spawn layout (4 spawns, 3 orbs each), a jump pad in the middle and a sun.
2. Model your map under **Visuals**. Put simple shapes for what players stand on and bump into under
   **Colliders**. Move the spawns and orbs where you want them.
3. **Bake Lighting** (sidebar): bakes the sun and sky light into the stage's colours.
4. **Export...**: pick the map it **Replaces**, tick **Install into the game**, save anywhere outside the game
   folder. The game's own files are backed up first.
5. Start the game and play that map. **Restore Game Original** (sidebar) puts the game's own files back.

`examples/build_example_map.py` builds a complete example (walls, pillars, ramp, platform, crates, benches, a
jump pad, effects, sky and background) and exports it:

```
blender -b --factory-startup --python examples/build_example_map.py -- <Assets/Data folder> <out_dir>
```

## Building a map

Tags go on **collections**, in **Collection Properties > Phantom Dust**. Objects inside need no tags.
1 Blender metre = 10 game units (the default scale).

**Visuals**: the visible stage. Each material's image is the texture (power-of-two sizes are best; larger than
1024 is resized). Lighting is a colour attribute named **`PD_Light`**: the game multiplies the texture by it.
Bake Lighting fills it; you can also paint it. Images whose names match one of the game original's textures
reuse that texture. Keep each triangle within 8 texture repeats (larger UVs are clamped).

**Materials** (Material Properties > **Phantom Dust Material**): stage materials use the **PD Stage Shader**, a
node group with only the settings the game's stage shaders have. New Map Setup and Import use it; **Make
Phantom Dust Material** converts any material (its image becomes the Diffuse texture).
- **Maps**: **Diffuse** (the texture), **Normal Map** (OpenGL style, green up; set the image to Non-Color; its alpha
  also masks the highlight; **Strength** scales the bumps: the game has no such setting, so the exporter rescales
  the map's pixels), **Reflection Map** (a sphere map added on top). Which maps are set picks the game
  shader: simple (`sd`), normal map (`sbts`), reflection (`sdrefs`) or both (`sbtsrefs`); the panel shows which.
- **Highlight**: **Specular Color** (colour and strength of the sun's shine; black = none, as on most of the game's
  surfaces; the game uses dark to mid grey, about 0.1-0.5, and full colours are very strong) and **Shininess** (how
  exactly a face must face the sun's reflection to shine: low = most sunlit faces glow, high = only faces at the
  right angle; the game uses 2-80). The game works the shine out per vertex, so a flat face shines evenly all over:
  there is no small highlight spot. Curved or bevelled shapes show it best.
  **Shine Mask** says where the highlight and reflection show: one value, or **Paint Shine Mask** (brush button) to
  paint it (white = shine). **Reflection Strength** scales the reflection map.
- **Lighting**: **Baked Light** = the `PD_Light` colour attribute that Bake Lighting fills. Normal-mapped surfaces
  are lit by the game's sun and use only the bake's red channel, as shade.
There is no roughness, metalness or emission in the game's stage shaders: Shininess is the closest to roughness.
- **Game Preview** (on by default; sidebar and material panel): in Material Preview, PD materials show what the
  game draws, worked out like the game's shader: texture x baked light x (sun x facing + ambient), plus the shine,
  using the scene's Sun and the Phantom Dust Lighting colours, in the game's colour space. Set Color Management to
  **Standard** (New Map Setup does) so the colours match. Approximate: the ambient is one colour (the game blends
  two), and the shine's view term assumes a value not yet read from the game. Bake Lighting switches it off while
  baking.
Materials that don't use the PD Stage Shader export their image with no highlight.

**Sky and background**: child collections of Visuals named `Sky...` and `Background...`, exported when
**Replace background and sky** is ticked (otherwise the map's own animated sky stays). A big inward-facing
sphere textured with a gradient works as a sky; give it a white `PD_Light`. They use the simple shader, so they
don't animate.

**Colliders**: every mesh inside (and in child collections) becomes collision. Faces must point the way players
stand on or hit them (Blender face normals; check with Face Orientation). **Surface type** (hex) on a collection
applies to its children: `08` (the default) for floors and walls, `07` for slopes. Players who drop below game
height 0 are put back on the map by the game, so no kill floor is needed, but every floor must stay above 0 (the
export warns). Special walls: `12` stops players only (camera and attacks pass), `1F` stops only the camera (keeps
it inside the arena), `14` stops walking but lets a jump through. The dropdown's tooltips explain each one.

**Spawn Points**: each child collection is one layout (`LAYOUT_1`, `LAYOUT_2`...). In a layout each spawn is an
empty whose **+Y axis is the facing** (Blender's green arrow) with exactly **3 child empties** as its orb points.
Each layout needs as many spawns as the game original has (4 in most maps). With fewer layouts than the map
has, they are repeated; the game picks one per match.

**Objects** (props, breakables, jump pads): an Objects collection holds one child collection per object type.
Every mesh directly in a type collection is one placement (use linked duplicates; turn about Z only; scale 1).
Model the object around the world origin. On the type collection:
- **Behaviour**: the game's own object classes: Solid, Break Scatter, Break Roll, Crumble, Break Touch, Wall,
  Wall Crumble, Ceiling, Pillar, Jump Pad.
- Breakables: **Hits to break**, **Debris damage**, **Debris stays**, and optional child collections `Broken`
  (each mesh is one piece) and `Debris`. Debris speed is set by the game from the piece's size (lighter pieces
  fly faster, up to a fixed limit).
- Jump pads: **Jump power** (the game's pads use 100-250; 200 launches a player about twice a 6 m wall).
- Optional child collection `Collider`, or `collider_` child objects (default: the placement's own mesh).

**Effects**: an Effects collection holds one child collection per effect type (**Effect**: Steam, Sparks,
Smoke). Every object in it (empties work well) is one placement: location, turn about Z, and scale.

**Lighting** (Scene Properties > **Phantom Dust Lighting**, tick the header): the game lights the stage, objects
and effects with one light and characters with another. Each has a **Light** colour and an **Ambient** colour
(the shaded side). **Sun**: the game's light follows this Sun's direction; use the sun you baked with. The game
multiplies the stage's baked colours by its light, so keep the stage colours near the defaults unless you want
a tint. Off: the game original's lighting is kept.

## Export

**File > Export > Phantom Dust Stage (.dat)** or the sidebar's **Export...**:
- **Replaces**: the map slot the map takes over (the game only loads its own maps). That map supplies
  what the scene doesn't have: without Colliders, Spawn Points or Visuals its own are kept.
- **Clean slate** (on for new maps): removes the game original's own props and effects.
- **Replace background and sky**, **Character shadows** (on).
- **Install into the game**: copies the result over the map in the game data folder, after backing up the
  game's files once into `Map\pd_addon_backup`. Exports start from the game's own files (the backup), never
  from a map installed earlier, except for a scene imported from a map file of the same slot (an earlier
  export): that one is exported on top of the file it came from, so what you did not edit since stays as it is
  and an edit you take back gives that file back. Without it, copy `stNN.dat` and `stNN.alr` over the game's
  yourself.

Everyone in an online match should have the same map installed.

**Editing an existing map** (secondary): **Import Game Original...** loads a map's collision, spawns and (with
**Visible model**) its stage, background and sky with textures. Edit and export back to the same slot; Clean
slate is off for imported maps so their objects stay. What you did not edit is written exactly as the game has it:
exported unchanged, a map gives back the game's own two files byte for byte; a moved spawn, object or effect
changes only its own entry; moved collision is written into the map's own collision records (only the moved
triangles and their vertices change); a stage or background mesh whose vertices you only moved is written into
its own vertices (it keeps its game shader and material); added copies of placed objects and deleted ones change
only the placement list; custom lighting changes only the light script's colour and direction words; an edited
stage keeps every game mesh you did not touch. Taking an edit back (in the same scene, or after importing the
exported files again) gives the game's files back, but for float rounding in a few moved values. (The import
remembers the map in the scene, so this also works after saving and reopening the .blend.)

## For developers

See [handoff/HANDOFF.md](handoff/HANDOFF.md) for setting up a new machine and continuing the work, and [FORMATS.md](FORMATS.md) for every decoded format and how it was confirmed in game. The readers and writers
are plain Python in `addon/phantom_dust_stage/pdstage/` (no Blender needed; `import pdstage` works from the repository root).

```
python tools/dump_dat.py      Map/st04.dat --spawns       header, layouts, spawns, collision summary
python tools/collision_obj.py Map/st04.dat st04_col.obj   collision to OBJ
python tools/render_stage.py  Map/st04.dat st04.png       picture of collision, spawns and orbs (needs Pillow)
python tools/dump_alr.py      Map/st04.alr --root 0       models and textures
python tools/dump_ssb.py      Map/st04.dat                the map's lighting script
python tools/test_patch.py    ...                         the in-game test edits (writes a new file)
python tools/dump_cso.py      <game>/SD_vs.cso            a game shader's constants and code
python tools/check_stage.py   orig.dat orig.alr new.dat new.alr   independent structure check of an export
```

Tests (Blender without a window, or plain Python):

```
blender -b --factory-startup --python tests/blender_workflow.py  -- <Assets/Data folder> <work_dir>
blender -b --factory-startup --python tests/blender_roundtrip.py -- <Assets/Data folder> <out_dir>
blender -b --factory-startup --python tests/blender_visuals.py   -- <Assets/Data folder> <out_dir>
blender -b --factory-startup --python tests/blender_material.py  -- <Assets/Data folder> <out_dir>
blender -b --factory-startup --python tests/blender_roundtrip_all.py -- <Assets/Data folder> <out_dir> [stNN ...]
python tests/collision_patch_test.py <Assets/Data/Map folder> [stNN ...]
python tests/alr_rebuild.py   <Assets/Data/Map folder>
python tests/maplight_test.py <Assets/Data/Map folder>
python tests/objects_test.py  <map.dat> <map.alr> <out_dir>
```

`blender_workflow.py` works on a copy of the game's files: setup, bake, export with install, a second export,
and restore.

## Credits

The `.alr` container layout builds on [desert-breeze-dust](https://github.com/ZacheerKour/desert-breeze-dust)
by ZacheerKour (original Xbox release).
