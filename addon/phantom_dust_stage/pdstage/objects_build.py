"""Write placed objects (props, breakables, jump pads...) into a stage .dat.

How the game uses them (PDUWP.exe FUN_140203720 / FUN_140203dc0, and Esper-RE st00.h):
- NM00 (header 0x5C, count at 0x60): object names, NUL-terminated.
- OB00 (header 0x90): one 0x38-byte entry per object: 3 .alr root indices (model per state: intact, broken,
  debris; FFFFFFFF = none), then 9 file offsets (FFFFFFFF = none): [3..5] unknown, [6] collision chain for the
  intact state, [7..8] unused in maps, [9] effect block (EF00) for the intact state, [10..11] unused. [12..13]
  are 0 and FFFFFFFF in the first entry and uninitialised in the rest.
- Placement tables (header 0x04 + 4*slot, count at 0x30 + 4*slot): 0x24-byte entries: s32 object index,
  u8 category, u8 type, u8, u8, u32 0, f32 position[3], f32 rotation[3] (radians). A match uses slot
  (layout + 1) and falls back to slot 0.
- Object sounds (header 0xF8): one 16-byte entry per object (8 x u16, FFFF = none): [1] the sound when it is hit or
  breaks, [2] the sound of its loose pieces hitting things (an index into the game's sound pairs, 0x1402dc640).
  There must be an entry for every object: a piece of an object past the end of the table plays a garbage sound
  number and crashes the game (FUN_140240a00) the first time it hits something.
- category/type choose the object's class through the game's factory table (0x1402dc4f0). Category 2 is the
  destructible family; see PRESETS.

Everything new is appended to the end of the file and the header offsets are pointed at it (the same method
confirmed in game for collision), so nothing else in the file moves.
"""
import struct

from . import dat
from .collision_build import build_block, OBJECT_GRID

NONE = 0xFFFFFFFF

# Behaviour presets: name -> (category, type, description, states used). From the game's object factory table
# (0x1402dc4f0), measured in game on the debris test map (tools/debris_test_map.py, 2026-11-28; Nui) and checked
# against the game's own objects (all 19 maps). Each type moves either its Broken pieces or its Debris, never both.
# States: I intact, B broken (pieces), D debris. New presets go at the END (Blender stores the dropdown by position).
PRESETS = {
    'SOLID':       (1, 4,  'Never breaks (lamps, signs)', 'I'),
    'BREAK_SCATTER': (2, 1, 'break_ parts launched as one body, fade in 1-3 s (handrails, walls)', 'IBD'),
    'BREAK_ROLL':  (2, 2,  'As Debris Flies Off, but attacks pass through it (cones, barricades)', 'IBD'),
    'CRUMBLE':     (2, 3,  'Pieces fly along the hit, gone in under 1 s (walls)', 'IB'),
    'BREAK_TOUCH': (2, 18, 'Pieces fly along the hit, roll, fade after about 5 s (chairs, glass)', 'IB'),
    'WALL':        (2, 7,  'Breaks and vanishes: nothing is left', 'I'),
    'WALL_CRUMBLE': (2, 8, 'Pieces fly along the hit, gone after about 1 s (handrails)', 'IB'),
    'CEILING':     (2, 12, 'break_ parts launched as one body, gone after about 3 s', 'IBD'),
    'PILLAR':      (2, 48, 'Pieces fly along the hit, fade after 2-3 s (pillars, signs)', 'IB'),
    'JUMP_PAD':    (4, 16, 'Launches players into the air', 'I'),
    # The game's own special breakables (type numbers past 20)
    'BREAK_SOLID': (1, 15, 'Breaks, but its pieces never move (car)', 'IB'),
    'BRIDGE_SECTION': (2, 4, 'Normal attacks don\'t break it (Light Palace bridges)', 'IBD'),
    'TOUCH_ROLL':  (2, 17, 'break_ parts appear as a platform (gift box)', 'IBD'),
    'COLLAPSING_FLOOR': (2, 23, 'Pieces fall straight down, fade after about 3 s (floors)', 'IB'),
    'SUPPORT_PILLAR': (2, 28, 'Pieces fly along the hit, fade after 2-3 s (bridge pillars)', 'IB'),
    'FALLING_SIGN': (2, 53, 'Bobs up and down; pieces fall and hurt, gone after 1 s', 'IBD'),
    'EVENT_PROP':  (2, 54, 'Bobs up and down, can\'t be broken', 'I'),
    'FALLING_BRIDGE': (2, 58, 'Falls by itself when the map starts', 'IB'),
    'RUBBLE':      (2, 74, 'Edgar\'s Dream rubble: was invisible in the test', 'IBD'),
    'GAME':        (None, None, 'Kept as the imported map had it', 'IBD'),
    # found with the debris test map
    'CEILING_FALL': (2, 13, 'Pieces fall straight down, fade after about 3 s', 'IB'),
    'DEBRIS_FLASH': (2, 22, 'break_ parts gone in under 1 s; stay_ parts float', 'IBD'),
    'DEBRIS_SHORT': (2, 27, 'break_ parts show 1-2 s and fade', 'IBD'),
    'DEBRIS_FALLS': (2, 29, 'break_ parts fall down, stay a few seconds', 'IBD'),
    'DEBRIS_GENTLE': (2, 47, 'break_ parts launched gently; stay_ parts float', 'IBD'),
    'BOB_DEBRIS':  (2, 52, 'Bobs up and down; breaks as Debris Flies Off', 'IBD'),
    # keyframed moving objects (types the game leaves empty; Phantom Dust: Rebirth gives them the container's class)
    'ALWAYS_ANIMATE': (2, 60, 'Plays its keyframed animation from the start of the map, collision moving with it',
                       'IB'),
    'BREAK_ANIMATE': (2, 61, 'Plays its keyframed animation once broken, collision moving with it', 'IB'),
}

