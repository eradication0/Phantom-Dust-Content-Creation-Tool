"""Helpers for building a map: a starter scene, the lighting bake, restoring the game's own map files,
and the 3D View sidebar (N panel > Phantom Dust) that gathers every step."""
import math

import bmesh
import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty

from . import convert as cv
from . import pd_material
from . import exporter
from . import visuals as pd_visuals
from . import visuals_export as vx

FLOOR_Z = 6.4                 # Panorama Earthquake's floor height (game 64): a safe height for any map slot
LIGHT = vx.LIGHT_LAYER


def _prefs_game_data(context):
    try:
        return bpy.path.abspath(context.preferences.addons[__package__].preferences.game_data)
    except (KeyError, AttributeError):
        return ''


def _collection(scene, name, parent=None, role='NONE', surface=''):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    c.pd_role = role
    c.pd_surface = surface
    return c


def _checker(name, size=64, cells=8):
    img = bpy.data.images.new(name, size, size, alpha=False)
    px = []
    for y in range(size):
        for x in range(size):
            on = ((x * cells // size) + (y * cells // size)) % 2
            v = 0.62 if on else 0.48
            px += (v, v, v * 1.04, 1.0)
    img.pixels = px
    img.pack()
    return img


def _stripes(name, size=64):
    img = bpy.data.images.new(name, size, size, alpha=False)
    px = []
    for y in range(size):
        for x in range(size):
            on = ((x + y) * 6 // size) % 2
            px += (0.9, 0.75, 0.1, 1.0) if on else (0.08, 0.08, 0.08, 1.0)
    img.pixels = px
    img.pack()
    return img


def _jump_pad_object(name='JumpPad', size=3.0, height=0.1):
    """A 3 x 3 m hazard-striped slab, origin at its bottom centre, standing on the floor in the middle."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size
        v.co.y *= size
        v.co.z = (v.co.z + 0.5) * height
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name='UVMap')
    for li, loop in enumerate(me.loops):
        p = me.vertices[loop.vertex_index].co
        uv.data[li].uv = (p.x / size + 0.5, p.y / size + 0.5)
    me.materials.append(pd_visuals._material('JumpPad_mat', _stripes('pd_jumppad')))
    light = me.color_attributes.new(LIGHT, 'BYTE_COLOR', 'CORNER')     # top bright, sides a little darker
    for poly in me.polygons:
        s = 1.0 if poly.normal.z > 0.5 else 0.7
        for li in poly.loop_indices:
            light.data[li].color_srgb = (s, s, s, 1.0)
    me.color_attributes.active_color = light
    ob = bpy.data.objects.new(name, me)
    ob.location = (0, 0, FLOOR_Z)
    ob.hide_render = True                    # objects stay out of the stage lighting bake
    return ob


class PDSTAGE_OT_new_map(bpy.types.Operator):
    """Set up this scene for a new map: tagged collections, a floor with its collider, one spawn layout
    (4 spawns with 3 orbs each), a jump pad and a sun for the lighting"""
    bl_idname = 'pdstage.new_map'
    bl_label = 'New Map Setup'
    bl_options = {'REGISTER', 'UNDO'}

    size: bpy.props.FloatProperty(name='Floor size (m)', default=30.0, min=4.0, max=200.0)

    def execute(self, context):
        scene = context.scene
        if any(getattr(c, 'pd_role', 'NONE') != 'NONE' for c in scene.collection.children_recursive):
            self.report({'ERROR'}, 'This scene already has Phantom Dust collections; use a new scene (or a new file)')
            return {'CANCELLED'}
        scene.pd_scale = cv.DEFAULT_SCALE
        scene.pd_imported = False
        half = self.size / 2

        vis = _collection(scene, 'Visuals', role='VISUALS')
        _collection(scene, 'Sky', vis)
        _collection(scene, 'Background', vis)
        cols = _collection(scene, 'Colliders', role='COLLIDERS')          # surface: the replaced map's standard
        _collection(scene, 'ShadowCasters', role='SHADOWS')               # closed meshes: real-time shadows
        sp = _collection(scene, 'Spawn_Points', role='SPAWNS')
        lay = _collection(scene, 'LAYOUT_1', sp)
        objs = _collection(scene, 'Objects', role='OBJECTS')
        _collection(scene, 'Effects', role='EFFECTS')

        # floor: a subdivided plane (more vertices = smoother baked light), with a checker so scale is visible
        def floor_mesh(name, cuts):
            me = bpy.data.meshes.new(name)
            bm = bmesh.new()
            bmesh.ops.create_grid(bm, x_segments=cuts, y_segments=cuts, size=half)
            bm.to_mesh(me)
            bm.free()
            return me

        me = floor_mesh('Floor', 24)
        uv = me.uv_layers.new(name='UVMap')
        for li, loop in enumerate(me.loops):
            p = me.vertices[loop.vertex_index].co
            uv.data[li].uv = (p.x / 4.0, p.y / 4.0)                  # one checker tile per 4 m
        me.materials.append(pd_visuals._material('Floor_mat', _checker('pd_floor')))
        light = me.color_attributes.new(LIGHT, 'BYTE_COLOR', 'POINT')
        for d in light.data:
            d.color_srgb = (1, 1, 1, 1)
        me.color_attributes.active_color = light
        floor = bpy.data.objects.new('Floor', me)
        floor.location = (0, 0, FLOOR_Z)
        vis.objects.link(floor)

        col = bpy.data.objects.new('COL_Floor', floor_mesh('COL_Floor', 1))
        col.location = (0, 0, FLOOR_Z)
        col.display_type = 'WIRE'
        col.hide_render = True                    # colliders stay out of the lighting bake
        cols.objects.link(col)

        r = min(half * 0.7, 11.0)
        for i, a in enumerate((225, 315, 45, 135), 1):
            x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
            e = bpy.data.objects.new('SPAWN_%d' % i, None)
            e.empty_display_type = 'ARROWS'
            e.empty_display_size = 2.0
            e.location = (x, y, FLOOR_Z + 0.3)
            e.rotation_euler = (0, 0, math.atan2(x, -y))             # +Y (the facing) towards the middle
            lay.objects.link(e)
            for k in range(1, 4):
                o = bpy.data.objects.new('SPAWN_%d_ORB_%d' % (i, k), None)
                o.empty_display_type = 'SPHERE'
                o.empty_display_size = 0.4
                o.parent = e
                o.location = (0, 2.0 + 1.5 * k, 0.5)
                lay.objects.link(o)

        # a jump pad in the middle: an object type with the Jump Pad behaviour; duplicate it (Alt+D) for more
        pads = _collection(scene, 'JumpPad', objs)
        pads.pd_preset = 'JUMP_PAD'
        pads.pd_jump_power = 200
        pad = _jump_pad_object()
        pads.objects.link(pad)
        pad.display_type = 'WIRE'                 # an invisible trigger by default (Visible pad: off)

        sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
        sun.data.energy = 1.0
        sun.location = (0.0, 0.0, 20.0)                    # above the floor (direction is what lights it)
        sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(35))
        lighting = _collection(scene, 'Lighting', role='LIGHTING')   # the sun and lamps the bake uses
        lighting.objects.link(sun)
        scene.pd_sun = sun
        scene.pd_light_custom = True
        if scene.world is None:
            scene.world = bpy.data.worlds.new('World')
        scene.world.use_nodes = True
        bg = scene.world.node_tree.nodes.get('Background')
        if bg is not None:
            bg.inputs['Color'].default_value = (0.55, 0.6, 0.7, 1)
            bg.inputs['Strength'].default_value = 0.6
        scene.view_settings.view_transform = 'Standard'    # colours as the game shows them (Game Preview)
        scene.view_settings.look = 'None'
        for area in context.screen.areas if context.screen else ():
            if area.type == 'VIEW_3D':
                area.spaces.active.shading.type = 'MATERIAL'
        from . import sky
        err = sky.setup_new(context)                       # the sky sphere, started from the replaced map's sky
        if err:
            self.report({'WARNING'}, 'Map set up; sky: %s (gradient only)' % err)
            return {'FINISHED'}
        self.report({'INFO'}, 'Map set up: build under Visuals, add collider shapes under Colliders, '
                              'then Bake Lighting and Export')
        return {'FINISHED'}


def _role_collection(scene, role, name):
    """The scene's first collection with this role, else a new top-level one."""
    found = exporter.collections_with_role(scene, role)
    return found[0] if found else _collection(scene, name, role=role)


def _box_mesh(name, size, centre=(0.0, 0.0, 0.0), material=None):
    """A box mesh (size = x, y, z in metres) with UVs, a white PD_Light layer and an optional material."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = (v.co.x * size[0] + centre[0], v.co.y * size[1] + centre[1], v.co.z * size[2] + centre[2])
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        for loop in f.loops:
            p = loop.vert.co
            a, b = (p.y, p.z) if abs(n.x) > 0.5 else (p.x, p.z) if abs(n.y) > 0.5 else (p.x, p.y)
            loop[uv].uv = (a / 2.0, b / 2.0)
    bm.to_mesh(me)
    bm.free()
    if material is not None:
        me.materials.append(material)
    layer = me.color_attributes.new(LIGHT, 'BYTE_COLOR', 'POINT')
    layer.data.foreach_set('color', [1.0] * (4 * len(layer.data)))
    me.color_attributes.active_color = layer
    return me


def _crate_material():
    m = bpy.data.materials.get('Breakable_mat')
    return m or pd_visuals._material('Breakable_mat', _checker('pd_breakable', cells=4))


SPAWN_ITEMS = [
    ('MOVE_ALWAYS', 'Always Animate', 'A platform that circles and turns from the start of the map, players '
                                            'riding along (type 2-60, keyframes; needs Phantom Dust: Rebirth)'),
    ('MOVE_BREAK', 'Break to Animate', 'A platform that starts circling and turning once hit '
                                              '(type 2-61, keyframes; needs Phantom Dust: Rebirth)'),
    ('BREAK_INERTIA', 'Inertia Breakable', 'A box whose 8 break_ pieces fly along the hit, roll a little and fade '
                                           'after about 5 s (type 2-18, the longest of its kind)'),
    ('BREAK_FALL', 'Fall Down Breakable', 'A box whose 8 break_ pieces fall straight down and fade after about 3 s '
                                          '(type 2-23, the longest of its kind)'),
    ('BREAK_COLLIDER', 'Collider Breakable', 'A box that breaks off as one body players can stand on: it falls down, '
                                             'stays a few seconds and fades (type 2-29, the longest of its kind)'),
    ('JUMP_PAD', 'Jump Pad', 'A jump pad (Objects > Jump Pad)'),
    ('RESTRICTED', 'Restriction Wall', 'An invisible wall that keeps players in (Colliders, surface 10)'),
    ('STEAM', 'Steam Pipe VFX', 'A steam pipe effect (Effects > Steam Pipe)'),
    ('SHADOW_BOX', 'Shadow Caster', 'A quad that casts real-time character shadows in game (ShadowCasters): '
                                   'press Stretch/Fix Shadow Casters to stretch it along the Sun'),
]


SPAWN_GROUPS = [
    ('Misc', ('JUMP_PAD', 'STEAM', 'RESTRICTED', 'SHADOW_BOX')),
    ('Breakables', ('BREAK_INERTIA', 'BREAK_FALL', 'BREAK_COLLIDER')),
    ('Animateables', ('MOVE_ALWAYS', 'MOVE_BREAK')),
]


def _spawn_breakable(scene, at, coll_name, preset, collider=False):
    """A 2 m box (Objects > coll_name, behaviour preset) with its collider. collider=False: 8 break_ pieces (each
    flies or falls on its own). collider=True: one break_ body the size of the box (a debris type: exported as the
    Debris, one body players can stand on)."""
    objs = _role_collection(scene, 'OBJECTS', 'Objects')
    tc = bpy.data.collections.get(coll_name)
    if tc is None or tc.name not in objs.children:
        tc = _collection(scene, coll_name, objs)
    tc.pd_preset = preset
    tc.pd_hits = 2
    mat = _crate_material()
    ob = bpy.data.objects.new(coll_name, _box_mesh(coll_name, (2.0, 2.0, 2.0), (0, 0, 1.0), mat))
    ob.location = at
    ob.hide_render = True
    tc.objects.link(ob)
    col = bpy.data.objects.new('collider_' + coll_name, _box_mesh('collider_' + coll_name, (2.0, 2.0, 2.0), (0, 0, 1.0)))
    col['pd_part'] = 'collider'
    col.display_type = 'WIRE'
    col.parent = ob
    col.hide_render = True
    tc.objects.link(col)

    def part(name, size, centre):
        p = bpy.data.objects.new(name, _box_mesh(name, size, centre, mat))
        p['pd_part'] = 'broken'
        p.parent = ob
        p.hide_render = True
        tc.objects.link(p)
        p.hide_set(True)                       # parts sit inside the box: shown with the eye icon
    if collider:                               # the whole box breaks off as one body (no stay_ parts)
        part('break_%s body' % coll_name, (1.9, 1.9, 1.9), (0, 0, 1.0))
        return ob
    k = 0
    for z in (0.5, 1.5):
        for y in (-0.5, 0.5):
            for x in (-0.5, 0.5):
                k += 1
                part('break_%s %d' % (coll_name, k), (0.95, 0.95, 0.95), (x, y, z))
    return ob


def _spawn_moving(scene, at, coll_name, preset):
    """A 4 x 4 x 0.5 m platform (Objects > coll_name) keyed to go round a 3 m circle and turn once in 240 frames
    (linear keys every 10 frames, as the game interpolates them: the preview matches the game). Its own mesh is
    its collider."""
    import math
    objs = _role_collection(scene, 'OBJECTS', 'Objects')
    tc = bpy.data.collections.get(coll_name)
    if tc is None or tc.name not in objs.children:
        tc = _collection(scene, coll_name, objs)
    tc.pd_preset = preset
    tc.pd_hits = 1
    ob = bpy.data.objects.new(coll_name, _box_mesh(coll_name, (4.0, 4.0, 0.5), (0, 0, 0.25), _crate_material()))
    ob.hide_render = True
    tc.objects.link(ob)
    ob.rotation_mode = 'XYZ'
    from .stage_extras import new_action, set_curve
    act, cb = new_action('PD Move: ' + ob.name, [ob], ob.name)
    n, r = 240, 3.0
    frames = list(range(1, n + 2, 10))
    angle = [2 * math.pi * (f - 1) / n for f in frames]
    loc = [(at.x + r * math.sin(a), at.y + r - r * math.cos(a), at.z) for a in angle]
    for i in range(3):
        set_curve(cb, 'location', i, frames, [p[i] for p in loc])
    set_curve(cb, 'rotation_euler', 2, frames, angle)
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1.0, float(n + 1)
    ob.location = loc[0]
    return ob


class PDSTAGE_OT_spawn_example(bpy.types.Operator):
    """Add a ready-made example at the 3D cursor, in the right collection with its settings"""
    bl_idname = 'pdstage.spawn_example'
    bl_label = 'Add Example'
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name='Example', items=SPAWN_ITEMS)

    def execute(self, context):
        scene = context.scene
        at = scene.cursor.location.copy()
        if context.object is not None and context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        for o in context.view_layer.objects:
            o.select_set(False)
        if self.kind == 'JUMP_PAD':
            objs = _role_collection(scene, 'OBJECTS', 'Objects')
            pads = next((c for c in objs.children if c.pd_preset == 'JUMP_PAD'), None)
            if pads is None:
                pads = _collection(scene, 'Jump Pad', objs)
                pads.pd_preset = 'JUMP_PAD'
                pads.pd_jump_power = 200
            ob = _jump_pad_object()
            ob.location = at
            pads.objects.link(ob)
            ob.display_type = 'TEXTURED' if pads.pd_pad_visible else 'WIRE'
        elif self.kind == 'RESTRICTED':
            cols = _role_collection(scene, 'COLLIDERS', 'Colliders')
            walls = next((c for c in cols.children_recursive if c.pd_surface.strip().upper() in ('10', '0X10')), None)
            if walls is None:
                walls = _collection(scene, 'Restricted Area (10)', cols, surface='10')
            ob = bpy.data.objects.new('RestrictionWall', _box_mesh('RestrictionWall', (10.0, 0.2, 6.0), (0, 0, 3.0)))
            ob.location = at
            ob.hide_render = True
            walls.objects.link(ob)
            from . import restricted
            restricted.refresh(scene)
        elif self.kind in ('BREAK_INERTIA', 'BREAK_FALL', 'BREAK_COLLIDER'):
            name, preset = {'BREAK_INERTIA': ('Inertia Breakable', 'BREAK_TOUCH'),
                            'BREAK_FALL': ('Fall Down Breakable', 'COLLAPSING_FLOOR'),
                            'BREAK_COLLIDER': ('Collider Breakable', 'DEBRIS_FALLS')}[self.kind]
            ob = _spawn_breakable(scene, at, name, preset, collider=self.kind == 'BREAK_COLLIDER')
        elif self.kind in ('MOVE_ALWAYS', 'MOVE_BREAK'):
            name, preset = {'MOVE_ALWAYS': ('Always Animate', 'ALWAYS_ANIMATE'),
                            'MOVE_BREAK': ('Break to Animate', 'BREAK_ANIMATE')}[self.kind]
            ob = _spawn_moving(scene, at, name, preset)
            if scene.frame_end < 241:
                scene.frame_end = 241
        elif self.kind == 'SHADOW_BOX':
            casters = _role_collection(scene, 'SHADOWS', 'ShadowCasters')
            me = bpy.data.meshes.new('ShadowCaster')          # one quad facing up: Stretch makes the volume
            me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
            me.update()
            ob = bpy.data.objects.new('ShadowCaster', me)
            ob.location = at
            ob.hide_render = True                        # real-time only: kept out of the lighting bake
            casters.objects.link(ob)
        elif self.kind == 'STEAM':
            fx = _role_collection(scene, 'EFFECTS', 'Effects')
            steam = next((c for c in fx.children if c.pd_effect == 'STEAM_PIPE'), None)
            if steam is None:
                steam = _collection(scene, 'Steam Pipe', fx)
                steam.pd_effect = 'STEAM_PIPE'
            ob = bpy.data.objects.new('SteamPipe', None)
            ob.empty_display_type = 'ARROWS'
            ob.empty_display_size = 1.0
            ob.location = at
            steam.objects.link(ob)
        ob.select_set(True)
        context.view_layer.objects.active = ob
        self.report({'INFO'}, 'Added %s at the 3D cursor' % dict((k, n) for k, n, _d in SPAWN_ITEMS)[self.kind])
        return {'FINISHED'}


# Broken-state parts of breakable objects (pieces and the broken collision) sit inside the whole object: they
# are hidden while modelling, and always before an export. Collision meshes (collider_ parts and everything in
# a Colliders collection) draw as light green see-through wireframes.
HIDE_PREFIXES = ('break_', 'collider_broken_', 'stay_')
COLLIDER_PREFIX = 'collider_'
COLLIDER_COLOUR = (0.45, 1.0, 0.45, 1.0)     # light green


def broken_parts(scene):
    return [o for o in scene.objects if o.name.startswith(HIDE_PREFIXES)]


def _hidden(o):
    try:
        return o.hide_get()
    except RuntimeError:                  # not in the view layer
        return True


def set_broken_parts_hidden(context, hide):
    """Hide (or show) every break_ / collider_broken_ / stay_ object. Returns how many changed."""
    n = 0
    for o in broken_parts(context.scene):
        if _hidden(o) != hide:
            try:
                o.hide_set(hide)
                n += 1
            except RuntimeError:
                pass
    return n


def collider_display_objects(scene):
    """Mesh objects drawn as collision wireframes: named collider_..., or anywhere under a Colliders collection."""
    from .objects_import import part_kind
    out = {o.name: o for o in scene.objects if o.type == 'MESH' and
           (o.name.lower().startswith(COLLIDER_PREFIX) or str(part_kind(o) or '').startswith('collider'))}
    for c in exporter.collections_with_role(scene, 'COLLIDERS'):
        for o in c.all_objects:
            if o.type == 'MESH':
                out[o.name] = o
    return list(out.values())


SHADOW_COLOUR = (0.65, 0.35, 1.0, 1.0)      # purple: shadow casters
WIRE_STYLED = 'pd_wire_styled'              # set on objects style_colliders draws as wireframes


def style_colliders(scene):
    """Collision meshes drawn as light green wireframes (see-through); the 3D views colour wires by object for it.
    Only touches what differs, so it is cheap to run after every change."""
    changed = False
    shadows = [o for c in exporter.collections_with_role(scene, 'SHADOWS') for o in c.all_objects if o.type == 'MESH']
    styled = set()
    for objs, colour in ((collider_display_objects(scene), COLLIDER_COLOUR), (shadows, SHADOW_COLOUR)):
        for o in objs:
            styled.add(o.name)
            try:                                      # one object that can't change (linked) stops no others
                if o.display_type != 'WIRE':
                    o.display_type = 'WIRE'
                    changed = True
                if any(abs(a - b) > 1e-3 for a, b in zip(o.color, colour)):
                    o.color = colour
                    changed = True
                if not o.get(WIRE_STYLED):
                    o[WIRE_STYLED] = True
            except (AttributeError, RuntimeError, ReferenceError, TypeError):
                pass
    # an object that is no longer a collider or shadow caster (moved to Visuals, renamed, ...) is drawn solid again.
    # Only wireframes this function made: marked, or (older files) still in its green / purple.
    for o in scene.objects:
        if o.type != 'MESH' or o.name in styled or o.display_type != 'WIRE':
            continue
        try:
            ours = o.get(WIRE_STYLED) or any(all(abs(a - b) <= 1e-3 for a, b in zip(o.color, c))
                                             for c in (COLLIDER_COLOUR, SHADOW_COLOUR))
            if ours:
                o.display_type = 'TEXTURED'
                o.color = (1.0, 1.0, 1.0, 1.0)
                if WIRE_STYLED in o:
                    del o[WIRE_STYLED]
                changed = True
        except (AttributeError, RuntimeError, ReferenceError, TypeError):
            pass
    # every 3D view (also ones opened later or in another workspace) colours wires by object
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'VIEW_3D' and space.shading.wireframe_color_type != 'OBJECT':
                    space.shading.wireframe_color_type = 'OBJECT'
    return changed


@bpy.app.handlers.persistent
def _style_colliders_handler(*_args):
    try:
        scene = bpy.context.scene
        if scene is not None:
            style_colliders(scene)
    except Exception:                     # a viewport convenience: never break anything
        pass


@bpy.app.handlers.persistent
def _mip_levels_before_save(*_args):
    """Saving packs painted images again (they are no longer "dirty" afterwards): a game texture painted in this
    session gets its lower mip levels made from the painted picture first, so the saved file stays consistent
    (visuals_export.stored_mip_levels)."""
    try:
        for img in bpy.data.images:
            if img.get('pd_mip_image') is not None and img.is_dirty:
                vx.regenerate_mip_image(img)
    except Exception:                     # never block a save
        pass


class PDSTAGE_OT_regenerate_mips(bpy.types.Operator):
    """Make this game texture's lower mip levels (the pictures the game shows at a distance, the image
    "<name> mips") again from the texture itself. Without it, an imported texture keeps the game's own lower levels
    until it is painted, replaced or resized"""
    bl_idname = 'pdstage.regenerate_mips'
    bl_label = 'Regenerate Mip Levels'
    bl_options = {'REGISTER', 'UNDO'}

    all_images: BoolProperty(name='All Textures', default=False,
                             description='Every imported texture, not only the one shown')

    def execute(self, context):
        img = getattr(getattr(context, 'space_data', None), 'image', None)
        imgs = [i for i in bpy.data.images if i.get('pd_mip_image') is not None] if self.all_images or img is None             else [img]
        n = sum(1 for i in imgs if vx.regenerate_mip_image(i))
        self.report({'INFO'}, '%d textures: lower mip levels made from the top level' % n)
        return {'FINISHED'} if n else {'CANCELLED'}


def _image_menu(self, _context):
    self.layout.separator()
    self.layout.operator(PDSTAGE_OT_regenerate_mips.bl_idname)


def register_handlers():
    for h in (bpy.app.handlers.depsgraph_update_post, bpy.app.handlers.load_post):
        if _style_colliders_handler not in h:
            h.append(_style_colliders_handler)
    if _mip_levels_before_save not in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.append(_mip_levels_before_save)
    try:
        bpy.types.IMAGE_MT_image.remove(_image_menu)
    except Exception:
        pass
    bpy.types.IMAGE_MT_image.append(_image_menu)


def unregister_handlers():
    for h in (bpy.app.handlers.depsgraph_update_post, bpy.app.handlers.load_post):
        if _style_colliders_handler in h:
            h.remove(_style_colliders_handler)
    if _mip_levels_before_save in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(_mip_levels_before_save)
    try:
        bpy.types.IMAGE_MT_image.remove(_image_menu)
    except Exception:
        pass


class PDSTAGE_OT_toggle_broken_parts(bpy.types.Operator):
    """Hide all break_, collider_broken_ and stay_ objects (the broken state of breakable objects); click again
    to show them. Export always hides them first"""
    bl_idname = 'pdstage.toggle_broken_parts'
    bl_label = 'Hide Broken Parts'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        parts = broken_parts(context.scene)
        if not parts:
            self.report({'INFO'}, 'No break_, collider_broken_ or stay_ objects in this scene')
            return {'CANCELLED'}
        hide = any(not _hidden(o) for o in parts)
        n = set_broken_parts_hidden(context, hide)
        self.report({'INFO'}, '%s %d broken parts' % ('Hid' if hide else 'Showed', n))
        return {'FINISHED'}


# The stage model has no hard triangle limit (meshes are split at 65,535 vertices on export); the game's own maps
# use 39k (Edgar's Dream) to 167k (Twilight Lane) triangles. Tested in game (tools/poly_test_map.py): 500k is fine,
# 1M flickers (colours and shapes) and breaks the shadows. Above the guide the export still works, with a warning.
TRI_GUIDE = 500000


def _triangle_count(objects):
    """Triangles of the stage meshes (as modelled, before modifiers): faces with n corners make n - 2."""
    total = 0
    for o in objects:
        me = o.data
        n = len(me.polygons)
        if n:
            try:
                import numpy as np
                corners = np.empty(n, dtype=np.int32)
                me.polygons.foreach_get('loop_total', corners)
                total += int(corners.sum()) - 2 * n
            except ImportError:
                total += sum(len(p.vertices) - 2 for p in me.polygons)
    return total


# Objects: the game keeps the placement count as a 16-bit number and allocates the objects for it (no fixed table
# found). The most any game map uses: Lost Palace 152 breakables in one layout, Storm Refinery 269 placements.
DESTRUCTIBLE_GUIDE = 152
PLACEMENT_GUIDE = 269

# The game's stage limits (2017 PC port / Rebirth), measured with one-variable test maps ("Stage (map) limits of
# the original engines", 2026-12-02/03; project doc claude/DEBRIS_GRID_LIMIT.md for the grid):
LIMITS = dict(
    placements=65535,          # placed objects: a 16-bit count, no cap found
    grid=262143,               # debris grid cells (30 x 20 x 30 over the collision bounds) with flags 3 chunks
    md00=120,                  # stage model list (MD00) pairs a stage may use (the table's other 24 are st00's)
    spawns=4,                  # start points per group: only the first 4 are ever used
    textures=1025,             # textures in one .alr: 1,025 tested (32,767 by code)
    materials=1025,            # materials: 1,025 tested (65,535 by code)
    draws=4001,                # draws: 4,001 tested (65,535 by code)
    alr=26083328,              # .alr file: the game's own slot, the only size nothing else shares memory with
)


def object_counts(scene):
    """(placed objects, destructible ones) in the Objects collections, counted once per object."""
    from .objects_import import part_kind
    from ._lib import objects_build
    placed = breakable = 0
    for oc in exporter.collections_with_role(scene, 'OBJECTS'):
        for tc in oc.children:
            preset = getattr(tc, 'pd_preset', 'SOLID')
            cat = objects_build.PRESETS.get(preset, (1,))[0]
            for o in tc.objects:                      # as objects_export._groups picks placements
                if o.type != 'MESH' or part_kind(o) or (o.parent is not None and (part_kind(o.parent)
                                                                                   or o.parent.get('pd_part'))):
                    continue
                placed += 1
                c = tuple(o['pd_class'])[0] if o.get('pd_class') else cat
                breakable += 1 if c == 2 else 0
    return placed, breakable


_LIMIT_CACHE = {}


def map_limits(scene):
    """The figures the sidebar compares with the game's limits (LIMITS), worked out at most once a second (the
    sidebar redraws often): debris grid cells and whether the collision is centred (from the colliders' bounding
    boxes), stage model slots, spawns per layout, materials, textures and draws of the stage model."""
    import time
    now = time.time()
    hit = _LIMIT_CACHE.get(scene.name)
    if hit is not None and now - hit[0] < 1.0:
        return hit[1]
    out = dict(grid=None, offset=None, off_limit=None)
    unit = float(getattr(scene, 'pd_scale', 0.1) or 0.1)
    lo, hi = [float('inf')] * 3, [float('-inf')] * 3
    from mathutils import Vector
    for o in collider_meshes(scene):
        mw = o.matrix_world
        for c in o.bound_box:
            p = mw @ Vector(c)
            g = (p.x / unit, p.z / unit, p.y / unit)             # game axes (convert.to_game): y up
            for k in range(3):
                lo[k] = min(lo[k], g[k])
                hi[k] = max(hi[k], g[k])
    if lo[0] <= hi[0]:
        size = [hi[k] - lo[k] for k in range(3)]
        out['grid'] = (int(size[0] / 30) + 2) * (int(size[1] / 20) + 2) * (int(size[2] / 30) + 2)
        out['size'] = size
        # collision tree: the root sits at min + max (twice the centre) in x, z with radius R = the x-z diagonal; a
        # chunk (centre p, radius r) registers when (R - r)^2 > |p - root|^2. The stage chunks are 1/16 of the
        # bounds: the corner chunks are the first to drop out when the map is off-centre.
        root = (lo[0] + hi[0], lo[2] + hi[2])
        big_r = math.hypot(size[0], size[2])
        cx, cz = size[0] / 16.0, size[2] / 16.0
        r = math.hypot(cx, cz) / 2.0
        worst = 0.0
        for x in (lo[0] + cx / 2, hi[0] - cx / 2):
            for z in (lo[2] + cz / 2, hi[2] - cz / 2):
                worst = max(worst, math.hypot(x - root[0], z - root[1]))
        out['centred'] = worst < big_r - r
        out['offset'] = math.hypot((lo[0] + hi[0]) / 2.0, (lo[2] + hi[2]) / 2.0)
    md = None
    try:
        from . import stage_extras
        slots = stage_extras.gather_md00(scene, unit)
        if slots:
            md = max(stage_extras.STAGE_SLOTS, max(slots) + 1)
    except Exception:
        pass
    out['md00'] = md
    most = 0
    for sp in exporter.collections_with_role(scene, 'SPAWNS'):
        for lc in sp.children:
            most = max(most, len(exporter._spawn_objects(lc)))
    out['spawns'] = most
    mats, imgs, draws = set(), set(), 0
    for o in stage_meshes(scene):
        used = {sl.material for sl in o.material_slots if sl.material is not None}
        draws += max(1, len(used))
        for m in used:
            mats.add(m.name)
            if m.use_nodes and m.node_tree is not None:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image is not None:
                        imgs.add(n.image.name)
    out.update(materials=len(mats), textures=len(imgs), draws=draws)
    _LIMIT_CACHE[scene.name] = (now, out)
    return out


def collider_meshes(scene):
    """Every mesh exported as collision: the Colliders collections and Visuals marked Collide."""
    seen, out = set(), []
    for c, _st in exporter.collision_collections(scene):
        for o in c.objects:
            if o.type == 'MESH' and o.name not in seen:
                seen.add(o.name)
                out.append(o)
    return out


def stage_meshes(scene):
    """Mesh objects that make the stage model (Visuals, not its Sky/Background children)."""
    out = []

    def walk(c, slot):
        s = vx._slot_for(c.name, slot)
        if s == 0:
            out.extend(o for o in c.objects if o.type == 'MESH' and o not in out)
        for ch in c.children:
            walk(ch, s)

    for c in exporter.collections_with_role(scene, 'VISUALS'):
        walk(c, 0)
    return out



GAME_ORIGINAL_ITEMS = [(k, '%s (%s)' % (name, k), 'Restore %s' % name) for k, name in cv.GAME_ORIGINALS]


class PDSTAGE_OT_restore(bpy.types.Operator):
    """Put the game's own files for a game original map back (from the backup made when a map was installed)"""
    bl_idname = 'pdstage.restore_game_original'
    bl_label = 'Restore Game Original'

    game_original: EnumProperty(name='Game original', items=GAME_ORIGINAL_ITEMS)

    def invoke(self, context, event):
        self.game_original = context.scene.pd_game_original
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        game_data = _prefs_game_data(context)
        if not game_data:
            self.report({'ERROR'}, 'Set the game data folder in the add-on preferences')
            return {'CANCELLED'}
        try:
            done = exporter.restore(game_data, self.game_original)
            from . import navmesh
            done += navmesh.restore(game_data, self.game_original)
        except OSError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        if not done:
            self.report({'WARNING'}, 'No backup for %s: the game\'s own files were never replaced' % self.game_original)
            return {'CANCELLED'}
        self.report({'INFO'}, 'Restored %s' % ', '.join(done))
        return {'FINISHED'}


class PDSTAGE_PT_sidebar(bpy.types.Panel):
    bl_label = 'Map'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Phantom Dust'
    bl_order = 0

    def draw(self, context):
        s = context.scene
        lay = self.layout
        if not _prefs_game_data(context):
            box = lay.box()
            box.label(text='Set the game data folder in', icon='ERROR')
            box.label(text='Preferences > Add-ons > Phantom Dust')
        col = lay.column(align=True)
        col.label(text='1. Start')
        col.operator(PDSTAGE_OT_new_map.bl_idname, icon='ADD')
        col.operator_menu_enum('pdstage.import_game_original', 'map', text='Import Game Original', icon='IMPORT')
        col.operator('pdstage.make_all_materials', icon='MATERIAL')
        col = lay.column(align=True)
        col.label(text='Add at 3D cursor')
        names = {k: n for k, n, _d in SPAWN_ITEMS}
        icons = {'MOVE_ALWAYS': 'ANIM', 'MOVE_BREAK': 'PLAY', 'JUMP_PAD': 'TRIA_UP_BAR', 'RESTRICTED': 'CANCEL',
                 'STEAM': 'SHADERFX', 'BREAK_INERTIA': 'MOD_PHYSICS', 'BREAK_FALL': 'SORT_ASC',
                 'BREAK_COLLIDER': 'MESH_PLANE', 'SHADOW_BOX': 'MOD_MASK'}
        for title, kinds in SPAWN_GROUPS:
            box = col.box()
            box.label(text=title)
            grid = box.grid_flow(columns=2, align=True)
            for k in kinds:
                grid.operator(PDSTAGE_OT_spawn_example.bl_idname, text=names[k], icon=icons[k]).kind = k
        from . import pastes
        pastes.draw(col, context)
        parts = broken_parts(s)
        shown = any(not _hidden(o) for o in parts)
        col.operator(PDSTAGE_OT_toggle_broken_parts.bl_idname,
                     text='Hide Broken Parts' if shown or not parts else 'Show Broken Parts',
                     icon='HIDE_ON' if shown or not parts else 'HIDE_OFF')
        col.operator('pdstage.stretch_shadow_casters', icon='LIGHT_SUN')
        from . import guides
        guides.draw_settings(col, context)
        col = lay.column(align=True)
        col.label(text='2. Light')
        from . import lightbake
        lightbake.draw(col, context)
        col.operator('pdstage.white_light_layer', icon='SHADING_SOLID')
        pd_material.draw_preview_toggle(lay, context)
        row = lay.row(align=True)
        if s.pd_sky_custom:
            row.label(text='Custom sky: on (Scene tab)', icon='WORLD')
            row.operator('pdstage.sky_preview_clear', text='', icon='X')
        else:
            row.operator('pdstage.sky_preview', text='Add Custom Sky', icon='WORLD')
        from . import navmesh
        navmesh.draw_settings(lay, context)
        col = lay.column(align=True)
        col.label(text='3. Export')
        col.prop(s, 'pd_game_original', text='Replaces')
        col.operator('export_scene.phantom_dust_stage', text='Export...', icon='EXPORT')
        col.operator(PDSTAGE_OT_restore.bl_idname, icon='LOOP_BACK')
        box = lay.box()
        tris = _triangle_count(stage_meshes(s))
        box.label(text='Visual triangles: {:,} / ~{:,}'.format(tris, TRI_GUIDE),
                  icon='ERROR' if tris > TRI_GUIDE else 'MESH_DATA')
        if tris > TRI_GUIDE:
            box.label(text='Above 500k the game may flicker', icon='BLANK1')
            box.label(text='and lose its shadows', icon='BLANK1')
        cols = collider_meshes(s)
        ctris = _triangle_count(cols)
        box.label(text='Collision triangles: {:,} / ~{:,}'.format(ctris, exporter.COLLISION_GUIDE),
                  icon='ERROR' if ctris > exporter.COLLISION_GUIDE else 'MOD_PHYSICS')
        box.label(text='Collision meshes: %d' % len(cols), icon='BLANK1')
        if ctris > exporter.COLLISION_GUIDE:
            box.label(text='Too much collision can crash the', icon='BLANK1')
            box.label(text='game on load: use simpler colliders', icon='BLANK1')
        placed, breakable = object_counts(s)
        lim = map_limits(s)
        if lim['grid'] is not None:
            over = lim['grid'] > LIMITS['grid']
            box.label(text='Debris grid: {:,} / {:,} cells'.format(lim['grid'], LIMITS['grid']),
                      icon='ERROR' if over and breakable else ('INFO' if over else 'MOD_PHYSICS'))
            if over and breakable:
                box.label(text='Too big for breakables: breaking one', icon='BLANK1')
                box.label(text='may crash. Shrink the collision area', icon='BLANK1')
            elif over:
                box.label(text='Fine without breakables (exported as', icon='BLANK1')
                box.label(text='collider only); keep the area smaller', icon='BLANK1')
            box.label(text='Collision centred: %s (%.0f units off)' % ('yes' if lim['centred'] else 'NO', lim['offset']),
                      icon='CHECKMARK' if lim['centred'] else 'ERROR')
            if not lim['centred']:
                box.label(text='Collision far from the middle drops out', icon='BLANK1')
                box.label(text='(fighters fall through): centre the map', icon='BLANK1')
        box.label(text='Destructibles: {:,}'.format(breakable), icon='MOD_EXPLODE')
        box.label(text='Placed objects: {:,} / {:,}'.format(placed, LIMITS['placements']),
                  icon='ERROR' if placed > LIMITS['placements'] else 'BLANK1')
        if lim['md00'] is not None:
            box.label(text='Stage models (MD00): {:,} / {:,}'.format(lim['md00'], LIMITS['md00']),
                      icon='ERROR' if lim['md00'] > LIMITS['md00'] else 'BLANK1')
            if lim['md00'] > LIMITS['md00']:
                box.label(text='More hangs the game on load', icon='BLANK1')
        if lim['spawns']:
            box.label(text='Spawns in a layout: {} / {}'.format(lim['spawns'], LIMITS['spawns']),
                      icon='INFO' if lim['spawns'] > LIMITS['spawns'] else 'BLANK1')
            if lim['spawns'] > LIMITS['spawns']:
                box.label(text='Only the first 4 are ever used', icon='BLANK1')
        for key, label, approx in (('materials', 'Materials', ''), ('textures', 'Textures', ''), ('draws', 'Draws', '~')):
            n, cap = lim[key], LIMITS[key]
            box.label(text='{}: {:,} / {}{:,}'.format(label, n, approx, cap), icon='ERROR' if n > cap else 'BLANK1')
        alr = s.get('pd_last_alr_size')
        if alr:
            box.label(text='Model file (last export): %.1f / %.1f MB' % (alr / 1e6, LIMITS['alr'] / 1e6),
                      icon='ERROR' if alr > LIMITS['alr'] else 'FILE')
        from . import navmesh
        from ._lib import cad
        nc = navmesh.counts(s)
        if nc is None:
            box.label(text='Nav mesh: none (game original kept)', icon='DOT')
        else:
            for label, n, cap in (('Nav quads', nc[0], cad.MAX_POLYS), ('Nav links', nc[1], cad.MAX_LINKS),
                                  ('Jump points', nc[3], cad.MAX_JUMP), ('Nav points', nc[2], cad.MAX_NAV)):
                box.label(text='%s: %d / %d' % (label, n, cap), icon='ERROR' if n > cap else 'BLANK1')


classes = (PDSTAGE_OT_new_map, PDSTAGE_OT_spawn_example, PDSTAGE_OT_toggle_broken_parts, PDSTAGE_OT_restore,
           PDSTAGE_OT_regenerate_mips,
           PDSTAGE_PT_sidebar)
