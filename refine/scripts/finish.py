"""Build the second edition from immutable, bound first-edition meshes."""
import sys, os, json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'scripts'),str(R.parent/'scripts')]
from perform import *
import studio,perform,copper,eyes,gloves,tailor,regalia
from atelier import Work
from mathutils import Vector
studio.SH=R/'shots';perform.OUT=R/'release'
for folder in ('shots','stages','logs','release','film'):
    (R/folder).mkdir(parents=True,exist_ok=True)
def attach(o,parts):
    active(o)
    for ob in parts:
        if ob:ob.select_set(True)
    bpy.ops.object.join()
def costume(o,tier):
    w=Work(o,tier);parts=[]
    for op in (tailor.tunic,tailor.belt,tailor.boots,regalia.hem,regalia.crest):
        op(w);parts.append(w.finish('Iris | '+op.__name__))
    return parts
original_pose=perform.pose
def acting(r,head,body,lift,wind):
    original_pose(r,head,body,lift,wind);gloves.grip(r,lift,wind)
perform.pose=acting
def cameras(o):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=False
            sp.region_3d.view_perspective='CAMERA';sp.shading.color_type='TEXTURE'
    active(o)
def build(name,version):
    bpy.ops.wm.open_mainfile(filepath=str(R.parent/'stages'/(name+'_bound.blend')))
    s=bpy.context.scene;o=bpy.data.objects[name];r=o.parent
    r.show_in_front=False;r.data.display_type='OCTAHEDRAL'
    src=o.data.materials[0];src.name='Iris | Garment PBR';src.use_fake_user=True
    extra=costume(o,name)
    locks=copper.apply(o,r,name)
    eye=eyes.apply(o,name);eye.use_fake_user=True
    gloves.apply(o,r,name)
    if name=='NPC':
        for nd in src.node_tree.nodes:
            if nd.type=='TEX_IMAGE':
                im=nd.image;im.scale(2048,2048);im.pack()
    bs=next(n for n in src.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Specular IOR Level'].default_value=.13
    for k,v in [('Roughness',.7),('Metallic',.04)]:
        for link in list(bs.inputs[k].links):src.node_tree.links.remove(link)
        bs.inputs[k].default_value=v
    jewel.brooch(o,name=='Hero')
    face.add_expressions(o);eyes.finish(o)
    fix_normals(o)
    attach(o,[locks]+extra);normalize(o)
    s.frame_set(1)
    print('ASSEMBLY',name,len(o.data.loop_triangles),len(o.data.materials),[k.name for k in o.data.shape_keys.key_blocks],flush=True)
    for k in o.data.shape_keys.key_blocks[1:]:k.value=0
    l=None
    if name!='Studio':
        l=equip(r,name=='Hero');animate(o,r)
    else:acting(r,6,2,.31,.2)
    original=list(o.data.materials)
    for idx,m in enumerate(original):
        if m in (src,eye):
            o.data.materials[idx]=paint(m)
    copper.preview(o)
    cameras(o)
    return o,r,l,original
def frame(o,r,l,src,name,tag,draft):
    s=bpy.context.scene
    s.cycles.samples=5 if draft else 9
    def snap(suffix,*args,**kw):shot(tag+'_'+name+'_'+suffix,*args,**kw)
    snap('portrait',10,1.472,.523,960,1024,x=.005,y=-.067)
    snap('body',10,.861,1.902,1080,1350,x=.038)
    if l:
        grip=r.pose.bones['Signal'].head
        snap('grip',18,grip.z-.066,.42,870,950,x=grip.x,y=grip.y,tilt=6)
        s.frame_set(1);snap('threequarter',-26,.885,1.96,900,1125)
        s.frame_set(68);snap('smile',12,1.457,.55,860,920,x=.015,y=-.075)
        s.frame_set(42)
    else:
        for k in ('aa','happy','lookRight'):
            kb=o.data.shape_keys.key_blocks[k];kb.value=1
            snap(k,5,1.514,.386,770,820,y=-.085);kb.value=0
        for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
    if name=='Hero':
        snap('back',159,1.13,.906,910,1040,x=0)
        snap('front',14,1.329,.915,1240,1440,x=.082,y=-.12)
        snap('belt',10,1.095,.36,930,835,x=.013,y=-.12)
        snap('shoes',15,.20,.445,840,950,y=-.084)
        snap('hem',4,.688,.71,960,960)
    snap('default',10,.854,1.91,1000,1250,x=.043)
    s.render.filepath='//Bell_';active(o)
    save((R/'stages'/(tag+'_'+name+'.blend')) if draft else R/'release'/('Iris_'+name+'.blend'))
    if draft:return
    for i,mat in enumerate(src):o.data.materials[i]=mat
    if name=='NPC':
        import swatch
        for ob in [o,l]:swatch.collapse(ob)
    export(name,o,r,l,name!='Studio')
    if name=='Studio':
        file=perform.OUT/'Iris_Bell.vrm'
        doc,blob=vrm.read_glb(file)
        doc['extensions']['VRMC_vrm']['meta']['version']='2.0'
        for m in doc['materials']:
            toon=m['extensions']['VRMC_materials_mtoon']
            if 'Garment PBR' in m['name']:
                toon['outlineWidthFactor']=.00095
            else:
                toon.update(outlineWidthMode='none',outlineWidthFactor=0.)
        vrm.write_vrm(file,doc,blob)
if __name__=='__main__':
    tag,*tiers=sys.argv[sys.argv.index('--')+1:]
    for name in tiers:frame(*build(name,tag),name,tag,tag!='V2')