# Object sounds (header 0xF8 entries): the values the game's own objects use, with what uses them
BREAK_SOUNDS = [         # [1]: when it is hit or breaks
    (0xFFFF, 'No sound', 'Silent (some of the game\'s own fences and signs)'),
    (0x11, 'Light metal', 'Barricades, cones, street lamps, road signs, handrails (Spiral Highway)'),
    (0x13, 'Wall', 'Walls, pillars, handrails (Lost Palace)'),
    (0x14, 'Wooden furniture', 'Benches, chairs, tables (Lost Palace)'),
    (0x15, 'Glass', 'Glass handrails (Lost Palace)'),
    (0x16, 'Concrete', 'Bridges, floors, broken gates, containers'),
    (0x17, 'Heavy metal', 'Cars, oil cans, tanks'),
    (0x18, 'Iron road', 'Iron road sections (Spiral Highway)'),
    (0x19, 'Big metal', 'Containers, helicopter (Lunar Plains)'),
    (0x1A, 'Cardboard', 'Gift boxes, cardboard boxes'),
    (0x1C, 'Office chair', 'Office chairs (Silent Sanctuary)'),
    (0x1D, 'Railing', 'Fences, guardrails, handrails (Lunar Plains)'),
]
PIECE_SOUNDS = [         # [2]: its loose pieces hitting things
    (0xFFFF, 'No sound', 'Silent (most of the game\'s own objects)'),
    (0x24, 'Heavy rubble', 'Walls, pillars, containers, helicopter'),
    (0x25, 'Glass shards', 'Glass handrails'),
    (0x26, 'Concrete pieces', 'Bridges, floors, broken gates'),
]

# Types whose class moves the object by its own animation (Mvan): without one the game crashes on load
NEEDS_ANIMATION = {(2, 6), (2, 26), (2, 60), (2, 61)}

# The game's jump pads carry their own effect block (object definition word [9], the Intact state), the same bytes in
# every map that has pads (st05 / st06 / st07 / st08): class 11 (a sound, 79: the pad's hum) and class 7 (the purple
# "jump point" particles), both at the pad's own origin.
JUMP_PAD_EFFECTS = bytes.fromhex(
    '454630300200b8000b00ff000000000000000000000000000000000000000000000000000000803f0000803f0000803f0100000100000000'
    '000000000000000000009e4200000000000000000000000000000000000000000000000000000000000000000700ff000000000000000000'
    '000000000000000000000000000000000000803f0000803f0000803f00000000000000000000000000000000000000000000000000000000'
    '000000000000000000000000000000000000000000000000')
assert len(JUMP_PAD_EFFECTS) == 8 + 2 * 0x5C   # EF00 header + 2 entries (the hex had 2 bytes too many in its
# second entry until 1.6.1: the particles' kind byte landed at +2, so pads hummed but showed no particles)


