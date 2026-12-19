"""Orthographic plates from the original Hero, in bind pose and at frame 42."""
from pathlib import Path
import bpy, sys, math
from mathutils import Vector, Matrix
import numpy as np
D = Path(__file__).resolve().parent
R = D.parents[1]
sys.path.insert(0, str(R/'refine/scripts'))
import gloves
from gloves import X, Y, Z
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
quick='draft' in args
only=set(args)-{'draft'}
out=D/'draft' if quick else D
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(R/'refine/release/Iris_Hero.blend'))
s=bpy.context.scene
s.render.engine='CYCLES'
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='8'
s.render.resolution_percentage=25 if quick else 100
s.render.use_persistent_data=True
s.cycles.device='CPU'
s.cycles.samples=2 if quick else 10
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_min_samples=2 if quick else 4
s.render.threads_mode='FIXED'
s.render.threads=5
s.view_settings.exposure=-.36
s.frame_set(42)
body=bpy.data.objects['Hero']
rig=body.parent
lamp=bpy.data.objects['Bell | Signal lamp']
cam=s.camera
cam.data.type='ORTHO'
cam.data.clip_start=.01
lights=[o for o in s.objects if o.type=='LIGHT']
for l in lights:
    l.hide_render=True
panels=[]
for a,b,c,energy,width,col in [
    (-1.4,1.8,1.9,155,2.45,(1,.86,.75)),
    (1.6,.35,1.6,66,2.3,(.79,.91,1.0)),
    (1.3,1.45,-1.65,185,1.8,(.76,.92,1.0)),
    (-1,-1,-.65,42,1.8,(1,.72,.48))]:
    light=bpy.data.lights.new('Softbox','AREA')
    light.shape='DISK'
    light.size=width;light.energy=energy;light.color=col
    ob=bpy.data.objects.new(light.name,light)
    s.collection.objects.link(ob)
    panels.append((ob,Vector((a,b,c))))
def snap(tag,center,facing,up,span,w=1260,h=1560):
    if only and tag not in only:return
    outward=facing.normalized()
    side=up.cross(outward).normalized()
    up=outward.cross(side).normalized()
    axes=Matrix((side,up,outward)).transposed()
    for ob,p in panels:
        ob.location=center+axes@p
        ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
    cam.matrix_world=Matrix.Translation(center+outward*2)@axes.to_4x4()
    cam.data.ortho_scale=span*.001
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(out/(tag+'.png'))
    bpy.ops.render.render(write_still=True)
    print('PLATE',tag,flush=True)
def array(seq,key,dtype=np.int32,width=1):
    v=np.empty((len(seq),width),dtype=dtype)
    seq.foreach_get(key,v.ravel())
    return v if width!=1 else v.ravel()
# Select only the actual cuff and glove faces by material and bind-space location.
ref=body.data
pos=array(ref.vertices,'co',np.float32,3)
ids=array(ref.polygons,'material_index')
starts=array(ref.polygons,'loop_start')
corners=array(ref.loops,'vertex_index')
slots=[m.name for m in ref.materials]
glove_mats=['Bell / '+m[0] for m in gloves.MATS.values()]
material_mask=np.isin(ids,[slots.index(m) for m in glove_mats])
def isolate(side,posed=False):
    origin,axes,_=gloves._frame(rig,side)
    local=(pos-np.array(origin))@np.array(axes)
    cut=(local[:,0]>-.085)&(local[:,0]<.185)&(abs(local[:,1])<.09)&(abs(local[:,2])<.09)
    selected=np.where(material_mask&cut[corners[starts]])[0]
    ends=np.r_[starts[1:],len(corners)]
    loops=[corners[starts[i]:ends[i]] for i in selected]
    unique=np.unique(np.concatenate(loops))
    remap=np.empty(len(pos),dtype=np.int32);remap[unique]=np.arange(len(unique))
    source=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data if posed else ref
    co=array(source.vertices,'co',np.float32,3)
    mesh=bpy.data.meshes.new(side+' study')
    mesh.from_pydata(co[unique].tolist(),[],[remap[face].tolist() for face in loops])
    for m in ref.materials:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',ids[selected])
    mesh.polygons.foreach_set('use_smooth',np.ones(len(selected),dtype=np.bool_))
    mesh.update()
    ob=bpy.data.objects.new(mesh.name,mesh)
    s.collection.objects.link(ob)
    ob.matrix_world=body.matrix_world.copy()
    print('PART',side,posed,len(selected),local[unique].min(0),local[unique].max(0),flush=True)
    return ob
