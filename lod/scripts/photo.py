"""Render every LOD with the production camera and the same 42nd frame."""
from pathlib import Path
import sys,bpy
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'scripts'),str(R.parent/'scripts')]
import studio
studio.SH=R/'shots'
from studio import shot
from math import cos,pi
def wire():
    m=bpy.data.materials.new('Iris | Silhouette topology')
    m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    def node(k):return t.nodes.new('ShaderNode'+k)
    def edge(a,b):t.links.new(a,b)
    normal=node('NewGeometry')
    n=node('VectorMath');n.operation='DOT_PRODUCT';n.inputs[1].default_value=(-.34,-.84,.42)
    edge(normal.outputs['Normal'],n.inputs[0])
    col=node('MixRGB');col.inputs[1].default_value=(.002,.006,.018,1);col.inputs[2].default_value=(.035,.115,.153,1)
    edge(n.outputs[1],col.inputs[0])
    w=node('Wireframe');w.use_pixel_size=True;w.inputs[0].default_value=.68
    a=node('MixRGB');edge(w.outputs[0],a.inputs[0]);edge(col.outputs[0],a.inputs[1]);a.inputs[2].default_value=(.46,.89,.78,1)
    e=node('Emission');edge(a.outputs[0],e.inputs[0]);edge(e.outputs[0],node('OutputMaterial').inputs[0])
    return m
def configure():
    s=bpy.context.scene
    devices=bpy.context.preferences.addons['cycles'].preferences
    try:
        devices.compute_device_type='OPTIX';devices.refresh_devices()
        if any(d.type=='OPTIX' for d in devices.devices):
            for d in devices.devices:d.use=d.type=='OPTIX'
            s.cycles.device='GPU'
    except (TypeError,RuntimeError):s.cycles.device='CPU'
    s.cycles.samples=6;s.cycles.use_denoising=True;s.cycles.max_bounces=2
    s.render.use_persistent_data=True
    return s
def photos(key):
    s=configure();s.frame_set(42)
    out=R/'shots';out.mkdir(exist_ok=True)
    def snap(suffix,*args,**kwargs):shot(key+'_'+suffix,*args,**kwargs)
    snap('body',10,.861,1.902,1080,1350,x=.038)
    snap('face',10,1.472,.523,960,1024,x=.005,y=-.067)
    if key in ['hero','npc']:
        grip=next(o for o in s.objects if o.type=='ARMATURE').pose.bones['Signal'].head
        snap('hand',18,grip.z-.066,.42,870,950,x=grip.x,y=grip.y,tilt=6)
    m=wire()
    for ob in s.objects:
        if ob.type=='MESH':
            for i in range(len(ob.data.materials)):ob.data.materials[i]=m
    s.cycles.use_denoising=False
    s.cycles.samples=5
    snap('wire',10,1.372,.812,960,1024,x=.046,y=-.09)
if __name__=='__main__':
    for k in sys.argv[sys.argv.index('--')+1:]:
        file=R.parent/'refine/release/Iris_Hero.blend' if k=='hero' else R/'release/Iris_NPC.blend' if k=='npc' else R/'stages'/(k+'.blend')
        bpy.ops.wm.open_mainfile(filepath=str(file))
        photos(k)
