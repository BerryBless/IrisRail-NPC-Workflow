"""Photograph the production Hero in memory. Source geometry and files stay unchanged."""
import bpy
import numpy as np
from pathlib import Path
from math import sin, cos, radians
from mathutils import Vector, Matrix
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path[:0]=[str(ROOT/'lod/scripts'),str(ROOT/'scripts')]
import photo
SOURCE=ROOT/'refine/release/Iris_Hero.blend'

VIEWS = {
    'head_front':(0,0), 'head_left':(90,0), 'head_right':(-90,0),
    'head_back':(180,0), 'head_top':(0,90), 'head_three_left':(45,0),
    'head_three_right':(-45,0), 'head_back_three':(135,0),
}
EXPRESSIONS = {
    'expr_neutral':{},'expr_happy':{'happy':1},'expr_blink':{'blinkLeft':1,'blinkRight':1},
    'expr_wink':{'blinkLeft':1}, 'expr_angry':{'angry':1},'expr_sad':{'sad':1},
    'expr_surprised':{'surprised':1},'expr_relaxed':{'relaxed':1},'expr_aa':{'aa':1},
    'expr_ih':{'ih':1},'expr_ou':{'ou':1},'expr_ee':{'ee':1},'expr_oh':{'oh':1},
    'gaze_left':{'lookLeft':1},'gaze_right':{'lookRight':1},
    'gaze_up':{'lookUp':1},'gaze_down':{'lookDown':1},
}
DETAILS = {
    # Azimuth, elevation, target in millimetres, horizontal span, output size.
    'detail_eyes':(0,0,(-3,-162,1522),177,1800,1104),
    'detail_eye':(8,0,(40,-162,1526),81,1320,1120),
    'detail_nose_mouth':(21,1,(-3,-167,1475),105,1312,1168),
    'detail_lips':(0,0,(-4,-174,1465),68,1320,1104),
    'detail_bangs':(0,3,(-3,-159,1612),308,1600,1280),
    'detail_pin':(56,7,(108,-139,1622),195,1728,1152),
    'detail_pin_side':(90,1,(114,-121,1624),195,1728,1152),
    'detail_bob':(-132,3,(-24,-67,1565),329,1280,1280),
}
PINS={'pin_front':(56,7),'pin_side':(88,10),'pin_back':(-124,-7)}
LAYERS={'base_front':0,'base_left':90,'base_right':-90,'base_back':180,
        'locks_front':0,'locks_back':180}


def clip_uniform(o):
    """A render-only section below the neck, retaining the genuine low hair tips."""
    for i,mat in enumerate(o.data.materials):
        if i in {2,14,15,16,17,18,26,27,28,29,30}:
            continue
        tree=mat.node_tree
        out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        transparent=tree.nodes.new('ShaderNodeBsdfTransparent')
        if i!=0:
            tree.links.new(transparent.outputs[0],out.inputs[0])
            continue
        surface=out.inputs[0].links[0].from_socket
        def op(name,a,b=0.):
            n=tree.nodes.new('ShaderNodeMath')
            n.operation=name
            for socket,source in zip(n.inputs,(a,b)):
                if isinstance(source,bpy.types.NodeSocket):
                    tree.links.new(source,socket)
                else:
                    socket.default_value=source
            return n.outputs[0]
        geom=tree.nodes.new('ShaderNodeNewGeometry')
        xyz=tree.nodes.new('ShaderNodeSeparateXYZ')
        tree.links.new(geom.outputs['Position'],xyz.inputs[0])
        x,_,z=xyz.outputs
        crop=op('MAXIMUM',op('LESS_THAN',z,1.418),
                op('MULTIPLY',op('GREATER_THAN',op('ABSOLUTE',x),.086),op('LESS_THAN',z,1.431)))
        mix=tree.nodes.new('ShaderNodeMixShader')
        tree.links.new(crop,mix.inputs[0])
        tree.links.new(surface,mix.inputs[1])
        tree.links.new(transparent.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],out.inputs[0])