for o in s.objects:
    if o.type=='MESH':o.hide_render=True
rig.data.pose_position='REST'
bpy.context.view_layer.update()
if not only or any(n.startswith('sleeve_') for n in only):
    body.hide_render=False
    for side in ('Left','Right'):
        k=side[0]
        wrist,basis,_=gloves._frame(rig,side)
        upper=rig.data.bones[side+'Arm'].head_local
        elbow=rig.data.bones[side+'ForeArm'].head_local
        tip=wrist+basis@X*.165
        print('ARM',side,upper[:],elbow[:],wrist[:],tip[:])
        axis=upper-tip
        target=tip+.415*axis
        for ms,dir in [('front',-Y),('back',Y)]:
            snap('sleeve_'+k+'_'+ms,target,dir,axis,axis.length*965,1120,1900)
    body.hide_render=True
for side in ('Left','Right'):
    k=side[0]
    ob=isolate(side)
    o,basis,_=gloves._frame(rig,side)
    a,b,c=(basis@axis for axis in (X,Y,Z))
    def hand(name,xyz,direction,up,span,w=1260,h=1560):
        snap(name,o+basis@Vector(xyz)*.001,direction,up,span,w,h)
    for suffix,direction in [('back',c),('palm',-c)]:
        hand('glove_'+k+'_'+suffix,(61,-6,0),direction,-a,234)
    if k=='L':
        hand('glove_side',(62,0,-5),-b+.23*c,-a,234)
        hand('glove_stitch',(54,0,11),c-.22*b,-a,86,1360,1360)
        hand('cuff',(-8,0,0),c-.55*b+.23*a,-a,118,1420,1220)
        hand('button',(11.6,-14.9,17.9),c*.819-b*.574,-a,38,1300,1300)
        hand('fingers',(123,0,0),c-.16*b+.4*a,-a,108,1360,1360)
    ob.hide_render=True
lamp.hide_render=False
origin=rig.data.bones['Signal'].head_local-Z*.113
def signal(tag,xyz,face,up,span,w=1260,h=1560):
    snap('lamp_'+tag,origin+Vector(xyz)*.001,face,up,span,w,h)
for tag,direction in [('front',-Y),('side',X),('back',Y),('angle',X*.65-Y+.30*Z),('reverse',Y-.64*X+.28*Z),('left',-X)]:
    signal(tag,(0,0,0),direction,Z,274)
signal('top',(0,-4,0),Z,Y,161,1360,1360)
signal('bottom',(0,-4,0),-Z,-Y,161,1360,1360)
signal('lens',(0,-47,-44),-Y+.15*X+.05*Z,Z,114,1360,1360)
signal('handle',(0,0,89),-Y+.18*X+.48*Z,Z,144,1540,1140)
signal('badge',(48,0,-52),X-.07*Y+.07*Z,Z,83,1360,1360)
signal('pivot',(52,0,8),X-.25*Y+.25*Z,Z,45,1360,1360)
rig.data.pose_position='POSE'
s.frame_set(42)
bpy.context.view_layer.update()
hand_left=isolate('Left',True)
sig=rig.pose.bones['Signal']
rot=(sig.matrix@sig.bone.matrix_local.inverted()).to_3x3()
def working(tag,xyz,direction,span,w=1260,h=1560):
    snap(tag,sig.head+rot@Vector(xyz)*.001,rot@direction,rot@Z,span,w,h)
working('grip',(0,15,-98),-Y+.52*X+.32*Z,358)
working('grip_side',(0,34,-100),X-.12*Y+.07*Z,346)
working('grip_detail',(0,15,4),-Y-.52*X+.44*Z,175,1460,1250)
