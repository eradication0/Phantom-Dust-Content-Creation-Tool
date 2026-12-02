"""Moving objects round 3: the container class (2-6, the game's only animated object with moving collision) plays
its animation once hit and holds the last frame (0x1401eb6e0 clamps the time to the length). Loops are baked: the
cycle repeated until the rotation keys' u16 frame numbers run out (65535 frames, 18 minutes at 60 fps).

    python tools/moving_test_map3.py MAPDIR OUT_DIR [--map st03] [--floor 20]
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'addon', 'phantom_dust_stage'))
import surface_test_map as stm  # noqa: E402
import debris_test_map as dtm  # noqa: E402
from effect_test_map import label_atlas_for  # noqa: E402
from pdstage import alr_build, motion, objects_build  # noqa: E402

MAX_FRAME = 65535


def looped(track, cycle):
    """The track repeated (cycle frames each) up to MAX_FRAME."""
    n = int(MAX_FRAME // cycle)
    out = dict(track, length=float(n * cycle), T=[], R=[], S=[])
    for ch in ('T', 'R', 'S'):
        for k in range(n):
            for key in track[ch]:
                f = key[0] + k * cycle
                if key[0] >= cycle and k < n - 1:
                    continue                      # the cycle's end key is the next cycle's start
                if f <= MAX_FRAME:
                    out[ch].append((f,) + tuple(key[1:]))
    return out


def main():
    from platform_test_map import box
    ap = argparse.ArgumentParser()
    ap.add_argument('mapdir')
    ap.add_argument('out_dir')
    ap.add_argument('--map', default='st03')
    ap.add_argument('--floor', type=float, default=20.0)
    a = ap.parse_args()
    Y = a.floor
    labels = ['1 falling 2-57 above', '2 falling 2-58 above', '3 2-57 inside', '4 touch flag']
    stm.label_atlas = label_atlas_for(labels)
    stm.PAD = 300.0
    d, m, _s, _p = stm.build(os.path.join(a.mapdir, 'st13.dat'), os.path.join(a.mapdir, 'st13.alr'),
                             [0x08] * len(labels), start_strip=True, floor_y=Y)
    textures = [dict(name='pd_mv_crate', width=512, height=512, levels=dtm.number_atlas())]
    mat = dict(diffuse=('new', 0), normal=None, reflection=None, specular=(0, 0, 0, 0))
    models, cols_ = [], []
    for num in list(range(1, len(labels) + 1)) + [9]:
        mesh, col = box((-20.0, 0.0, -20.0), (20.0, 40.0, 20.0), mat)
        G = dtm.GRID
        c, r = (num - 1) % G, (num - 1) // G
        mesh['verts'] = [(p, n, ((c + uv[0]) / G, (r + uv[1]) / G), cl) for p, n, uv, cl in mesh['verts']]
        models.append(dict(meshes=[mesh], nodes=[dict(flags=0x0004, values=(0, 0, 0, 1 if num == 4 else 0))]))
        cols_.append(col)
    new_alr, stats = alr_build.rebuild(m, add_models=models, textures=textures)
    roots = stats['added_roots']
    L = 240
    circle = dict(joint=0, length=float(L), S=[],
                  T=[(float(f), 80 * math.cos(2 * math.pi * f / L) - 80, 0.0, 80 * math.sin(2 * math.pi * f / L))
                     for f in range(0, L + 1, 10)],
                  R=[(float(f), 0.0, 2 * math.pi * f / L if f < L else 0.0, 0.0) for f in range(0, L + 1, 20)])
    loop = motion.write_run([looped(circle, L)])
    once = motion.write_run([circle])
    specs = [((2, 6), (k, k), (k, k), (None, loop)) for k in range(4)]
    objects, placements = [], []
    cols = stm.COLS
    rows = (len(labels) + 1 + cols - 1) // cols
    P = stm.PAD
    x0, z_far = -cols * P / 2, rows * P / 2
    for i, ((cat, typ), rr, cc, an) in enumerate(specs):
        objects.append(dict(name='pd_mv3_%d' % (i + 1),
                            roots=tuple(None if x is None else roots[x] for x in rr) + (None,),
                            collisions=[None if x is None else cols_[x] for x in cc] + [None],
                            collision_joints=[None, 0, None], anims=list(an) + [None]))
        c, r = i % cols, i // cols
        placements.append(dict(object=i, category=cat, type=typ,
                               pos=(x0 + (c + 0.5) * P, Y, z_far - (r + 0.5) * P), rot=(0, 0, 0)))
    # the starters: a small crate of type 2-57 / 2-58 (falls by itself at map start) above or inside
    k_st = len(objects)
    objects.append(dict(name='pd_mv3_starter', roots=(roots[4], roots[4], None), collisions=[cols_[4], None, None]))
    for i, (typ, dy) in enumerate(((57, 120.0), (58, 120.0), (57, 10.0))):
        x, y, z = placements[i]['pos']
        placements.append(dict(object=k_st, category=2, type=typ, pos=(x, y + dy, z), rot=(0, 0, 0)))
    objects[3]['touch'] = True
    d = objects_build.add_objects(d, objects, placements)
    d = dtm.brighten(d)
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, a.map + '.dat'), 'wb').write(d)
    open(os.path.join(a.out_dir, a.map + '.alr'), 'wb').write(new_alr)
    print('loop run bytes', len(loop))


if __name__ == '__main__':
    main()