def arrange():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    s=photo.configure()
    s.cycles.device='CPU'
    s.render.threads_mode='FIXED'
    s.render.threads=5
    s.render.engine='CYCLES'
    s.cycles.samples=4
    s.cycles.max_bounces=2
    s.cycles.transparent_max_bounces=64
    s.cycles.use_denoising=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.render.film_transparent=True
    s.render.resolution_percentage=100
    s.render.use_persistent_data=True
    s.render.use_border=False
    s.camera.data.type='ORTHO'
    s.camera.data.clip_start=.001
    s.camera.data.clip_end=25
    s.camera.data.dof.use_dof=False
    s.camera.data.shift_x=s.camera.data.shift_y=0
    o=bpy.data.objects['Hero']
    o.parent.data.pose_position='REST'
    for ob in s.objects:
        if ob.type=='MESH' and ob!=o:
            ob.hide_render=True
    o.data.shape_keys.animation_data_clear()
    for k in o.data.shape_keys.key_blocks[1:]:
        k.value=0
    clip_uniform(o)
    bpy.context.view_layer.update()
    return o,s


def vectors(yaw,pitch):
    a,b=radians(yaw),radians(pitch)
    d=Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    right=Vector((cos(a),sin(a),0))
    return right,d.cross(right).normalized(),d


def fit(points,yaw,pitch,pad=1.1):
    axis=np.array(vectors(yaw,pitch))
    q=points@axis.T
    low,high=q.min(axis=0),q.max(axis=0)
    return (low+high)*.5@axis,float(np.max((high-low)[:2])*pad)


def render(s,name,yaw,pitch,target,span,w,h):
    right,up,d=vectors(yaw,pitch)
    cam=s.camera
    cam.location=Vector(target)*.001+d*3.
    cam.rotation_euler=Matrix([right,up,d]).transposed().to_euler()
    cam.data.ortho_scale=span*.001
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('FRAME',name,w,h,flush=True)


def main(names):
    o,s=arrange()
    mesh=o.data
    coords=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',coords.ravel())
    coords*=1000.
    x,y,z=coords.T
    head=coords[(z>1418)&((abs(x)<86)|(z>=1431))]
    def take(name):
        return not names or name in names
    for name,(a,b) in VIEWS.items():
        if take(name):
            t,span=fit(head,a,b)
            render(s,name,a,b,t,max(span,332.),1320,1320)
    for name,view in DETAILS.items():
        if take(name):
            render(s,name,*view)
    for name,pose in EXPRESSIONS.items():
        if take(name):
            for k in mesh.shape_keys.key_blocks[1:]:
                k.value=pose.get(k.name,0.)
            bpy.context.view_layer.update()
            t,span=fit(head,0,0)
            render(s,name,0,0,t,span,1176,1176)
    for k in mesh.shape_keys.key_blocks[1:]:
        k.value=0.
    bpy.context.view_layer.update()
    original=list(mesh.materials)
    hidden=bpy.data.materials.new('Temporary camera isolation')
    hidden.use_nodes=True
    tree=hidden.node_tree
    output=tree.nodes.get('Material Output')
    tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],output.inputs[0])
    def isolate(slots):
        for i,m in enumerate(original):
            mesh.materials[i]=m if i in slots else hidden
    if any(take(name) for name in PINS):
        pin_ids={26,27,28,29}
        isolate(pin_ids)
        vertices=np.unique([j for f in mesh.polygons if f.material_index in pin_ids for j in f.vertices])
        for name,(a,b) in PINS.items():
            if take(name):
                t,span=fit(coords[vertices],a,b,1.12)
                render(s,name,a,b,t,span,1760,1120)
    for name,a in LAYERS.items():
        if take(name):
            isolate({30} if name.startswith('locks') else {0,2,14,15,16,17,18})
            t,span=fit(head,a,0)
            render(s,name,a,0,t,max(span,332.),1176,1176)
    print('DONE',flush=True)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
