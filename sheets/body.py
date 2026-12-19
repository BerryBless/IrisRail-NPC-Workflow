"""Orthographic plates from the released Blender files, with unchanged geometry."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from math import radians,cos,sin
S=Path(__file__).resolve().parent
R=S.parent
sys.path[:0]=[str(R/'lod/scripts'),str(R/'scripts')]
from photo import configure,wire
import studio
out=S/'body';out.mkdir(exist_ok=True)
studio.SH=out
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['hero','npc']
for version in args:
    hero=version=='hero'
    bpy.ops.wm.open_mainfile(filepath=str(R/('refine/release/Iris_Hero.blend' if hero else 'lod/release/Iris_NPC.blend')))
    sc=configure()
    sc.frame_set(1)
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    for ob in sc.objects:
        if ob.type=='MESH':
            if 'lamp' in ob.name.lower(): ob.hide_render=True
            if ob.data.shape_keys:
                ob.data.shape_keys.animation_data_clear()
                for k in ob.data.shape_keys.key_blocks[1:]:k.value=0.0
    bpy.context.view_layer.update()
    bones=rig.pose.bones
    for side in ['Left','Right']:
        b=bones[side+'Arm']
        drift=bones[side+'Hand'].head-b.head
        from math import atan2,degrees
        a=degrees(atan2(-drift.z,abs(drift.x)))
        print('ANGLE',a,flush=True)
        if a<22 or a>49:
            from bind import point
            d=Vector((1 if side=='Left' else -1,0,-.90))
            point(rig,side+'Arm',side+'ForeArm',d)
            point(rig,side+'ForeArm',side+'Hand',d)
            point(rig,side+'Hand',side+'HandMiddle1',d)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    pts=[]
    for ob in sc.objects:
        if ob.type=='MESH' and not ob.hide_render:
            e=ob.evaluated_get(dg)
            p=studio.coords(e);m=np.array(e.matrix_world);pts.append(p@m[:3,:3].T+m[:3,3])
    p=np.concatenate(pts)
    ext=[p.min(0).tolist(),p.max(0).tolist()]
    print('BOUNDS',ext,'MODE',sc.cycles.device,flush=True)
    meta=dict(bounds=ext,bones={b.name:[list(rig.matrix_world@b.head),list(rig.matrix_world@b.tail)] for b in rig.pose.bones})
    (out/(version+'.json')).write_text(json.dumps(meta,indent=1),encoding='utf8')
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.cycles.samples=12;sc.cycles.max_bounces=3
    def snap(tag,a,w=1960,h=2600,span=1.83,z=.86,tilt=0):
        studio.shot(version+'_'+tag,a,z,span,w,h,tilt=tilt)
    if 'preview' in args:
        sc.cycles.samples=3;snap('prev',0,860,960);break
    snap('front',0);snap('right',-90,1070);snap('back',180)
    snap('left',90,1070);snap('top',0,2400,1050,1.63,.86,89.9999)
    snap('three',36,1960);snap('rear',143,1960)
    m=wire()
    for ob in sc.objects:
        if ob.type=='MESH':
            for i in range(len(ob.data.materials)):ob.data.materials[i]=m
    sc.cycles.samples=5;sc.cycles.use_denoising=False
    snap('mesh',0);snap('mesh_face',6,1500,1600,.515,1.476);snap('mesh_hem',30,1500,1600,.77,.79)
