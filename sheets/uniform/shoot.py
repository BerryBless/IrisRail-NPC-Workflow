"""Photograph the hero's original costume in its rest pose. No writes to the model."""
from pathlib import Path
import bpy, sys, numpy as np
from mathutils import Vector
from math import radians, sin, cos
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'refine/release/Iris_Hero.blend'))
s = bpy.context.scene
s.frame_set(1)
hero = bpy.data.objects['Hero']
hero.parent.data.pose_position='REST'
for ob in s.objects:
    if ob.type=='MESH' and ob != hero:
        ob.hide_render=True
if hero.data.shape_keys:
    hero.shape_key_clear()
bpy.context.view_layer.update()
xyz=np.empty(len(hero.data.vertices)*3,np.float32)
hero.data.vertices.foreach_get("co",xyz)
xyz=xyz.reshape(-1,3)
if '--probe' in sys.argv:
    print(hero.matrix_world)
    for a in np.arange(0,1.55,.05):
        pts=xyz[(xyz[:,2]>=a)&(xyz[:,2]<a+.05)]
        if len(pts):
            print(round(a,2), np.round(pts.min(0),3),np.round(pts.max(0),3), np.round(np.quantile(pts[:,0],[.05,.95]),3))
    print([(b.name,tuple(round(y,3) for y in b.head_local)) for b in hero.parent.data.bones if 'Hand' not in b.name and not b.name.startswith('Right')])
    print(s.camera,s.render.use_compositing, s.world, [(o.name, tuple(round(y,2) for y in o.location),o.data.energy) for o in s.objects if o.type=='LIGHT'])
    raise SystemExit()

s.cycles.device='CPU'
s.cycles.samples=6
s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=True
s.render.resolution_percentage=100
s.render.threads_mode='FIXED'
s.render.threads=5
s.render.image_settings.compression=25
cam=s.camera
cam.data.type='ORTHO'
cam.data.clip_start=.01
X,Y,Z=xyz.T
if '--legs-scan' in sys.argv:
    # Follow both stockings until their contour gives way to the skirt.
    for h in np.arange(.39,.92,.01):
        local=(Z>=h)&(Z<h+.01)
        r=np.hypot(X,Y+.056)
        tubes=(r<.137) & local
        if tubes.any():
            print('SECTION',round(h,3),int(tubes.sum()),np.round(xyz[tubes,:2].min(0),3),np.round(xyz[tubes,:2].max(0),3),np.round(np.quantile(r[local],[0,.03,.12,.4]),3))
        else:
            print('SKIRT',round(h,3))
    raise SystemExit()
group=hero.vertex_groups.new(name='Sheet | visible')
mod=hero.modifiers.new('Isolate uniform','MASK')
mod.vertex_group=group.name
mod.threshold=.5

def isolate(mask):
    group.remove(np.arange(len(X)).tolist())
    group.add(np.nonzero(mask)[0].tolist(),1.,'REPLACE')
    bpy.context.view_layer.update()

