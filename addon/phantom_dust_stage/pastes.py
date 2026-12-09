"""Add at 3D cursor > Game Destructibles: paste a breakable object from the game's own maps (its model, colliders,
broken pieces, debris and behaviour, as Import Game Original makes it) at the 3D cursor. The first paste makes a
collection named after the object (marked pd_paste_item) under Objects; later pastes of the same object add
placements (linked duplicates) to that collection."""
import bpy


# Generated from the game's own maps (2026-12-09): every object definition that breaks (a broken or debris
# model, or a breakable class), by its name in the map's .dat. maps: the game originals that hold it, the first
# one is where it is pasted from (the next ones if that map has been replaced by a mod). class: (table, class).
DESTRUCTIBLES = [
    ('st01_kaidan01', ('st01',), (2, 65)),
    ('st01_kaidan02', ('st01',), (2, 65)),
    ('st01_kaidan03', ('st01',), (2, 65)),
    ('st01_kabe01', ('st01',), (2, 68)),
    ('st01_kabe02', ('st01',), (2, 68)),
    ('st01_kabe03', ('st01',), (2, 68)),
    ('st01_kabe04', ('st01',), (2, 68)),
    ('st01_wall01', ('st01',), (2, 66)),
    ('st01_wall02', ('st01',), (2, 66)),
    ('st01_wall03', ('st01',), (2, 66)),
    ('st01_wall04', ('st01',), (2, 66)),
    ('st01_wall05', ('st01',), (2, 66)),
    ('st01_wall06', ('st01',), (2, 66)),
    ('st01_wall07', ('st01',), (2, 66)),
    ('st01_wall08', ('st01',), (2, 66)),
    ('st01_wall09', ('st01',), (2, 66)),
    ('st01_wall10', ('st01',), (2, 66)),
    ('st01_wall11', ('st01',), (2, 66)),
    ('st01_wall12', ('st01',), (2, 66)),
    ('st01_wall13', ('st01',), (2, 66)),
    ('st01_wall14', ('st01',), (2, 66)),
    ('st01_kaidanL01', ('st01',), (2, 71)),
    ('st01_wallL02', ('st01',), (2, 70)),
    ('st01_wallL01', ('st01',), (2, 69)),
    ('st01_kabeL01', ('st01',), (2, 72)),
    ('st01_gareki01', ('st01',), (2, 74)),
    ('st01_gareki02', ('st01',), (2, 74)),
    ('st01_gareki03', ('st01',), (2, 74)),
    ('st02_ironRoadI', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadH', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadG', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadF', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadE', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadD', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadC', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadB', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_ironRoadA', ('st02', 'st12', 'st22'), (2, 26)),
    ('st02_kabeA_a', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_kabeB_a', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_kabeB_b', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_kabeC', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_kabeD', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_kabeF', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_gaitouC', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_gaitouB', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_gaitouA', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_tesuriB_a', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriB_b', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriB_c', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriB_d', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriB_e', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02carAA', ('st02', 'st12', 'st22'), (1, 15)),
    ('st02_broke_gate', ('st02', 'st12', 'st22'), (2, 3)),
    ('st02_barikedo', ('st02', 'st12', 'st22'), (2, 2)),
    ('st02_cone', ('st02', 'st12', 'st22'), (2, 2)),
    ('st02_hyoshiki_A', ('st02', 'st12', 'st22'), (2, 2)),
    ('st02_tesuriA_b', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriA_c', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriA_d', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriA_e', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_tesuriA_f', ('st02', 'st12', 'st22'), (2, 1)),
    ('st02_kabeE', ('st02', 'st12', 'st22'), (2, 1)),
    ('st03_bridgeA', ('st03', 'st13', 'st23'), (2, 23)),
    ('st03_bridgeB', ('st03', 'st13', 'st23'), (2, 23)),
    ('st03_bridgeC', ('st03', 'st13', 'st23'), (2, 23)),
    ('st03_bridgeE', ('st03', 'st13', 'st23'), (2, 28)),
    ('st03_chairA', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_tableA', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_kanbanA', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_kanbanB', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_kanbanC', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_benchA', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_gomiA', ('st03', 'st13', 'st23'), (2, 1)),
    ('st03_poleA', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_poleB', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_giftA', ('st03', 'st13', 'st23'), (2, 1)),
    ('st03_giftB', ('st03', 'st13', 'st23'), (2, 1)),
    ('st03_tesuriA', ('st03', 'st13', 'st23'), (2, 8)),
    ('st03_tesuriB', ('st03', 'st13', 'st23'), (2, 8)),
    ('st03_tesuriC', ('st03', 'st13', 'st23'), (2, 8)),
    ('st03_tesuriD', ('st03', 'st13', 'st23'), (2, 8)),
    ('st03_tesuriE', ('st03', 'st13', 'st23'), (2, 8)),
    ('st03_tesuriF', ('st03', 'st13', 'st23'), (2, 8)),
    ('st03_glasstesuriA', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_glasstesuriB', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_glasstesuriC', ('st03', 'st13', 'st23'), (2, 3)),
    ('st03_glasstesuriX', ('st03', 'st13', 'st23'), (2, 1)),
    ('st03_bridgeX', ('st03', 'st13', 'st23'), (2, 4)),
    ('st03_bridgeY', ('st03', 'st13', 'st23'), (2, 4)),
    ('st04_bordA', ('st04', 'st14'), (2, 3)),
    ('st04_nagaisuA', ('st04', 'st14'), (2, 1)),
    ('st04_rockerB', ('st04', 'st14'), (2, 3)),
    ('st04_rockerC', ('st04', 'st14'), (2, 3)),
    ('st04_danballA', ('st04', 'st14'), (2, 1)),
    ('st04_danballB', ('st04', 'st14'), (2, 1)),
    ('st04_haizaraA', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaunterA', ('st04', 'st14'), (2, 3)),
    ('st04_rockerA', ('st04', 'st14'), (2, 1)),
    ('st04_deskA', ('st04', 'st14'), (2, 3)),
    ('st04_deskB', ('st04', 'st14'), (2, 3)),
    ('st04_chairA', ('st04', 'st14'), (2, 1)),
    ('st04_nagaisuB', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_yukaA', ('st04', 'st14'), (2, 23)),
    ('st04_yukaB', ('st04', 'st14'), (2, 23)),
    ('st04_yukaC', ('st04', 'st14'), (2, 23)),
    ('st04_yukaD', ('st04', 'st14'), (2, 23)),
    ('st04_yukaE', ('st04', 'st14'), (2, 23)),
    ('st04_yukaF', ('st04', 'st14'), (2, 23)),
    ('st04_yukaG', ('st04', 'st14'), (2, 23)),
    ('st04_hashiraA', ('st04', 'st14', 'st24'), (2, 48)),
    ('st04_hashiraB', ('st04', 'st14', 'st24'), (2, 48)),
    ('st04_hashiraC', ('st04', 'st14', 'st24'), (2, 48)),
    ('st04_hashiraD', ('st04', 'st14', 'st24'), (2, 48)),
    ('st04_hashiraE', ('st04', 'st14', 'st24'), (2, 48)),
    ('st04_kaidanA', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanB', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanC', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanD', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanF', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanE', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanG', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanH', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_fenceC', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_fenceE', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_fenceA', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_fenceB', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_fenceD', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_fenceF', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_roomhashiraA', ('st04', 'st14'), (2, 28)),
    ('st04_kaidanJ', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_kaidanI', ('st04', 'st14', 'st24'), (2, 1)),
    ('st04_roomhashiraB', ('st04', 'st14'), (2, 28)),
    ('st05_flykan', ('st05', 'st15', 'st25'), (2, 53)),
    ('st05_kanbanA1', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanA2', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanB', ('st05', 'st15', 'st25'), (2, 1)),
    ('st05_kanbanC', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanDA1', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanDA2', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanDB1', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanDB2', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanDB3', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanE', ('st05', 'st15', 'st25'), (2, 1)),
    ('st05_kanbanF', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanG', ('st05', 'st15', 'st25'), (2, 1)),
    ('st05_kanbanH', ('st05', 'st15', 'st25'), (2, 1)),
    ('st05_kanbanI', ('st05', 'st15', 'st25'), (2, 1)),
    ('st05_kanbanJ', ('st05', 'st15', 'st25'), (2, 1)),
    ('st05_kanbanK', ('st05', 'st15', 'st25'), (2, 3)),
    ('st05_kanbanL1', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanL2', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanL3', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanM1', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanM2', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanM3', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanN1', ('st05', 'st15', 'st25'), (2, 48)),
    ('st05_kanbanN2', ('st05', 'st15', 'st25'), (2, 48)),
    ('st06_bombeA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_contaA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_contaB', ('st06', 'st16', 'st26'), (2, 6)),
    ('st06_contaC', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_fanA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_fenceA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_fenceB', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_guardrailA', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_guardrailB', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_guardrailC', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_handrailA', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_handrailB', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_handrailC', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_handrailD', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_handrailE', ('st06', 'st16', 'st26'), (2, 1)),
    ('st06_macA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_oilcanA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_oilcanB', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_tankA', ('st06', 'st16', 'st26'), (2, 3)),
    ('st06_heri', ('st06', 'st16', 'st26'), (2, 3)),
    ('st08_briAa', ('st08',), (2, 58)),
    ('st08_sakaAa', ('st08',), (2, 58)),
    ('st08_sakaAb', ('st08',), (2, 58)),
    ('st08_nakaAa', ('st08',), (2, 58)),
    ('st08_nakaAb', ('st08',), (2, 58)),
    ('st08_nakaAc', ('st08',), (2, 58)),
    ('st08_paraAc', ('st08',), (2, 58)),
    ('st08_fukuAa', ('st08',), (2, 58)),
    ('st08_fukuAb', ('st08',), (2, 58)),
    ('st08_fukuAf', ('st08',), (2, 58)),
    ('st08_fukuAg', ('st08',), (2, 58)),
    ('st08_kabeAa', ('st08',), (2, 58)),
    ('st08_kabeAb', ('st08',), (2, 58)),
    ('st08_kabeAc', ('st08',), (2, 58)),
    ('st08_kabeAd', ('st08',), (2, 58)),
    ('st08_fukuBa', ('st08',), (2, 58)),
    ('st08_fukuBb', ('st08',), (2, 58)),
    ('st08_fukuBf', ('st08',), (2, 58)),
    ('st08_fukuBe', ('st08',), (2, 58)),
    ('st08_fukuBc', ('st08',), (2, 58)),
    ('st08_paraBa', ('st08',), (2, 58)),
    ('st08_kabeBb', ('st08',), (2, 58)),
    ('st08_kabeBa', ('st08',), (2, 58)),
    ('st08_sakaBb', ('st08',), (2, 58)),
    ('st08_nakaBa', ('st08',), (2, 58)),
    ('st08_sakaBa', ('st08',), (2, 58)),
    ('st08_nakaBc', ('st08',), (2, 58)),
    ('st08_briBa', ('st08',), (2, 58)),
    ('st08_yuka', ('st08',), (2, 58)),
    ('st08_sakuC', ('st08',), (2, 3)),
    ('st08_sakuB', ('st08',), (2, 3)),
    ('st08_sakuA', ('st08',), (2, 3)),
]


def _items():
    """The dropdown: grouped by the map that holds each object (headings), each item named without its stNN_ prefix
    and with its behaviour."""
    from . import convert as cv
    from ._lib import objects_build
    from .objects_import import PRESET_OF
    titles = dict(cv.GAME_ORIGINALS)
    out, last = [], None
    for name, maps, cls in DESTRUCTIBLES:
        if maps[0] != last:
            last = maps[0]
            out.append(('', titles.get(last, last), ''))
        preset = PRESET_OF.get(tuple(cls), 'GAME')
        what = objects_build.LABELS.get(preset, preset.title()) if preset != 'GAME' else 'Game Type %d-%d' % tuple(cls)
        short = name.split('_', 1)[1] if name.lower().startswith('st') and '_' in name else name
        out.append((name, '%s (%s)' % (short, what),
                    '%s from %s (also in: %s). Pasted at the 3D cursor into its own collection' %
                    (name, titles.get(maps[0], maps[0]), ', '.join(titles.get(m, m) for m in maps[1:]) or 'no other map')))
    return out


ITEMS = []      # filled on register (kept alive: Blender holds the strings)
BY_NAME = {name: (maps, cls) for name, maps, cls in DESTRUCTIBLES}


class PDSTAGE_OT_paste_destructible(bpy.types.Operator):
    """Paste the chosen destructible object from the game's own maps at the 3D cursor (model, colliders, broken
    pieces, debris and behaviour). The first paste makes a collection for it; later pastes add placements to it"""
    bl_idname = 'pdstage.paste_destructible'
    bl_label = 'Paste Destructible'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        import os
        from . import exporter, objects_import
        from . import scene_tools as st
        from . import convert as cv
        scene = context.scene
        name = scene.pd_paste_item
        if name not in BY_NAME:
            self.report({'ERROR'}, 'Choose an object first')
            return {'CANCELLED'}
        if context.object is not None and context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        for o in context.view_layer.objects:
            o.select_set(False)
        at = scene.cursor.location.copy()
        objs = st._role_collection(scene, 'OBJECTS', 'Objects')
        coll = next((c for c in [objs] + list(objs.children_recursive) if c.get('pd_paste_item') == name), None)
        main = None
        if coll is not None:
            main = next((o for o in coll.objects if o.get('pd_paste_item') == name and o.parent is None), None) \
                or next((o for o in coll.objects if o.parent is None and o.type == 'MESH'), None)
        if main is not None:                       # already pasted: one more placement of it (linked duplicate)
            ob = main.copy()
            if 'pd_paste_item' in ob:
                del ob['pd_paste_item']
            ob.location = at
            ob.rotation_euler = (0.0, 0.0, 0.0)
            coll.objects.link(ob)
            text = 'Added a placement of %s to its collection "%s"' % (name, coll.name)
        else:
            data = bpy.path.abspath(st._prefs_game_data(context))
            if not data:
                self.report({'ERROR'}, 'Set the game data folder in the add-on preferences first')
                return {'CANCELLED'}
            maps, _cls = BY_NAME[name]
            scale = getattr(scene, 'pd_scale', 0) or cv.DEFAULT_SCALE
            ob, tried = None, []
            for stage in maps:
                dat, alr = exporter.game_original_dat(data, stage), exporter.game_original_alr(data, stage)
                if not (os.path.isfile(dat) and os.path.isfile(alr)):
                    tried.append('%s: not found' % stage)
                    continue
                with open(dat, 'rb') as f:
                    b_dat = f.read()
                with open(alr, 'rb') as f:
                    b_alr = f.read()
                try:
                    ob = objects_import.import_objects(context, b_dat, b_alr, None, scale, stage,
                                                       paste={'name': name, 'at': at, 'root': objs, 'title': name})
                except Exception as e:
                    tried.append('%s: %s' % (stage, e))
                    ob = None
                    continue
                if ob is not None:
                    break
                tried.append('%s: not in that map (replaced by a mod?)' % stage)
            if ob is None:
                self.report({'ERROR'}, 'Could not paste %s (%s)' % (name, '; '.join(tried)))
                return {'CANCELLED'}
            text = 'Pasted %s from %s at the 3D cursor' % (name, stage)
        try:
            ob.select_set(True)
            context.view_layer.objects.active = ob
        except RuntimeError:
            pass
        self.report({'INFO'}, text)
        return {'FINISHED'}


def draw(layout, context):
    box = layout.box()
    box.label(text='Game Destructibles')
    row = box.row(align=True)
    row.prop(context.scene, 'pd_paste_item', text='')
    row.operator(PDSTAGE_OT_paste_destructible.bl_idname, text='Paste', icon='PASTEDOWN')


def register():
    ITEMS[:] = _items()
    bpy.types.Scene.pd_paste_item = bpy.props.EnumProperty(
        name='Destructible', items=ITEMS, default=DESTRUCTIBLES[0][0],
        description='Breakable objects used in the game\'s own maps: Paste puts the chosen one at the 3D cursor')
    bpy.utils.register_class(PDSTAGE_OT_paste_destructible)


def unregister():
    bpy.utils.unregister_class(PDSTAGE_OT_paste_destructible)
    del bpy.types.Scene.pd_paste_item