# Keyframed moving objects: the placement's own animation (location, rotation) is the object's animation. Phantom
# Dust: Rebirth (pdnet gamepatches MovingObjects, 2026-11-30) gives 2-60 / 2-61 the container's class (2-6: plays
# its Broken state's animation, its collision moving with joint 0) and breaks 2-60 by itself on its first update.
# Written as: Intact and Broken = the same model, the Broken state's collision bound to joint 0, the animation on
# joint 0 of the Broken state, repeated up to the last frame the game can key (the class holds the last frame).
MOVING = {(2, 60), (2, 61)}

# Types that move their Debris model, not their Broken pieces (debris test map): the export writes the break_ parts as
# the Debris (one physics body, collision from its mesh) and keeps only the stay_ parts in the Broken model
DEBRIS_MOVES = {(2, 1), (2, 2), (2, 12), (2, 17), (2, 22), (2, 27), (2, 29), (2, 47), (2, 52), (2, 74)}

# Short names for the dropdown and for imported collections: what the object does
LABELS = {
    'SOLID': 'Unbreakable', 'BREAK_SCATTER': 'Debris Flies Off (1-3 s)', 'BREAK_ROLL': 'Debris Flies, Shots Pass',
    'CRUMBLE': 'Pieces Fly (under 1 s)', 'BREAK_TOUCH': 'Pieces Fly (5 s)', 'WALL': 'Vanishes When Broken',
    'WALL_CRUMBLE': 'Pieces Fly (1 s)', 'CEILING': 'Debris Only (3 s)', 'PILLAR': 'Pieces Fly (2-3 s)',
    'JUMP_PAD': 'Jump Pad', 'BREAK_SOLID': 'Breaks, Stays Put', 'BRIDGE_SECTION': 'Unbreakable Bridge',
    'TOUCH_ROLL': 'Pieces Stay, Debris Platform', 'COLLAPSING_FLOOR': 'Pieces Fall (3 s)',
    'SUPPORT_PILLAR': 'Pieces Fly (2-3 s), Pillar', 'FALLING_SIGN': 'Bobs, Pieces Fall (1 s)',
    'EVENT_PROP': 'Bobs, Unbreakable', 'FALLING_BRIDGE': 'Falls by Itself', 'RUBBLE': 'Rubble (Not Working)',
    'GAME': 'Other Game Type',
    'CEILING_FALL': 'Pieces Fall (3 s), Ceiling', 'DEBRIS_FLASH': 'Debris Flash (under 1 s)',
    'DEBRIS_SHORT': 'Debris Short (1-2 s)', 'DEBRIS_FALLS': 'Debris Falls Down', 'DEBRIS_GENTLE': 'Debris Gentle',
    'BOB_DEBRIS': 'Bobs, Debris Flies Off',
    'ALWAYS_ANIMATE': 'Always Animate', 'BREAK_ANIMATE': 'Break to Animate',
}

# What each behaviour does, for the Collection panel (lines). "Pieces" = the Broken child collection / break_ parts,
# "Debris" = the Debris child collection / debris_ parts. Measured on the debris test map.
_DEBRIS_NOTE = ('The break_ parts move together as one body players', 'can stand on; stay_ parts appear and stay.')
_DEBRIS_TYPE = _DEBRIS_NOTE
_PIECES_TYPE = ('Each break_ part flies as its own piece; stay_', 'parts stay where they are.')
_MOVING_HELP = ('Keyframe the object itself (location, rotation):', 'the game plays that animation, its collision',
                'moving along. Needs Phantom Dust: Rebirth.')