def expose(name, z, span, a=0, x=0., y=-.09, tilt=0., size=(1260,1260)):
    if selected and name not in selected:return
    focus=Vector((x,y,z))
    a,b=radians(a),radians(tilt)
    cam.location=focus+Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*4.
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    s.render.resolution_x,s.render.resolution_y=size
    s.render.filepath=str(HERE/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('PHOTO',name,flush=True)

selected=set(sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else set()
mod.show_render=False
for view,az in [('front',0),('back',180)]:
    expose('jacket_'+view,1.203,.490,az)
    expose('belt_'+view,1.071,.39,az,size=(1560,1110))
expose('shoulder',1.356,.223,-29,-.158,-.095,16)
expose('ribbon',1.354,.227,0,0,-.157)
expose('buttons',1.216,.214,0,0,-.160)
expose('buckle',1.104,.113,0,-.004,-.192)
expose('chain',1.07,.135,-24,-.059,-.171)
expose('pouch',1.072,.154,25,.091,-.164,7)
expose('embroidery',.546,.237,0,-.003,-.220)
expose('frill',.534,.255,22,.194,-.151)
expose('sleeve',1.268,.365,0,-.335,-.080,size=(1640,1100))
expose('crest',1.293,.190,180,0,.015)
expose('coattail',.974,.355,180,0,.055,size=(1536,1100))
expose('belt_side',1.067,.324,90,0,-.077,size=(1450,1100))
mod.show_render=True
isolate((Z<1.14) & ((Z>.555) | (abs(X)>.131) | (Y>.046) | (Y<-.159)) & (Z>.225))
for view,az in [('front',0),('side',90),('back',180)]:
    expose('skirt_'+view,.687,.888,az,0.,0.,size=(1200,1470))
isolate((abs(X)<.13)& (Y<.032) & (Z<.427))
fill_data=bpy.data.lights.new('Sheet | boot fill','AREA')
fill_data.shape='DISK'
fill_data.size=1.55
fill=bpy.data.objects.new('Sheet | boot fill',fill_data)
s.collection.objects.link(fill)
def softbox(position,power):
    fill.location=position
    fill.rotation_euler=(Vector((.006,-.092,.12))-fill.location).to_track_quat('-Z','Y').to_euler()
    fill_data.energy=power
for view,az in [('front',0),('side',90),('back',180)]:
    softbox((.47,1.33,.76),78 if az==180 else 0)
    expose('boots_'+view,.202,.434,az,.006,-.092,size=(1140,1520))
softbox((-.40,-.47,-1.12),115)
expose('soles',.020,.297,0,.006,-.090,-90)
fill.hide_render=True
if not selected or selected.intersection({'legs_front','legs_side','legs_back','boot_inner'}):
    # Trace the existing lower-leg surface above the boot opening. Stray folds
    # within the same bounding box belong to the skirt and must stay hidden.
    leg=(abs(X)<.13)&(Y<.032)&(Z<.425)
    bounds=leg | ((abs(X)<.134)&(Y>-.133)&(Y<.016)&(Z<.570)&(Z>=.425))
    bounds &= ~((X<-.080) & (Y<-.119) & (Z>.44))
    edges=np.empty(2*len(hero.data.edges),np.int32)
    hero.data.edges.foreach_get('vertices',edges)
    edges=edges.reshape(-1,2)
    edges=edges[bounds[edges].all(axis=1)&(Z[edges].max(axis=1)>.423)]
    for i in range(len(edges)):
        hit=edges[np.logical_xor(leg[edges[:,0]],leg[edges[:,1]])]
        if not len(hit):break
        leg[hit.ravel()]=True
    print('VISIBLE LEG Z',Z[leg].max(),flush=True)
    isolate(leg)
    for view,az in [('front',0),('side',90),('back',180)]:
        expose('legs_'+view,.262,.586,az,.006,-.091,size=(1140,1792))
    isolate(leg & (X>.006) & (Z<.428))
    expose('boot_inner',.202,.434,-90,.060,-.092,size=(1140,1520))
    isolate((abs(X)<.13)& (Y<.032) & (Z<.427))
expose('laces',.268,.245,0,.058,-.101,size=(1120,1520))
expose('heel',.080,.210,116,.049,-.055,8)
expose('toe',.064,.188,27,.053,-.122,21)
expose('boot_clasp',.346,.163,63,.067,-.056,7)
if not selected or selected.intersection({'brooch','brooch_side','wings','stud'}):
    me=hero.data
    mat=np.empty(len(me.polygons),np.int32)
    steps=np.empty_like(mat)
    vid=np.empty(len(me.loops),np.int32)
    me.polygons.foreach_get('material_index',mat)
    me.polygons.foreach_get('loop_total',steps)
    me.loops.foreach_get('vertex_index',vid)
    def bymat(names):
        idx=[i for i,m in enumerate(me.materials) if m.name in names]
        valid=np.zeros(len(X),bool)
        valid[vid[np.repeat(np.isin(mat,idx),steps)]]=True
        return valid
    jeweler=bymat(['Vermeil','Inlay','Apatite'])
    tailor=bymat([m.name for m in me.materials if m.name.startswith('Bell /')])
    rim=bymat(['Bell / Lemon gold']) & (abs(Y+.17335)<.0011) & (abs(Z-1.366)<.028) & (abs(X)<.024)
    isolate(jeweler | rim)
    expose('brooch',1.366,.071,0,0,-.168)
    expose('brooch_side',1.366,.071,51,0,-.168,10)
    isolate(tailor & (Y>-.048) & (abs(X)<.079) & (Z>1.239) & (Z<1.343) & ((Z>1.248) | (abs(X)<.012)))
    expose('wings',1.293,.172,180,0,.015)
    isolate(tailor & (abs(X-.049)<.011) & (abs(Z-1.144)<.011) & (Y<-.14))
    expose('stud',1.144,.026,0,.049,-.185)
if not selected or 'jacket_side' in selected:
    sys.path.insert(0,str(ROOT/'scripts'))
    from bind import point
    from mathutils import Matrix
    mod.show_render=False
    rig=hero.parent
    rig.data.pose_position='POSE'
    rig.animation_data_clear()
    for b in rig.pose.bones:
        b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    for label,d in [('Right',-1),('Left',1)]:
        for start,end in [('Arm','ForeArm'),('ForeArm','Hand'),('Hand','HandMiddle1')]:
            point(rig,label+start,label+end,(d,0,-.9))
    expose('jacket_side',1.203,.49,90)
