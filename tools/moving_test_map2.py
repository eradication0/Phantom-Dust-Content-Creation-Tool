"""Moving objects with collision, round 2: the Refinery's container copied as it is (model, animation, collision),
and a crate on the object classes that move by an animation or a path (category 1 types 1, 2, 12, 13).

    python tools/moving_test_map2.py MAPDIR OUT_DIR [--map st03] [--floor 20]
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
from pdstage import alr, alr_build, dat, motion, objects_build  # noqa: E402


def copy_model(ha, root, new_textures):
    h = alr.header(ha)
    meshes = alr.meshes(ha, h['roots'][root])
    texs = alr.textures(ha)
    tex_new, out = {}, []
    for m in meshes:
        r = alr_build.raw_mesh(ha, m, h['resource_offset'], apply_node=False)
        over = {}
        for k, t in enumerate(m['materials'][m['material']]['textures']):
            if t is None or t >= len(texs) or texs[t]['cubemap'] or texs[t]['npot']:
                continue
            if t not in tex_new:
                tx = texs[t]
                start = h['resource_offset'] + tx['offset']
                tex_new[t] = len(new_textures)
                new_textures.append(dict(name=tx['name'] or 'pd_cp', width=tx['width'], height=tx['height'],
                                         levels=[bytes(ha[start:start + tx['size']])], mips=tx['mips'],
                                         format=tx['raw_format']))
            over[k] = ('new', tex_new[t])
        r['raw']['tex_override'] = over
        out.append(r)
    nodes = [dict(t=n['t'], rot=n['rot'], scale=n['scale'], flags=n['flags'], parent=n['parent'], values=n['values'],
                  marker=n['marker']) for n in meshes[0]['nodes']]
    return dict(meshes=out, nodes=nodes)


def coll(b, off):
    if off == dat.NONE:
        return None
    recs, vl = dat.collision(b, base=off)
    out = []
    for r in recs:
        if r.kind != dat.KIND_MESH or r.vlist is None or r.vlist >= len(vl):
            continue
        vs = vl[r.vlist].verts
        for a, bb, c, _x, _n in r.tris:
            out.append((vs[a], vs[bb], vs[c], r.type))
    return out or None


def main():
    from platform_test_map import box
    ap = argparse.ArgumentParser()
    ap.add_argument('mapdir')
    ap.add_argument('out_dir')
    ap.add_argument('--map', default='st03')
    ap.add_argument('--floor', type=float, default=20.0)
    a = ap.parse_args()
    Y = a.floor
    M = lambda n: open(os.path.join(a.mapdir, n), 'rb').read()  # noqa: E731
    labels = ['1 container', '2 2-6 always', '3 2-6 hit', '4 1-12 always', '5 1-12 hit', '6 1-13 always',
              '7 1-1 always', '8 1-2 always']
    stm.label_atlas = label_atlas_for(labels)
    stm.PAD = 300.0
    d, m, _s, _p = stm.build(os.path.join(a.mapdir, 'st13.dat'), os.path.join(a.mapdir, 'st13.alr'),
                             [0x08] * len(labels), start_strip=True, floor_y=Y)
    textures = [dict(name='pd_mv_crate', width=512, height=512, levels=dtm.number_atlas())]
    # the Refinery container (st06_contaB_): its models, animation (broken state) and collisions as they are
    d6, a6 = M('st06.dat'), M('st06.alr')
    names, table, places = objects_build.read_objects(d6)
    k = next(i for i, n in enumerate(names) if n.startswith('st06_contaB'))
    e = table[k]
    models = [copy_model(a6, e[0], textures), copy_model(a6, e[1], textures)]
    run_len = motion.read_run(d6, e[4])
    cont = dict(anims=[None, motion.write_run(run_len), None], collisions=[coll(d6, e[6]), coll(d6, e[7]), None],
                collision_joints=[None, 0, None])                # as the game's: the broken collision follows joint 0
    # crates
    mat = dict(diffuse=('new', 0), normal=None, reflection=None, specular=(0, 0, 0, 0))
    crate_cols = []
    for num in range(2, len(labels) + 1):
        mesh, col = box((-20.0, 0.0, -20.0), (20.0, 40.0, 20.0), mat)
        G = dtm.GRID
        c, r = (num - 1) % G, (num - 1) // G
        mesh['verts'] = [(p, n, ((c + uv[0]) / G, (r + uv[1]) / G), cl) for p, n, uv, cl in mesh['verts']]
        models.append(dict(meshes=[mesh], nodes=[dict(flags=0x0004, values=(0, 0, 0, 0))]))
        crate_cols.append(col)
    new_alr, stats = alr_build.rebuild(m, add_models=models, textures=textures)
    roots = stats['added_roots']
    L = 240.0
    circle = dict(joint=0, length=L, S=[],
                  T=[(f, 80 * math.cos(2 * math.pi * f / L) - 80, 0.0, 80 * math.sin(2 * math.pi * f / L))
                     for f in range(0, 241, 10)],
                  R=[(f, 0.0, 2 * math.pi * f / L if f < L else 0.0, 0.0) for f in range(0, 241, 20)])
    run = motion.write_run([circle])
    specs = [((2, 6), (run, run, None)), ((2, 6), (None, run, None)), ((1, 12), (run, run, None)), ((1, 12), (None, run, None)),
             ((1, 13), (run, run, None)), ((1, 1), (run, run, None)), ((1, 2), (run, run, None))]
    objects = [dict(name='pd_cont_copy', roots=(roots[0], roots[1], None), **cont)]
    cats = [(2, 6)]
    for i, ((cat, typ), anims) in enumerate(specs):
        r = roots[2 + i]
        objects.append(dict(name='pd_mv2_%d' % (i + 2), roots=(r, r, None), collisions=[crate_cols[i], crate_cols[i], None],
                            anims=list(anims) if anims else None,
                            collision_joints=[0 if anims and anims[k] else None for k in range(3)]))
        cats.append((cat, typ))
    cols = stm.COLS
    rows = (len(labels) + 1 + cols - 1) // cols
    P = 300.0
    x0, z_far = -cols * P / 2, rows * P / 2
    placements = []
    for i, (cat, typ) in enumerate(cats):
        cc, rr = i % cols, i // cols
        placements.append(dict(object=i, category=cat, type=typ,
                               pos=(x0 + (cc + 0.5) * P, Y, z_far - (rr + 0.5) * P), rot=(0, 0, 0)))
    d = objects_build.add_objects(d, objects, placements)
    d = dtm.brighten(d)
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, a.map + '.dat'), 'wb').write(d)
    open(os.path.join(a.out_dir, a.map + '.alr'), 'wb').write(new_alr)


if __name__ == '__main__':
    main()