HELP = {
    'SOLID': ('Never breaks. It blocks players and attacks like a', 'piece of the map; the camera passes through it.',
              'The game uses it for lamps and signs.'),
    'BREAK_SCATTER': ('Breaks after "Hits to break": the break_ parts are',
                      'launched up / along the hit and fade in 1-3 s.') + _DEBRIS_TYPE +
                     ('The game\'s most used type (handrails, walls, signs).',),
    'BREAK_ROLL': ('As Debris Flies Off, but attacks fly through it (it', 'still breaks) and players don\'t collide with it.')
                  + _DEBRIS_TYPE + ('Cones, barricades.',),
    'CRUMBLE': ('Breaks after "Hits to break": the pieces fly along', 'the hit and are gone in under 1 s (no fade).')
               + _PIECES_TYPE + ('Walls (one stay_ stump).',),
    'BREAK_TOUCH': ('Pieces fly along the hit, roll a little and fade', 'after about 5 s.') + _PIECES_TYPE +
                   ('Walking into it did not break it in the test.', 'Chairs, glass railings.'),
    'WALL': ('Breaks and disappears: nothing is left. It sits a', 'bit higher than placed.'),
    'WALL_CRUMBLE': ('Pieces fly along the hit, gone after about 1 s', '(no fade).') + _PIECES_TYPE +
                    ('Lost Palace handrails.',),
    'CEILING': ('The break_ parts are launched, gone after about', '3 s; stay_ parts do not appear.') + _DEBRIS_NOTE,
    'PILLAR': ('Pieces fly along the hit (a bit less), fade after', '2-3 s.') + _PIECES_TYPE + ('Pillars, signs.',),
    'BREAK_SOLID': ('Takes "Hits to break" hits, then swaps to its Broken', 'model. Its pieces stay where they are (no physics);',
                    'the game uses it for the car on Spiral Highway.'),
    'BRIDGE_SECTION': ('Normal attacks did not break it in the test. Light', 'Palace bridges X/Y (broken by the map).'),
    'TOUCH_ROLL': ('The break_ parts appear as a platform players can', 'stand on. Walking into it did not break it in the',
                   'test. Light Palace gift box.') + _DEBRIS_NOTE,
    'COLLAPSING_FLOOR': ('Pieces fall straight down (no push from the hit),', 'fade after about 3 s.') + _PIECES_TYPE +
                        ('Lost Palace and Sein floors.',),
    'SUPPORT_PILLAR': ('Pieces fly along the hit, fade after 2-3 s.',) + _PIECES_TYPE +
                      ('Lost Palace bridge pillars (stay_ base).',),
    'FALLING_SIGN': ('Bobs up and down slowly. When hit its pieces fall', 'and can hurt players, gone after about 1 s.',
                     'Dawn City\'s flying sign.'),
    'EVENT_PROP': ('Bobs up and down, can\'t be broken (Dawn City rubble,', 'signs and track).'),
    'FALLING_BRIDGE': ('Falls down by itself as soon as the map starts', '(Sein\'s bridges and floors).'),
    'RUBBLE': ('Was invisible in the test (Edgar\'s Dream rubble).',),
    'GAME': ('One of the game\'s own object types, kept as the', 'imported map had it (category / type below).',
             'Its exact behaviour isn\'t named yet; the game picks it', 'from the factory table (FORMATS.md).'),
    'JUMP_PAD': ('Not breakable. Players who touch its collider are', 'launched up by "Jump power". The game\'s own pads are',
                 'invisible: the collider is the trigger, a model is', 'only decoration.'),
    'CEILING_FALL': ('Pieces fall straight down (no push from the hit),', 'fade after about 3 s.') + _PIECES_TYPE,
    'DEBRIS_FLASH': ('The break_ parts appear and are gone in under 1 s', '(no fade); stay_ parts float in the air forever.') + _DEBRIS_NOTE,
    'DEBRIS_SHORT': ('The break_ parts show 1-2 s, then fade.',) + _DEBRIS_NOTE,
    'DEBRIS_FALLS': ('The break_ parts fall down, stay a few seconds,', 'then fade.') + _DEBRIS_NOTE,
    'DEBRIS_GENTLE': ('The break_ parts are launched gently and fade fast;', 'stay_ parts float in the air forever.') + _DEBRIS_NOTE,
    'ALWAYS_ANIMATE': _MOVING_HELP,
    'BREAK_ANIMATE': _MOVING_HELP,
    'BOB_DEBRIS': ('Bobs up and down slowly. Breaks as Debris Flies Off:', 'the break_ parts are launched, fade after about',
                   '1 s.') + _DEBRIS_NOTE,
}


