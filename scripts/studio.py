import bpy,sys,math,json,re,time
from pathlib import Path
from mathutils import Matrix, Vector
import numpy as np
from math import sin,cos,radians,pi
ROOT=Path(__file__).resolve().parents[1]
SH=ROOT/'shots'; D=ROOT/'stages'; OUT=ROOT/'release'
def active(o):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=o
    o.select_set(True)
def coords(o):
    a=np.empty(len(o.data.vertices)*3,dtype=np.float32)
    o.data.vertices.foreach_get("co",a)
    return a.reshape((-1,3))
def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'source'/(name+'.glb')),merge_vertices=True)
    sc=bpy.context.scene
    obj=max((o for o in sc.objects if o.type=='MESH' and o.data.materials),key=lambda o:len(o.data.vertices))
    rig=obj.find_armature()
    print('IMPORT',name,[(o.name,o.type,len(o.data.vertices) if o.type=='MESH' else 0) for o in sc.objects][:10],flush=True)
    for o in list(sc.objects):
        if o not in [rig,obj]:bpy.data.objects.remove(o,do_unlink=True)
    m=Matrix.Rotation(-pi/2,4,'Z')
    if rig:
        for b in rig.data.bones:
            b.name=re.sub('^mixamorig[0-9]*[_|.-]?','',b.name.split(':')[-1])
        l=rig.data.bones['LeftArm'];r=rig.data.bones['RightArm']
        dr=rig.matrix_world.to_3x3()@(l.head_local-r.head_local)
        m=Matrix.Rotation(-math.atan2(dr.y,dr.x),4,'Z')
    p=coords(obj); w=np.array(m@obj.matrix_world);p=p@w[:3,:3].T+w[:3,3]
    k=1.72/np.ptp(p[:,2]);m=Matrix.Diagonal((k,k,k,1))@Matrix.Translation((0,0,-p[:,2].min()))@m
    mats=[(o,m@o.matrix_world) for o in [obj,rig] if o]
    for o,tr in mats:
        o.parent=None;o.data.transform(tr);o.matrix_world=Matrix.Identity(4)
    if rig:
        obj.parent=rig;obj.matrix_parent_inverse=Matrix.Identity(4)
        for pb in rig.pose.bones:pb.custom_shape=None;pb.matrix_basis=Matrix.Identity(4)
        print('RIG',len(rig.data.bones),[(b.name,*np.round(b.head_local[:],4).tolist())for b in rig.data.bones if 'Hand' not in b.name and 'Right' not in b.name],flush=True)
        print('GROUPS',[g.name for g in obj.vertex_groups][:18])
        rig.name='Iris | Railway signal officer'
    obj.name='Iris '+name
    for p in obj.data.polygons:p.use_smooth=True
    bpy.context.view_layer.update()
    print('WORLD',coords(obj).min(0),coords(obj).max(0),len(obj.data.loop_triangles),[(i.name,tuple(i.size)) for i in bpy.data.images])
    return obj,rig
def setup():
    s=bpy.context.scene
    s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.max_bounces=2;s.cycles.use_denoising=True
    pref=bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type='OPTIX';pref.refresh_devices()
        for d in pref.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in pref.devices):s.cycles.device='GPU'
    except:pass
    s.render.use_persistent_data=True
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new('Night shift');s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.038,.068,.092,1)
    for pt,w,sz,c in [((-2.3,-3.6,4.3),330,3,(1,.85,.76)),((3,-2,2),185,3,(.64,.85,1)),((1,1.7,3.1),400,2,(.65,.92,1))]:
        bpy.ops.object.light_add(type='AREA',location=pt);o=bpy.context.object
        o.data.energy=w;o.data.shape='DISK';o.data.size=sz;o.data.color=c
        o.rotation_euler=(Vector((0,0,1.2))-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.01
    return s
def shot(name,a=0,z=.87,span=1.94,w=800,h=1000,x=0,y=0,tilt=0):
    s=bpy.context.scene;cam=s.camera;t=Vector((x,y,z));a=radians(a);b=radians(tilt)
    cam.location=t+Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*5
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(SH/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print("SHOT",name,flush=True)
def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
if __name__=='__main__':
    n=sys.argv[-1];o,r=load(n);setup();shot(n+'_front');shot(n+'_portrait',0,1.546,.44,760,760);shot(n+'_back',155);save(D/(n+'_import.blend'))
