"""Build a debris test map: numbered pads, each with one breakable crate, to document how every destructible
object type behaves once broken (rolls, crumbles, floats, falls, inherits the hit's velocity...).

    python tools/debris_test_map.py BASE_DAT BASE_ALR OUT_DIR [--map st03] [--floor 400]

Every crate has all three states, each in its own colour, so the tester can say which models the game shows:
    intact = yellow/black stripes, broken pieces = red (4 pieces), debris = blue (a flat slab).
Pads 1-39 are the category 2 types (one class each, from the game's object factory). Pads 40+ keep the type
fixed (2-1 roll, 2-3 crumble) and change one node value, to see what each value does.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'addon', 'phantom_dust_stage'))
import surface_test_map as stm  # noqa: E402
from effect_test_map import label_atlas_for  # noqa: E402
from pdstage import alr_build, objects_build  # noqa: E402

S = 60.0                  # crate size
CEIL_H = 30.0             # ceiling crates hang this high (bottom above the floor), within reach
PIECE = 14.0              # broken piece size (small, so their flight is easy to follow)
GRID = 8                  # number atlas: 8 x 8 cells

# defaults: intact root values, piece values, piece marker, piece mass (None = from the geometry), debris values
BASE = dict(intact=(0, 0, 0, 0), piece=(3, 0, 0, 0), stay=False, mass=None, debris=(0, 0, 0, 0), high=False)

# (label, (category, type), changes to BASE)
TYPES = [
    ('2-1 roll', (2, 1), {}), ('2-2 roll', (2, 2), {}), ('2-3 crumble', (2, 3), {}),
    ('2-4 hitif roll', (2, 4), {}), ('2-5 hitif', (2, 5), {}), ('2-7 wall roll', (2, 7), {}),
    ('2-8 wall crumble', (2, 8), {}), ('2-12 ceiling roll', (2, 12), dict(high=True)),
    ('2-13 ceiling crumble', (2, 13), dict(high=True)), ('2-17 touch roll', (2, 17), {}),
    ('2-18 touch crumble', (2, 18), {}), ('2-22 floor roll', (2, 22), {}), ('2-23 floor crumble', (2, 23), {}),
    ('2-27 pillar roll', (2, 27), {}), ('2-28 pillar crumble', (2, 28), {}), ('2-29 pillar2 roll', (2, 29), {}),
    ('2-30 pillar2 crumble', (2, 30), {}), ('2-37 roll K', (2, 37), {}), ('2-38 crumble K', (2, 38), {}),
    ('2-42 random floor', (2, 42), {}), ('2-43 floor crumble T', (2, 43), {}), ('2-47 roll', (2, 47), {}),
    ('2-48 crumble', (2, 48), {}), ('2-52 float roll', (2, 52), {}), ('2-53 float crumble', (2, 53), {}),
    ('2-54 float crash', (2, 54), {}), ('2-57 fall crash', (2, 57), {}), ('2-58 fall crumble', (2, 58), {}),
] + [('2-%d ruin' % t, (2, t), {}) for t in range(65, 74)] + [
    ('2-74 roll', (2, 74), {}), ('2-75 crumble', (2, 75), {}),
]
VARIANTS = [
    ('2-1 pieces harmless', (2, 1), dict(piece=(0, 0, 0, 0))),
    ('2-1 pieces stay', (2, 1), dict(stay=True)),
    ('2-1 light pieces', (2, 1), dict(mass=200.0)),
    ('2-1 debris goes', (2, 1), dict(debris=(2, 0, 0, 0))),
    ('2-1 needs 3 hits', (2, 1), dict(intact=(0, 0, 3, 0))),
    ('2-1 damage 20', (2, 1), dict(intact=(0, 20, 0, 0))),
    ('2-3 pieces harmless', (2, 3), dict(piece=(0, 0, 0, 0))),
    ('2-3 pieces stay', (2, 3), dict(stay=True)),
    ('2-3 light pieces', (2, 3), dict(mass=200.0)),
    ('2-3 debris goes', (2, 3), dict(debris=(2, 0, 0, 0))),
    ('2-52 light pieces', (2, 52), dict(mass=200.0)),
    ('2-52 debris goes', (2, 52), dict(debris=(2, 0, 0, 0))),
]
PADS = TYPES + VARIANTS


def texture(colour_a, colour_b, size=32):
    """Two-colour diagonal stripes (BGRA), with mipmaps."""
    out = bytearray()
    for y in range(size):
        for x in range(size):
            out += bytes(colour_a if ((x + y) * 4 // size) % 2 else colour_b)
    levels, w, cur = [bytes(out)], size, bytes(out)
    while w > 1:
        nw = w // 2
        nxt = bytearray()
        for y in range(nw):
            for x in range(nw):
                px = [cur[4 * ((2 * y + dy) * w + 2 * x + dx):][:4] for dy in (0, 1) for dx in (0, 1)]
                nxt += bytes(sum(p[c] for p in px) // 4 for c in range(4))
        levels.append(bytes(nxt))
        cur, w = bytes(nxt), nw
    return levels


def number_atlas(size=512):
    """Yellow cells with the pad number in black (BGRA, mipmaps): every intact crate shows its own number."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGBA', (size, size), (230, 190, 20, 255))
    d = ImageDraw.Draw(im)
    cw = size // GRID
    try:
        font = ImageFont.load_default(size=int(cw * 0.55))
    except TypeError:
        font = ImageFont.load_default()
    for i in range(GRID * GRID):
        cx, cy = (i % GRID) * cw, (i // GRID) * cw
        d.rectangle([cx, cy, cx + cw - 1, cy + cw - 1], outline=(25, 25, 25, 255), width=4)
        t = str(i + 1)
        x0, y0, x1, y1 = d.textbbox((0, 0), t, font=font)
        d.text((cx + (cw - (x1 - x0)) / 2 - x0, cy + (cw - (y1 - y0)) / 2 - y0), t, fill=(15, 15, 15, 255), font=font)
    levels, w, cur = [], size, im
    while True:
        r, g, b, a = cur.split()
        levels.append(Image.merge('RGBA', (b, g, r, a)).tobytes())
        if w == 1:
            return levels
        w //= 2
        cur = cur.resize((w, w), Image.BOX)


def models(opt, num):
    """(intact, broken, debris) model dicts plus collisions for one crate with these options."""
    box = platform_box
    mat = lambda i: dict(diffuse=('new', i), normal=None, reflection=None, specular=(0, 0, 0, 0))  # noqa: E731
    h = S / 2
    mesh, col_i = box((-h, 0.0, -h), (h, S, h), mat(0))
    c, r = (num - 1) % GRID, (num - 1) // GRID             # this crate's number cell in the atlas
    mesh['verts'] = [(p, n, ((c + uv[0]) / GRID, (r + uv[1]) / GRID), col) for p, n, uv, col in mesh['verts']]
    intact = dict(meshes=[mesh], nodes=[dict(flags=0x0004, values=opt['intact'])])
    meshes, nodes = [], [dict(flags=0, values=(0, 0, 0, 0))]
    q = PIECE / 2
    for k, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        cx, cy, cz = sx * h / 2, S / 2, sz * h / 2            # spread inside the crate, mid height
        lo, hi = (cx - q, cy - q, cz - q), (cx + q, cy + q, cz + q)
        m, _ = box(lo, hi, mat(1))
        m['node'] = k + 1
        blo, bhi = (alr_build.box_for_mass(lo, hi, opt['mass']) if opt['mass'] else (lo, hi))
        n = dict(flags=0x0004, parent=0, values=opt['piece'], box=(tuple(blo), tuple(bhi)))
        if opt['stay']:
            n['marker'] = alr_build.STAY_MARKER
        meshes.append(m)
        nodes.append(n)
    broken = dict(meshes=meshes, nodes=nodes)
    slab, col_d = box((-h, 0.0, -h), (h, 8.0, h), mat(2))
    debris = dict(meshes=[slab], nodes=[dict(flags=0x0004, values=opt['debris'])])
    return (intact, broken, debris), (col_i, None, col_d)


def brighten(d):
    """Bright white light from above for the stage/objects (set 0) and characters (set 1), in every map-light
    script of the map (the palace's own light is dim and green)."""
    import struct
    from pdstage import maplight
    out = bytearray(d)
    offsets = {}
    for v in range(maplight.VARIANT_SLOTS):
        o = struct.unpack_from('<I', out, maplight.H_SCRIPT + 4 * v)[0]
        if o != 0xFFFFFFFF and o not in offsets:
            offsets[o] = v
    down = (-0.3, -0.9, -0.3)
    n = sum(c * c for c in down) ** 0.5
    down = tuple(c / n for c in down)
    for o, v in offsets.items():
        sc = maplight.script_of(bytes(out), v)
        old_len = struct.unpack_from('<I', out, o + 4)[0] + 12
        for i in (0, 1):
            maplight.set_light(sc, i, down, (255, 255, 255), (255, 255, 255), diffuse2=(120, 120, 120))
        maplight.set_fog(sc, 0, maplight.FOG_OFF)
        new = maplight.build(sc)
        assert len(new) == old_len, 'light script changed length'
        out[o:o + len(new)] = new
    return bytes(out)


def main():
    global platform_box
    from platform_test_map import box as platform_box
    ap = argparse.ArgumentParser()
    ap.add_argument('base_dat')
    ap.add_argument('base_alr')
    ap.add_argument('out_dir')
    ap.add_argument('--map', default='st03')
    ap.add_argument('--floor', type=float, default=20.0)
    a = ap.parse_args()
    Y = a.floor
    stm.label_atlas = label_atlas_for([p[0] for p in PADS])
    d, m, _stats, _preview = stm.build(a.base_dat, a.base_alr, [0x08] * len(PADS), start_strip=True, floor_y=Y)

    add, keys = [], []
    for i, (label, _ct, ch) in enumerate(PADS):
        opt = dict(BASE, **ch)
        mods, cols = models(opt, i + 1)
        keys.append((len(add), cols))
        add += list(mods)
    textures = [dict(name='pd_dbg_intact', width=512, height=512, levels=number_atlas()),
                dict(name='pd_dbg_pieces', width=32, height=32, levels=texture((30, 30, 220, 255), (60, 60, 140, 255))),
                dict(name='pd_dbg_debris', width=32, height=32, levels=texture((220, 120, 30, 255), (140, 70, 20, 255)))]
    new_alr, stats = alr_build.rebuild(m, add_models=add, textures=textures)
    roots = stats['added_roots']

    cols_n = stm.COLS
    rows = (len(PADS) + 1 + cols_n - 1) // cols_n
    x0, z_far = -cols_n * stm.PAD / 2, rows * stm.PAD / 2
    objects, placements = [], []
    for i, ((label, (cat, typ), ch), (k, cols)) in enumerate(zip(PADS, keys)):
        opt = dict(BASE, **ch)
        objects.append(dict(name='pd_debris_%d' % (i + 1), roots=tuple(roots[k:k + 3]), collisions=list(cols)))
        c, r = i % cols_n, i // cols_n
        y = Y + (CEIL_H if opt['high'] else 0.0)
        placements.append(dict(object=i, category=cat, type=typ,
                               pos=(x0 + (c + 0.5) * stm.PAD, y, z_far - (r + 0.5) * stm.PAD), rot=(0, 0, 0)))
    d = objects_build.add_objects(d, objects, placements)
    d = brighten(d)
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, a.map + '.dat'), 'wb').write(d)
    open(os.path.join(a.out_dir, a.map + '.alr'), 'wb').write(new_alr)
    for i, p in enumerate(PADS):
        print(i + 1, p[0])


if __name__ == '__main__':
    main()