# What each category-type does, measured in game (debris test map, 2026-11-28; tools/debris_test_map.py) and checked
# against the game's own objects (all 19 maps). Every type moves one kind of part only:
#   collider breakable off: the break_ parts are the Broken model's pieces (physics, no collision);
#   collider breakable on:  the break_ parts are the Debris model (one physics body players can walk on), and the
#                           stay_ parts (Broken model) appear and stay.
# "inertial" = launched along the hit; "fall down" = drops straight down. (category, type): (name, lines, usable)
TYPES = {
    (1, 4): ('Unbreakable', ('Never breaks. Lamps, signs.',), True),
    (1, 15): ('Breaks, pieces stay', ('Breaks into its stay_ pieces. The car on Spiral', 'Highway.'), True),
    (4, 16): ('Jump pad', ('Launches players who touch its collider.',), True),
    (2, 1): ('Collider breakable, inertial', ('break_ launched up / along the hit, walkable, fades',
                                             'in 1-3 s; stay_ stay forever. The game\'s most used',
                                             'type (handrails, walls, signs).'), True),
    (2, 2): ('As 2-1, shots pass through', ('As 2-1, but attacks fly through it (it still breaks)',
                                           'and players don\'t collide. Cones, barricades.'), True),
    (2, 3): ('Inertial, under 1 s', ('break_ launched along the hit, gone in under 1 s', '(no fade). Walls (one stay_ stump).'), True),
    (2, 4): ('Unbreakable (bridge)', ('Normal attacks don\'t break it. Light Palace bridges.',), False),
    (2, 5): ('No player collision', ('Attacks hit it, players walk through. Sits a bit', 'higher. Did not break in the test.'), False),
    (2, 6): ('Moves by animation', ('Plays its animation once hit (container). Needs an', 'animation, else the game crashes.'), True),
    (2, 7): ('Breaks, leaves nothing', ('Breaks and disappears: nothing is left.', 'Sits a bit higher.'), True),
    (2, 8): ('Inertial, about 1 s', ('break_ launched along the hit, gone after about 1 s', '(no fade). Lost Palace handrails.'), True),
    (2, 12): ('Collider breakable, about 3 s', ('break_ launched, walkable, gone after about 3 s;', 'stay_ do not appear.'), True),
    (2, 13): ('Fall down, about 3 s', ('break_ fall straight down (no push from the hit),', 'fade after about 3 s.'), True),
    (2, 17): ('Collider breakable', ('stay_ stay forever; break_ appears, walkable.', 'Gift box (touch).'), True),
    (2, 18): ('Inertial, about 5 s', ('break_ launched along the hit, roll a little, fade', 'after about 5 s. Chairs, gift box, glass (touch).'), True),
    (2, 22): ('Collider breakable, under 1 s', ('break_ appears, walkable, gone in under 1 s (no', 'fade); stay_ float in the air forever.'), True),
    (2, 23): ('Fall down, about 3 s', ('break_ fall straight down, fade after about 3 s.', 'Lost Palace and Sein floors.'), True),
    (2, 26): ('Moves by animation', ('Plays its animation once hit (Spiral Highway iron', 'road). Needs an animation.'), True),
    (2, 27): ('Collider breakable, 1-2 s', ('break_ shows 1-2 s, walkable, fades; stay_ stay', 'forever.'), True),
    (2, 28): ('Inertial, 2-3 s', ('break_ launched along the hit, fade after 2-3 s.', 'Support pillars (stay_ base).'), True),
    (2, 29): ('Collider breakable, fall down', ('break_ falls down, walkable, stays a few seconds,', 'fades; stay_ stay forever.'), True),
    (2, 30): ('Inertial, about 5 s', ('As 2-18: break_ launched, roll a little, fade after', 'about 5 s.'), True),
    (2, 37): ('Not usable (no collision)', ('No collision, attacks pass through, never breaks.',), False),
    (2, 38): ('Not usable (no collision)', ('No collision, attacks pass through, never breaks.',), False),
    (2, 42): ('Unbreakable', ('Solid, did not break in the test.',), False),
    (2, 43): ('Unbreakable', ('Solid, did not break in the test.',), False),
    (2, 47): ('Collider breakable, fades', ('break_ launched gently, walkable, fades fast; stay_', 'float in the air forever.'), True),
    (2, 48): ('Inertial, 2-3 s', ('break_ launched along the hit (a bit less), fade', 'after 2-3 s. Pillars, signs.'), True),
    (2, 52): ('Bobs; collider breakable', ('Bobs up and down slowly. Breaks as 2-1: break_', 'launched, walkable, fades after about 1 s.'), True),
    (2, 53): ('Bobs; fall down, 1 s', ('Bobs up and down. break_ fall down and can hurt,', 'gone after about 1 s. Dawn City flying sign.'), True),
    (2, 54): ('Bobs, unbreakable', ('Bobs up and down faster, never breaks. Dawn City', 'signs and rubble.'), True),
    (2, 57): ('Falls at map start', ('Falls down as soon as the map starts.',), False),
    (2, 58): ('Falls, then collapses', ('Falls by itself (Sein bridges and floors).',), False),
    (2, 60): ('Always animate (keyframes)', ('Plays its keyframed animation from the map start,',
                                             'collision moving with it. Keyframe the object',
                                             'itself. Needs Phantom Dust: Rebirth.'), True),
    (2, 61): ('Break to animate (keyframes)', ('Plays its keyframed animation once broken ("Hits',
                                               'to break"), collision moving with it. Keyframe the',
                                               'object itself. Needs Phantom Dust: Rebirth.'), True),
    (2, 74): ('Rubble (untested setup)', ('Invisible in the test. The game\'s rubble is', 'collider breakable (value 2, damage 2).'), False),
}
for _t in range(65, 69):
    TYPES[(2, _t)] = ('Unbreakable (ruin)', ('Unbreakable; Edgar\'s Dream ruin part, needs that', 'map\'s setup.'), False)
