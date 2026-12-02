"""Prototype: keyframed moving objects as the game's own looping stage models (MD00 slot + animation blob, placed by
an effect record of class 13), like Dawn City's flying rocks and sign.

    python tools/moving_test_map.py BASE_DAT BASE_ALR OUT_DIR [--map st03] [--floor 20]

Pads 1-2: stage models (no collision): 1 circles around (radius 80, 4 s) while turning; 2 bobs 60 units (2 s).
Pads 3-6: objects with the animation as an object animation (OA) and a collider, to see which play and whether the
collision moves: 3 = 2-6 animation in the intact state, 4 = 2-6 animation in the broken state (as the game's
container: plays once hit), 5 = 2-26 intact state, 6 = 2-6 both states.
"""
import argparse
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'addon', 'phantom_dust_stage'))
import surface_test_map as stm  # noqa: E402
import debris_test_map as dtm  # noqa: E402
from effect_test_map import label_atlas_for  # noqa: E402
from pdstage import alr_build, dat, effects_build, motion, objects_build  # noqa: E402


def blobs(b):
    bo, out = struct.unpack_from('<I', b, 0xF4)[0], []
    if bo != 0xFFFFFFFF:
        q = bo + 4
        for _ in range(struct.unpack_from('<I', b, bo)[0]):
            n = struct.unpack_from('<I', b, q)[0]
            out.append(bytes(b[q + 4:q + 4 + n]))
            q += 4 + n
    return out


def put_blobs(b, bl):
    buf = bytearray(b)
    buf += b'\0' * (-len(buf) % 4)
    off = len(buf)
    buf += struct.pack('<I', len(bl)) + b''.join(struct.pack('<I', len(x)) + x for x in bl)
    struct.pack_into('<I', buf, 0xF4, off)
    struct.pack_into('<I', buf, dat.H_FILE_SIZE, len(buf))
    return bytes(buf)


def main():
    from platform_test_map import box
    ap = argparse.ArgumentParser()
    ap.add_argument('base_dat')
    ap.add_argument('base_alr')
    ap.add_argument('out_dir')
    ap.add_argument('--map', default='st03')
    ap.add_argument('--floor', type=float, default=20.0)
    a = ap.parse_args()
    Y = a.floor
    labels = ['1 model circle', '2 model bob', '3 2-6 intact', '4 2-6 hit', '5 2-26 intact', '6 2-6 both']
    stm.label_atlas = label_atlas_for(labels)
    d, m, _s, _p = stm.build(a.base_dat, a.base_alr, [0x08] * len(labels), start_strip=True, floor_y=Y)
    mat = dict(diffuse=('new', 0), normal=None, reflection=None, specular=(0, 0, 0, 0))
    models = []
    for num in (1, 2):
        mesh, _c = box((-20.0, 0.0, -20.0), (20.0, 40.0, 20.0), mat)
        G = dtm.GRID
        c, r = (num - 1) % G, (num - 1) // G
        mesh['verts'] = [(p, n, ((c + uv[0]) / G, (r + uv[1]) / G), col) for p, n, uv, col in mesh['verts']]
        mesh['node'] = 1
        models.append(dict(meshes=[mesh], nodes=[dict(flags=0, values=(0, 0, 0, 0)),
                                                 dict(flags=0x34, parent=0, values=(0, 0, 0, 0))]))
    obj_cols = []
    for num in (3, 4, 5, 6):
        mesh, col = box((-20.0, 0.0, -20.0), (20.0, 40.0, 20.0), mat)
        G = dtm.GRID
        c, r = (num - 1) % G, (num - 1) // G
        mesh['verts'] = [(p, n, ((c + uv[0]) / G, (r + uv[1]) / G), col_) for p, n, uv, col_ in mesh['verts']]
        models.append(dict(meshes=[mesh], nodes=[dict(flags=0x0004, values=(0, 0, 0, 0))]))
        obj_cols.append(col)
    textures = [dict(name='pd_mv_crate', width=512, height=512, levels=dtm.number_atlas())]
    new_alr, stats = alr_build.rebuild(m, add_models=models, textures=textures)
    roots = stats['added_roots']

    # tracks: joint 1, translation = its whole local position (rest 0, 0, 0)
    L1 = 240.0
    circle = dict(joint=1, length=L1, S=[],
                  T=[(f, 80 * math.cos(2 * math.pi * f / L1) - 80, 0.0, 80 * math.sin(2 * math.pi * f / L1))
                     for f in range(0, 241, 10)],
                  R=[(f, 0.0, 2 * math.pi * f / L1 if f < L1 else 0.0, 0.0) for f in range(0, 241, 20)])
    L2 = 120.0
    bob = dict(joint=1, length=L2, S=[], R=[],
               T=[(f, 0.0, 30 - 30 * math.cos(2 * math.pi * f / L2), 0.0) for f in range(0, 121, 10)])
    md = dat.md00(d)
    names, anims, pairs = list(md[0]), list(md[1]), list(md[2])
    bl = blobs(d)
    free = [i for i in range(len(pairs)) if pairs[i][0] < 0 and pairs[i][1] < 0 and 20 <= i < 40]
    slots = []
    for k, (tr, nm) in enumerate(((circle, 'pd_move_a'), (bob, 'pd_move_b'))):
        s = free[k]
        names[s], anims[s], pairs[s] = nm + '.alm', nm + '.ala', (roots[k], len(bl))
        bl.append(motion.write_run([tr]))
        slots.append(s)
    d = dat.set_md00(d, names, anims, pairs)
    d = put_blobs(d, bl)
    cols = stm.COLS
    rows = (len(labels) + 1 + cols - 1) // cols
    x0, z_far = -cols * stm.PAD / 2, rows * stm.PAD / 2
    entries = []
    for k, s in enumerate(slots):
        pos = (x0 + (k + 0.5) * stm.PAD, Y, z_far - 0.5 * stm.PAD)
        entries.append(effects_build.record(13, 0, 0xFF, 0, pos, (0, 0, 0), (1, 1, 1), [s], []))
    d = effects_build.set_effects(d, entries)
    # objects: joint 0 (the whole object) circles, as the container's own animation moves its joint 0
    run = motion.write_run([dict(circle, joint=0)])
    specs = [((2, 6), (run, None, None)), ((2, 6), (None, run, None)), ((2, 26), (run, None, None)),
             ((2, 6), (run, run, None))]
    objects, placements = [], []
    for k, ((cat, typ), anims) in enumerate(specs):
        root = roots[2 + k]
        objects.append(dict(name='pd_move_obj_%d' % (k + 3), roots=(root, root, None),
                            collisions=[obj_cols[k], obj_cols[k], None], anims=list(anims)))
        i = 2 + k
        cc, rr = i % cols, i // cols
        placements.append(dict(object=k, category=cat, type=typ,
                               pos=(x0 + (cc + 0.5) * stm.PAD, Y, z_far - (rr + 0.5) * stm.PAD), rot=(0, 0, 0)))
    d = objects_build.add_objects(d, objects, placements)
    d = dtm.brighten(d)
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, a.map + '.dat'), 'wb').write(d)
    open(os.path.join(a.out_dir, a.map + '.alr'), 'wb').write(new_alr)
    print('slots', slots, 'roots', roots[:2])


if __name__ == '__main__':
    main()
