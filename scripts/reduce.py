import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from ink import *
def lower(o,budget):
    active(o)
    mesh=o.data;xyz=coords(o)
    uv=np.empty(len(mesh.loops)*2,np.float32);mesh.uv_layers.active.data.foreach_get('uv',uv)
    idx=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',idx)
    uv=uv.reshape(-1,2);first=np.zeros((len(xyz),2),np.float32);first[idx]=uv
    border=np.unique(idx[np.abs(uv-first[idx]).max(1)>.00005])
    group=o.vertex_groups.new(name='Collapse cost')
    x,y,z=xyz.T
    q=np.full(len(x),100)
    q[z>1.41]=66
    q[(abs(x)>.465)&(z>1)]=30
    q[(z>1.43)&(z<1.576)&(y<-.048)&(abs(x)<.082)]=4
    q[border]=np.maximum(q[border]//5,1)
    for cost in np.unique(q):group.add(np.flatnonzero(q==cost).tolist(),float(cost)/100,'REPLACE')
    mod=o.modifiers.new('Portrait protection','DECIMATE')
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    mod.use_collapse_triangulate=True;mod.vertex_group=group.name;mod.vertex_group_factor=22
    mod.ratio=min(1,budget/len(mesh.loop_triangles))
    bpy.ops.object.modifier_apply(modifier=mod.name);o.vertex_groups.remove(o.vertex_groups['Collapse cost'])
    print('REDUCED',budget,len(o.data.loop_triangles),flush=True)
def normalize(o):
    active(o);bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
def build():
    o,r=load('Rig');s=setup();sky()
    src=o.data.materials[0];src.use_fake_user=True
    for name,budget in [('NPC',38000),('Studio',92000),('Hero',0)]:
        item=o.copy();item.data=o.data.copy();s.collection.objects.link(item)
        o.hide_render=True;item.hide_render=False;item.name=name
        if budget:lower(item,budget)
        normalize(item)
        item.data.materials[0]=paint(None,True)
        shot('02_'+name+'_wire',12,1.435,.69,720,800)
        item.data.materials[0]=paint(src)
        shot('02_'+name,0);shot('02_'+name+'_face',10,1.497,.47,720,800)
        item.data.materials[0]=src
        o.hide_set(True);active(item);save(D/(name+'_mesh.blend'))
        bpy.data.objects.remove(item,do_unlink=True)
if __name__=='__main__':build()