for _t in range(69, 73):
    TYPES[(2, _t)] = ('Not usable (invisible)', ('Invisible, its model copied up a vertical line.',), False)
TYPES[(2, 73)] = TYPES[(2, 75)] = ('Not usable (invisible)', ('Invisible, no collision.',), False)

# Types whose break_ parts are the Debris model (one physics body players can walk on; stay_ parts stay in the
# Broken model). In every other breakable type the break_ parts are the Broken model's pieces.
COLLIDER_BREAKABLE = {(2, 1), (2, 2), (2, 12), (2, 17), (2, 22), (2, 27), (2, 29), (2, 47), (2, 52), (2, 74)}

# The Behaviour dropdown: the usable types first, then the others; "1-4  Unbreakable", its lines as the tooltip
TYPE_ORDER = sorted(TYPES, key=lambda t: (t not in MOVING, not TYPES[t][2], t))


def collider_breakable(category, typ):
    """True / False for a known type, None for one never tested."""
    if (category, typ) not in TYPES:
        return None
    return (category, typ) in COLLIDER_BREAKABLE


def preset_for(category, typ):
    """The PRESETS key of a category / type ('GAME' when no preset has it)."""
    return next((k for k, v in PRESETS.items() if v[0] == category and v[1] == typ), 'GAME')


def type_info(category, typ):
    """(short name, panel lines, usable) of a category / type, or None when it was never tested."""
    return TYPES.get((category, typ))


def _tagged(tag, data):
    return tag + data


