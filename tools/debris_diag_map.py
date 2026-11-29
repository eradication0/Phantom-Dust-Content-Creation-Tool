"""Diagnostic map: the debris test map's crates (which worked) next to crates built like the add-on's export (which
did not), changing one thing at a time, to find what stops the pieces / debris from showing.

    python tools/debris_diag_map.py BASE_DAT BASE_ALR OUT_DIR [--map st03] [--floor 20]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'addon', 'phantom_dust_stage'))
import surface_test_map as stm  # noqa: E402
import debris_test_map as dtm  # noqa: E402
from effect_test_map import label_atlas_for  # noqa: E402
from pdstage import alr_build, objects_build  # noqa: E402

TEST = dict(size=60.0, layout='quad', piece=14.0, intact=(0, 0, 0, 0), pv=3, stay=False, debris=False, slab=8.0)
ADDON = dict(size=20.0, layout='oct', piece=9.6, intact=(0, 2, 2, 0), pv=4, stay=False, debris=False, slab=2.7)

PADS = [
    ('A 2-18 test crate', (2, 18), TEST),
    ('B A + hits 2 dmg 2', (2, 18), dict(TEST, intact=(0, 2, 2, 0))),
    ('C A + value 4', (2, 18), dict(TEST, pv=4)),
    ('D A + 8 pieces', (2, 18), dict(TEST, layout='oct', piece=28.8)),
    ('E A small 20', (2, 18), dict(TEST, size=20.0, piece=4.7)),
    ('F add-on export', (2, 18), ADDON),
    ('G F + value 3', (2, 18), dict(ADDON, pv=3)),
    ('H F + hits 1 dmg 0', (2, 18), dict(ADDON, intact=(0, 0, 0, 0))),
    ('I 2-23 test crate', (2, 23), TEST),
    ('J 2-23 add-on', (2, 23), ADDON),
    ('K 2-29 test crate', (2, 29), dict(TEST, debris=True)),
    ('L 2-29 add-on', (2, 29), dict(ADDON, layout='quad', piece=4.7, stay=True, debris=True)),
]


def models(o, num):
    box = dtm.platform_box
    mat = lambda i: dict(diffuse=('new', i), normal=None, reflection=None, specular=(0, 0, 0, 0))  # noqa: E731
    S = o['size']
    h = S / 2
    mesh, col_i = box((-h, 0.0, -h), (h, S, h), mat(0))
    G = dtm.GRID
    c, r = (num - 1) % G, (num - 1) // G
    mesh['verts'] = [(p, n, ((c + uv[0]) / G, (r + uv[1]) / G), col) for p, n, uv, col in mesh['verts']]
    intact = dict(meshes=[mesh], nodes=[dict(flags=0x0004, values=o['intact'])])
    meshes, nodes = [], [dict(flags=0, values=(0, 0, 0, 0))]
    q = o['piece'] / 2
    if o['layout'] == 'quad':
        centres = [(sx * h / 2, S / 2, sz * h / 2) for sx, sz in ((-1, -1), (-1, 1), (1, -1), (1, 1))]
    else:
        centres = [(sx * h / 2, sy * S / 4 + S / 2, sz * h / 2) for sy in (-1, 1) for sx in (-1, 1) for sz in (-1, 1)]
    for k, (cx, cy, cz) in enumerate(centres):
        lo, hi = (cx - q, cy - q, cz - q), (cx + q, cy + q, cz + q)
        m, _ = box(lo, hi, mat(1))
        m['node'] = k + 1
        n = dict(flags=0x0004, parent=0, values=(o['pv'], 0, 0, 0), box=(lo, hi))
        if o['stay']:
            n['marker'] = alr_build.STAY_MARKER
        meshes.append(m)
        nodes.append(n)
    broken = dict(meshes=meshes, nodes=nodes)
    if not o['debris']:
        return (intact, broken), (col_i, None)
    slab, col_d = box((-h, 0.0, -h), (h, o['slab'], h), mat(2))
    debris = dict(meshes=[slab], nodes=[dict(flags=0x0004, values=(0, 0, 0, 0))])
    return (intact, broken, debris), (col_i, None, col_d)


def main():
    from platform_test_map import box
    dtm.platform_box = box
    ap = argparse.ArgumentParser()
    ap.add_argument('base_dat')
    ap.add_argument('base_alr')
    ap.add_argument('out_dir')
    ap.add_argument('--map', default='st03')
    ap.add_argument('--floor', type=float, default=20.0)
    a = ap.parse_args()
    Y = a.floor
    stm.label_atlas = label_atlas_for([p[0] for p in PADS])
    d, m, _s, _p = stm.build(a.base_dat, a.base_alr, [0x08] * len(PADS), start_strip=True, floor_y=Y)
    add, keys = [], []
    for i, (_l, _t, o) in enumerate(PADS):
        mods, cols = models(o, i + 1)
        keys.append((len(add), len(mods), cols))
        add += list(mods)
    textures = [dict(name='pd_dbg_intact', width=512, height=512, levels=dtm.number_atlas()),
                dict(name='pd_dbg_pieces', width=32, height=32, levels=dtm.texture((30, 30, 220, 255), (60, 60, 140, 255))),
                dict(name='pd_dbg_debris', width=32, height=32, levels=dtm.texture((220, 120, 30, 255), (140, 70, 20, 255)))]
    new_alr, stats = alr_build.rebuild(m, add_models=add, textures=textures)
    roots = stats['added_roots']
    cols_n = stm.COLS
    rows = (len(PADS) + 1 + cols_n - 1) // cols_n
    x0, z_far = -cols_n * stm.PAD / 2, rows * stm.PAD / 2
    objects, placements = [], []
    for i, ((_l, (cat, typ), _o), (k, n, cols)) in enumerate(zip(PADS, keys)):
        r = list(roots[k:k + n]) + [None] * (3 - n)
        objects.append(dict(name='pd_diag_%d' % (i + 1), roots=tuple(r), collisions=list(cols) + [None] * (3 - n)))
        c, rr = i % cols_n, i // cols_n
        placements.append(dict(object=i, category=cat, type=typ,
                               pos=(x0 + (c + 0.5) * stm.PAD, Y, z_far - (rr + 0.5) * stm.PAD), rot=(0, 0, 0)))
    d = objects_build.add_objects(d, objects, placements)
    d = dtm.brighten(d)
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, a.map + '.dat'), 'wb').write(d)
    open(os.path.join(a.out_dir, a.map + '.alr'), 'wb').write(new_alr)


if __name__ == '__main__':
    main()
