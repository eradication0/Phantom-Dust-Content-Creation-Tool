"""Keyframed moving objects with Phantom Dust: Rebirth's MovingObjects patch (pdnet gamepatches, 2026-11-30):
2-60 Always Animate (broken by the game on its first update) and 2-61 Break to Animate (the container class), each
written as the add-on writes them (objects_export._moving_type): Intact = Broken model, the Broken state's
collision bound to joint 0, joint 0's animation thinned (motion.thin_keys) and looped (motion.looped).

    python tools/moving_test_map5.py MAPDIR OUT_DIR [--map st03] [--floor 20]

Pads: 1 Always Animate platform (circle + turn, 240 frames), 2 Break to Animate platform (same, starts when hit),
3 Always Animate lift (up 60 and back, 300 frames).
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


def track(fn, length, step=2):
    """Joint 0's track from fn(frame) -> (x, y, z, ry), sampled every `step` frames, thinned, looped."""
    t = dict(joint=0, length=float(length), T=[], R=[], S=[])
    for f in list(range(0, length, step)) + [length]:
        x, y, z, ry = fn(f)
        t['T'].append((float(f), x, y, z))
        t['R'].append((f, 0.0, math.atan2(math.sin(ry), math.cos(ry)), 0.0))
    return motion.looped(motion.thin_keys(t), length)


def main():
    from platform_test_map import box
    ap = argparse.ArgumentParser()
    ap.add_argument('mapdir')
    ap.add_argument('out_dir')
    ap.add_argument('--map', default='st03')
    ap.add_argument('--floor', type=float, default=20.0)
    a = ap.parse_args()
    Y = a.floor
    labels = ['1 always animate', '2 break to animate', '3 always animate lift']
    stm.label_atlas = label_atlas_for(labels)
    stm.PAD = 300.0
    d, m, _s, _p = stm.build(os.path.join(a.mapdir, 'st13.dat'), os.path.join(a.mapdir, 'st13.alr'),
                             [0x08] * len(labels), start_strip=True, floor_y=Y)
    textures = [dict(name='pd_mv_crate', width=512, height=512, levels=dtm.number_atlas())]
    mat = dict(diffuse=('new', 0), normal=None, reflection=None, specular=(0, 0, 0, 0))
    models, cols_ = [], []
    for num in range(1, len(labels) + 1):
        mesh, col = box((-20.0, 0.0, -20.0), (20.0, 5.0, 20.0), mat)
        G = dtm.GRID
        c, r = (num - 1) % G, (num - 1) // G
        mesh['verts'] = [(p, n, ((c + uv[0]) / G, (r + uv[1]) / G), cl) for p, n, uv, cl in mesh['verts']]
        for _state in range(2):                    # Intact and Broken: the same model, written twice (as the add-on)
            models.append(dict(meshes=[dict(mesh)], nodes=[dict(flags=0x0004, values=(0, 0, 0, 0))]))
        cols_.append(col)
    new_alr, stats = alr_build.rebuild(m, add_models=models, textures=textures)
    roots = stats['added_roots']
    L = 240
    circle = track(lambda f: (30 * math.sin(2 * math.pi * f / L), 0.0, 30 - 30 * math.cos(2 * math.pi * f / L),
                              -2 * math.pi * f / L), L)
    lift = track(lambda f: (0.0, 60 * (1 - math.cos(2 * math.pi * f / 300)) / 2, 0.0, 0.0), 300)
    specs = [((2, 60), circle), ((2, 61), circle), ((2, 60), lift)]
    objects, placements = [], []
    cols = stm.COLS
    rows = (len(labels) + 1 + cols - 1) // cols
    P = stm.PAD
    x0, z_far = -cols * P / 2, rows * P / 2
    for i, ((cat, typ), tr) in enumerate(specs):
        run = motion.write_run([tr])
        print('pad', i + 1, '%d-%d' % (cat, typ), 'keys T %d R %d, %d bytes' % (len(tr['T']), len(tr['R']), len(run)))
        objects.append(dict(name='pd_mv5_%d' % (i + 1), roots=(roots[2 * i], roots[2 * i + 1], None),
                            collisions=[cols_[i], cols_[i], None], collision_joints=[None, 0, None],
                            anims=[None, run, None]))
        c, r = i % cols, i // cols
        placements.append(dict(object=i, category=cat, type=typ,
                               pos=(x0 + (c + 0.5) * P, Y, z_far - (r + 0.5) * P), rot=(0, 0, 0)))
    d = objects_build.add_objects(d, objects, placements)
    d = dtm.brighten(d)
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, a.map + '.dat'), 'wb').write(d)
    open(os.path.join(a.out_dir, a.map + '.alr'), 'wb').write(new_alr)


if __name__ == '__main__':
    main()