def add_objects(b, objects, placements):
    """Return a new .dat with these objects as the stage's only objects.

    objects:    list of dict(name, roots=(intact, broken, debris) .alr root indices or None,
                collision=[(v0, v1, v2, surface)] in the object's local game space, or None)
    placements: list of dict(object=index into objects, category, type, pos=(x, y, z), rot=(x, y, z),
                extra=(u8, u8) optional)
    The game original's own object tables are left in the file but no longer used."""
    buf = bytearray(b)
    buf += b'\0' * (-len(buf) % 4)

    # names
    names = b''.join(o['name'].encode('ascii', 'replace')[:31] + b'\0' for o in objects)
    buf += b'NM00'
    names_off = len(buf)
    buf += names
    buf += b'\0' * (-len(buf) % 4)

    # per-object collision chains, one per state (intact, broken, debris; each ends with its own 0xFF), and the
    # objects' own effect blocks (EF00 tables carried over from an imported map)
    col_off, fx_off = [], []
    for o in objects:
        cols = list(o.get('collisions') or [o.get('collision'), None, None]) + [None, None, None]
        joints = list(o.get('collision_joints') or []) + [None, None, None]   # per state: the joint it follows
        offs = []
        for tris, joint in zip(cols[:3], joints[:3]):
            if tris:
                block, _ = build_block(tris, grid=OBJECT_GRID)
                if joint is not None:
                    from .collision_build import bind_joint
                    block = bind_joint(block, joint)
                offs.append(len(buf))
                buf += block
                buf += b'\0' * (-len(buf) % 4)
            else:
                offs.append(NONE)
        col_off.append(offs)
        fxs = list(o.get('effects') or []) + [None, None, None]
        offs = []
        for raw in fxs[:3]:
            if raw:
                offs.append(len(buf))
                buf += raw
                buf += b'\0' * (-len(buf) % 4)
            else:
                offs.append(NONE)
        fx_off.append(offs)
    # the objects' own animations (OA blocks: u32 count, u32 size, keys), carried over from an imported map
    anim_off = []
    for o in objects:
        offs = []
        for raw in (list(o.get('anims') or []) + [None, None, None])[:3]:
            if raw:
                offs.append(len(buf))
                buf += raw
                buf += b'\0' * (-len(buf) % 4)
            else:
                offs.append(NONE)
        anim_off.append(offs)

    # object table
    buf += b'OB00'
    ob_off = len(buf)
    for i, o in enumerate(objects):
        roots = [NONE if r is None else r for r in (list(o['roots']) + [None, None, None])[:3]]
        offs = anim_off[i] + col_off[i] + fx_off[i]          # animations, collisions, effects (per state)
        tail = (0, NONE) if i == 0 else (NONE, NONE)
        buf += struct.pack('<3I9I2I', *roots, *offs, *tail)

    # object sounds: one entry for every object (see the notes at the top); imported ones keep the map's own
    buf += b'OS00'
    snd_off = len(buf)
    for o in objects:
        snd = list(o.get('sounds') or [])[:8]
        snd += [0xFFFF] * (8 - len(snd))
        buf += struct.pack('<8H', *[int(x) & 0xFFFF for x in snd])

    # one placement list per slot the placements name (slot 0: the default list, used by a variant without its own
    # list 1 + variant); a placement without slots is in list 0
    lists = {}
    for p in placements:
        for slot in p.get('slots') or (0,):
            lists.setdefault(int(slot), []).append(p)
    ps = {}
    for slot in sorted(lists):
        buf += b'PS0/' if slot == 0 else b'PS0%d' % (slot - 1)     # the game's tags: PS0/, PS01 (slot 2), PS02
        ps[slot] = len(buf)
        for p in lists[slot]:
            e6, e7 = p.get('extra', (0, 0))
            buf += struct.pack('<i4BI3f3f', p['object'], p['category'], p['type'], e6, e7, 0, *p['pos'], *p['rot'])

    struct.pack_into('<I', buf, dat.H_NAMES, names_off)
    struct.pack_into('<I', buf, dat.H_OBJECT_COUNT, len(objects))
    struct.pack_into('<I', buf, dat.H_OBJECTS, ob_off)
    struct.pack_into('<I', buf, dat.H_OBJECT_SOUNDS, snd_off)
    for slot in range(11):
        struct.pack_into('<I', buf, dat.H_LAYOUT_SLOTS + 4 * slot, ps.get(slot, NONE))
        struct.pack_into('<I', buf, dat.H_LAYOUT_COUNTS + 4 * slot, len(lists[slot]) if slot in ps else NONE)
    struct.pack_into('<I', buf, dat.H_FILE_SIZE, len(buf))
    return bytes(buf)


def read_objects(b):
    """Names, object table entries and placements as the game would see them (for checks)."""
    h = dat.header(b)
    names, o = [], h['names']
    for _ in range(h['object_count']):
        e = b.index(b'\0', o)
        names.append(b[o:e].decode('ascii', 'replace'))
        o = e + 1
    table = [struct.unpack_from('<14I', b, h['objects'] + i * 0x38) for i in range(h['object_count'])]
    places = []
    for slot, off, cnt in dat.placement_tables(b):
        for i in range(cnt):
            oid, cat, typ, e6, e7, _pad, *rest = struct.unpack_from('<i4BI3f3f', b, off + i * 0x24)
            places.append(dict(slot=slot, object=oid, category=cat, type=typ, extra=(e6, e7),
                               pos=tuple(rest[:3]), rot=tuple(rest[3:]), offset=off + i * 0x24))
    return names, table, places


def breakable_placements(b):
    """Placements whose object breaks into pieces or debris (a broken or debris model in its definition): the only
    things that use the game's debris grid (collision_build.GRID_CELLS_MAX)."""
    _names, table, places = read_objects(b)
    n = 0
    for p in places:
        oid = p['object'] & 0xFFFF
        if 0 <= oid < len(table) and (table[oid][1] != NONE or table[oid][2] != NONE):
            n += 1
    return n
