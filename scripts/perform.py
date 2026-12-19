import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from bind import *
import face,lamp,vrm,jewel
def fix_normals(o):
    active(o)
    if o.data.has_custom_normals:bpy.ops.mesh.customdata_custom_splitnormals_clear()
    mesh=o.data
    for v in mesh.polygons:v.use_smooth=True
    for e in mesh.edges:e.use_edge_sharp=False
    mesh.update()
    nv=len(mesh.vertices);ns=np.empty((nv,3),np.float32);mesh.vertices.foreach_get('normal',ns.ravel())
    ids=np.empty((len(mesh.edges),2),np.int32);mesh.edges.foreach_get('vertices',ids.ravel())
    a,b=ids.T
    for _ in range(2):
        nr=np.zeros_like(ns)
        good=np.einsum('ij,ij->i',ns[a],ns[b])>.49
        np.add.at(nr,a[good],ns[b[good]]);np.add.at(nr,b[good],ns[a[good]])
        ns=3*ns+nr;ns/=np.maximum(np.linalg.norm(ns,axis=1,keepdims=True),1e-6)
    mesh.normals_split_custom_set_from_vertices(ns.tolist())
def equip(r,high):
    l=lamp.build_lamp(high)
    l.data.transform(Matrix.Translation(r.data.bones['Signal'].head_local-Vector((0,0,.113))))
    l.name='Bell | Signal lamp';l.parent=r
    l.vertex_groups.new(name='Signal').add(list(range(len(l.data.vertices))),1,'REPLACE')
    l.modifiers.new('Hand socket','ARMATURE').object=r
    return l
def pose(r,head,body,lift,wind):
    bones=r.pose.bones
    for b in bones:
        b.rotation_mode='QUATERNION';b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    turn(r,'Spine1',(0,0,1),body*.4);turn(r,'Spine2',(0,0,1),body*.6)
    turn(r,'Neck',(0,0,1),head*.34);turn(r,'Head',(0,0,1),head*.66)
    turn(r,'Head',(0,1,0),-4+2*lift);turn(r,'Head',(1,0,0),-3+lift*5)
    point(r,'RightArm','RightForeArm',(-.37,.08,-1))
    point(r,'RightForeArm','RightHand',(-.22,-.52,-1))
    point(r,'RightHand','RightHandMiddle1',(-.12,-.22,-1))
    point(r,'LeftArm','LeftForeArm',(.67,-.34-lift*.45,-1+.43*lift))
    point(r,'LeftForeArm','LeftHand',(.46+.28*lift,-.78,-.79+1.77*lift))
    point(r,'LeftHand','LeftHandMiddle1',(.66,-.81,-.34+.51*lift))
    for side in ('Left','Right'):
        for fg in ('Index','Middle','Ring','Pinky'):
            for num in range(1,4):
                k=side+'Hand'+fg+str(num)
                b=bones[k];d=(bones[side+'Hand'+fg+str(num+1)].head-b.head).normalized()
                tangent=Vector((-.81,-.66,0)) if side=='Left' else Vector((0,1,0))
                turn(r,k,tangent,-[0,51,44,24][num] if side=='Left' else -7)
    sig=bones['Signal']
    grip=bones['LeftHand'].head.lerp(bones['LeftHandMiddle1'].head,1.02)
    grip.z-=.019
    sig.matrix=Matrix.Translation(grip)@Matrix.Rotation(radians(-9+lift*11),4,'Z')@Matrix.Rotation(radians(wind*3),4,'Y')@r.data.bones['Signal'].matrix_local.to_3x3().to_4x4()
    for i in range(10):
        a=2*pi*i/10
        turn(r,'Skirt.%02d'%i,(0,1,0),wind*(.8+.38*cos(a)))
    bpy.context.view_layer.update()
def animate(o,r):
    s=bpy.context.scene;s.frame_start=1;s.frame_end=96;s.render.fps=24
    states=[(1,-13,-8,0,-.4,{}),(12,-12,-8,.04,0,{'lookLeft':.72}),(19,2,-7,.17,.1,{'blinkLeft':1,'blinkRight':1}),(22,9,-4,.26,.3,{}),(33,13,3,.68,.87,{'aa':.46}),(42,9,6,.98,.46,{'ih':.37}),(49,6,6,1,.18,{'oh':.72}),(58,4,6,1,0,{'relaxed':.54}),(67,3,5,.96,-.43,{'happy':.9}),(73,3,4,.88,-.31,{'happy':.88}),(83,-4,-3,.52,-.8,{'lookRight':.4}),(96,-13,-8,0,-.4,{})]
    for f,h,b,l,w,exp in states:
        pose(r,h,b,l,w)
        for p in r.pose.bones:
            if p.name.startswith(('Spine','Head','Neck','LeftArm','RightArm','LeftFore','RightFore','LeftHand','RightHand','Skirt','Signal')):
                p.keyframe_insert(data_path='rotation_quaternion',frame=f,group=p.name)
                if p.name=='Signal':p.keyframe_insert(data_path='location',frame=f,group=p.name)
        for k in o.data.shape_keys.key_blocks[1:]:
            k.value=exp.get(k.name,0);k.keyframe_insert(data_path='value',frame=f)
    r.animation_data.action.name='Last departure'
    s.frame_set(42)
def export(name,o,r,l,anim):
    active(o);r.select_set(True)
    if l:l.select_set(True)
    f=OUT/('Iris_'+name+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(f),export_format='GLB',use_selection=True,export_animations=anim,export_frame_range=True,export_animation_mode='SCENE',export_rest_position_armature=True,export_morph=True,export_morph_normal=False,export_try_sparse_sk=True,export_try_omit_sparse_sk=False,export_image_format='AUTO',export_skins=True,export_influence_nb=4)
    doc,buf=vrm.read_glb(f)
    if anim and len(doc.get('animations',[]))>1:
        clip=dict(name='Last departure',samplers=[],channels=[])
        for part in doc['animations']:
            offset=len(clip['samplers'])
            clip['channels'].extend(dict(c,sampler=c['sampler']+offset) for c in part['channels'])
            clip['samplers'].extend(part['samplers'])
        doc['animations']=[clip]
        vrm.write_vrm(f,doc,buf)
    print('EXPORT',name,len(doc['skins']),len(doc['meshes']),[m.get('extras',{}).get('targetNames') for m in doc['meshes']],flush=True)
    if name=='Studio':
        vrm.convert(doc,'Iris Bell','Iris Rail');vrm.write_vrm(OUT/'Iris_Bell.vrm',doc,buf)
def prepare(name):
    bpy.ops.wm.open_mainfile(filepath=str(D/(name+'_bound.blend')))
    s=bpy.context.scene;o=bpy.data.objects[name];r=o.parent
    r.show_in_front=False;r.data.display_type='OCTAHEDRAL'
    for c in bpy.context.screen.areas:
        if c.type=='VIEW_3D':
            sp=c.spaces.active;sp.overlay.show_overlays=False;sp.region_3d.view_perspective='CAMERA';sp.shading.color_type='TEXTURE'
    src=o.data.materials[0];src.name='Iris | Garment PBR'
    if name=='NPC':
        for nd in src.node_tree.nodes:
            if nd.type=='TEX_IMAGE':
                im=nd.image;im.scale(2048,2048);im.pack()
    bs=next(n for n in src.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Specular IOR Level'].default_value=.16
    for k,v in [('Roughness',.71),('Metallic',.045)]:
        for link in list(bs.inputs[k].links):src.node_tree.links.remove(link)
        bs.inputs[k].default_value=v
    jewel.brooch(o,name=='Hero')
    face.add_expressions(o);normalize(o);fix_normals(o)
    l=None
    if name!='Studio':
        l=equip(r,name=='Hero');animate(o,r)
    else:pose(r,5,4,.24,.2)
    active(o);o.data.materials[0]=paint(src)
    return o,r,l,src
def main(name,draft):
    o,r,l,src=prepare(name)
    s=bpy.context.scene
    tag='draft_' if draft else '04_'
    shot(tag+name,12,.862,1.925,1080,1350,x=.042)
    shot(tag+name+'_bust',11,1.333,.86,900,1050,x=.04)
    if l:
        shot(tag+name+'_hand',-18,r.pose.bones['Signal'].head.z-.062,.48,780,840,x=r.pose.bones['Signal'].head.x,y=r.pose.bones['Signal'].head.y,tilt=7)
        s.frame_set(1);shot(tag+name+'_start',-22)
        s.frame_set(68);shot(tag+name+'_happy',12,1.491,.5,800,860)
        s.frame_set(42)
    else:
        for k in ('aa','happy','lookRight'):
            kb=o.data.shape_keys.key_blocks[k];kb.value=1
            shot(tag+name+'_'+k,8,1.49,.41,760,760);kb.value=0
        for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
    if draft:return
    shot('05_'+name+'_full',0,.86,1.93,1080,1350,x=.027)
    s.render.filepath='//Iris_render_';active(o)
    save(OUT/('Iris_'+name+'.blend'))
    o.data.materials[0]=src
    export(name,o,r,l,name!='Studio')
if __name__=='__main__':
    for n in sys.argv[sys.argv.index('--')+1:]:
        main(n.replace('draft-',''),n.startswith('draft-'))
