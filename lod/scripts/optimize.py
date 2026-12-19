"""Derive three reductions and the playable NPC from exactly one finished Hero .blend."""
from pathlib import Path
import json, sys, hashlib, time
import bpy,bmesh,numpy as np
R=Path(__file__).resolve().parents[1]
B=R.parent
sys.path[:0]=[str(R/'scripts'),str(B/'scripts'),str(B/'refine/scripts')]
import studio,perform,swatch,vrm
from studio import active,coords,save
from reduce import normalize
for sub in ('release','stages','shots','film','logs'):(R/sub).mkdir(exist_ok=True)
source=B/'refine'/'release'/'Iris_Hero.blend'
perform.OUT=R/'release'
def read(coll,key,n=1,dt=np.int32):
    arr=np.empty(len(coll)*n,dtype=dt);coll.foreach_get(key,arr)
    return arr if n==1 else arr.reshape((-1,n))
def assigned(m):
    lo=read(m.loops,'vertex_index')
    ids=read(m.polygons,'material_index')
    mat=np.zeros(len(m.vertices),np.int32)
    np.maximum.at(mat,lo,np.repeat(ids,read(m.polygons,'loop_total')))
    return mat
def group_by_island(m):
    a,b=read(m.edges,'vertices',2).T
    ix=np.arange(len(m.vertices),dtype=np.int32)
    while True:
        old=ix.copy()
        np.minimum.at(ix,a,old[b]);np.minimum.at(ix,b,old[a])
        ix=ix[ix]
        if np.array_equal(old,ix):return ix
def remove(o,mask):
    if not mask.any():return
    m=o.data
    bm=bmesh.new();bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[int(j)] for j in np.flatnonzero(mask)],context='VERTS')
    bm.to_mesh(m);bm.free();m.update()
def trim(o,lantern=False):
    m=o.data;id=group_by_island(m)
    xyz=coords(o)
    mn=np.full_like(xyz,np.inf);mx=np.full_like(xyz,-np.inf)
    np.minimum.at(mn,id,xyz);np.maximum.at(mx,id,xyz)
    span=(mx-mn)[id]*1000;size=span.max(axis=1)
    mats=assigned(m)
    if lantern:bad=size<9
    else:
        bad=(size<9.5)&~np.isin(mats,[3,9,11,12,13,28,29])
        bad|=np.isin(mats,[4,6,19,22,23])&(size<60)
        bad|=(mats==30)&((size<75)|(id%4!=0))
        # Fine raised piping that projects to a fraction of a pixel is already painted on the base coat.
        textile=(xyz[:,2]>.418)&(xyz[:,2]<1.42)&(np.abs(xyz[:,0])<.39)
        bad|=np.isin(mats,[5,7,8,10,20,21])&((size<15)|textile)
        bad|=(xyz[:,2]<.408)&(span[:,2]>104)
        bad|=np.isin(mats,[26,27])&(size<10)
    mask=np.zeros(len(id),bool);np.logical_or.at(mask,id,bad)
    print('TRIM',o.name,int(np.unique(id).size),int(mask.sum()),int(mask[id].sum()),flush=True)
    remove(o,mask[id])
def selected_detail(o):
    m=o.data;ma=assigned(m)
    take=(ma>2)&((ma<14)|(ma>18))
    active(o)
    bpy.context.tool_settings.mesh_select_mode=(True,False,False)
    for group in (m.vertices,m.edges,m.polygons):
        group.foreach_set('select',np.zeros(len(group),dtype=bool))
    m.vertices.foreach_set('select',take)
    m.update()
    before=set(bpy.context.scene.objects)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.separate(type='SELECTED');bpy.ops.object.mode_set(mode='OBJECT')
    d=next(iter(set(bpy.context.scene.objects)-before))
    d.name='Iris | detail';return d
def protection(o,detail=False):
    m=o.data;g=o.vertex_groups.new(name='Reduction cost')
    x,y,z=coords(o).T
    q=np.full(len(x),100,dtype=np.int16);ids=assigned(m)
    if detail:
        q[np.isin(ids,[3,9])]=38
        q[np.isin(ids,[11,12,13,28,29])]=27
        q[(z<.39)&(z>.13)]=14
    else:
        q[z>1.41]=66
        q[(abs(x)>.42)&(z>.96)]=34
        q[(z>1.18)&(z<1.41)&(abs(x)<.135)]=51
        q[(z>1.425)&(z<1.595)&(y<-.05)&(abs(x)<.103)]=12
        q[ids==2]=4
        q[(ids>=14)&(ids<=18)]=0
        uv=read(m.uv_layers.active.data,'uv',2,np.float32)
        idx=read(m.loops,'vertex_index')
        first=np.zeros((len(x),2),np.float32);first[idx]=uv
        seams=np.unique(idx[np.abs(uv-first[idx]).max(1)>.00005])
        q[seams]=q[seams]//3
    for cost in np.unique(q):g.add(np.flatnonzero(q==cost).tolist(),float(cost)/100.,'REPLACE')
def collapse(o,budget):
    active(o)
    m=o.data
    mod=o.modifiers.new('Weighted collapse','DECIMATE')
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    mod.use_collapse_triangulate=True
    if o.vertex_groups.get('Reduction cost'):
        mod.vertex_group='Reduction cost';mod.vertex_group_factor=5
    mod.ratio=min(1,budget/len(m.loop_triangles))
    bpy.ops.object.modifier_apply(modifier=mod.name)
    total=len(o.data.loop_triangles)
    if o.data.validate(clean_customdata=False):
        print('CLEAN',o.name,total,len(o.data.loop_triangles),flush=True)
    print('REDUCED',o.name,budget,len(o.data.loop_triangles),flush=True)
def cache_keys(o):
    m=o.data;K=m.shape_keys;names=[k.name for k in K.key_blocks]
    action=K.animation_data.action;action.use_fake_user=True
    slot=K.animation_data.action_slot
    base=read(K.key_blocks[0].data,'co',3,np.float32)
    for i,k in enumerate(K.key_blocks[1:]):
        diff=read(k.data,'co',3,np.float32)-base
        attr=m.attributes.new('morph%02d'%i,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',diff.ravel())
    o.shape_key_clear()
    m.vertices.foreach_set('co',base.ravel());m.update()
    return names,action,slot
def bring_back(o,record,drop=False):
    m=o.data;names,action,slot=record
    base=coords(o)
    o.shape_key_add(name=names[0],from_mix=False)
    maxima={}
    for i,n in enumerate(names[1:]):
        a=m.attributes['morph%02d'%i];dv=read(a.data,'vector',3,np.float32)
        maxima[n]=round(float(np.linalg.norm(dv,axis=1).max()*1000),4)
        assert maxima[n]>0,n
        k=o.shape_key_add(name=n,from_mix=False)
        k.data.foreach_set('co',(base+dv).ravel())
        if drop:m.attributes.remove(a)
    anim=m.shape_keys.animation_data_create();anim.action=action;anim.action_slot=slot
    bpy.context.scene.frame_set(42)
    return maxima
def collect(key,core,trim_obj,lamp):
    counts=[len(x.data.loop_triangles) if x else 0 for x in (core,trim_obj,lamp)]
    return dict(key=key,triangles=sum(counts),body=counts[0]+counts[1],lamp=counts[2],parts=counts)
def book(key,core,d,l,keys):
    row=collect(key,core,d,l)
    row['morphMaxMM']=bring_back(core,keys)
    active(core);save(R/'stages'/(key+'.blend'))
    core.shape_key_clear()
    print('STAGE',key,row['triangles'],flush=True)
    return row
def optimize():
    bpy.ops.wm.open_mainfile(filepath=str(source))
    s=bpy.context.scene;s.frame_set(42)
    o=bpy.data.objects['Hero'];r=o.parent;l=bpy.data.objects['Bell | Signal lamp']
    report={'source':'../refine/release/Iris_Hero.blend','sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'stages':[collect('hero',o,None,l)]}
    rows=report['stages']
    assert rows[0]['triangles']==871448
    o.name='NPC';keys=cache_keys(o)
    d=selected_detail(o)
    print('SPLIT',collect('split',o,d,l),flush=True)
    assert collect('split',o,d,l)['triangles']==rows[0]['triangles']
    trim(d);trim(l,True)
    for i in range(16):
        a=d.data.attributes.get('morph%02d'%i)
        if a:d.data.attributes.remove(a)
    protection(o);protection(d,True)
    rows.append(book('trim',o,d,l,keys))
    for tag,goals in [('mid',(205000,28600,9200)),('low',(83800,13000,3650)),('npc',(37500,7300,1950))]:
        for ob,budget in zip((o,d,l),goals):collapse(ob,budget)
        if tag!='npc':rows.append(book(tag,o,d,l,keys))
    rows.append(collect('npc',o,d,l))
    for ob in [o,d]:ob.vertex_groups.remove(ob.vertex_groups['Reduction cost'])
    perform.fix_normals(o)
    active(o);d.select_set(True);bpy.ops.object.join()
    normalize(o);normalize(l)
    rows[-1]['morphMaxMM']=bring_back(o,keys,True)
    for texname,dim in [('model_basecolor',2048),('model_normal',2048),('Celadon | Hero',1024)]:
        img=bpy.data.images[texname];img.scale(dim,dim);img.pack()
    s.frame_set(42);active(o)
    s.render.filepath='//Iris_NPC_'
    save(R/'release'/'Iris_NPC.blend')
    assert len(o.data.loop_triangles)+len(l.data.loop_triangles)==rows[-1]['triangles']
    for i,mat in enumerate(o.data.materials):
        if mat.name.startswith('Signal | Midnight enamel'):
            name=next(n.image.name for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
            o.data.materials[i]=bpy.data.materials['Iris | Celadon portrait' if 'Celadon' in name else 'Iris | Garment PBR']
        if mat.name.startswith('Iris | Printed copper'):o.data.materials[i]=bpy.data.materials['Iris | Copper silk']
    for ob in (o,l):swatch.collapse(ob)
    perform.export('NPC',o,r,l,True)
    doc,buf=vrm.read_glb(R/'release'/'Iris_NPC.glb')
    prim=[p for mesh in doc['meshes'] for p in mesh['primitives']]
    tris=sum(doc['accessors'][p['indices']]['count']//3 for p in prim)
    assert tris==rows[-1]['triangles'],(tris,rows[-1])
    report.update(primitives=len(prim),joints=len(doc['skins'][0]['joints']),keys=max(len(p.get('targets',[])) for p in prim),animations=len(doc.get('animations',[])),bytes=(R/'release'/'Iris_NPC.glb').stat().st_size)
    (R/'metrics.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('FINAL',[r['triangles'] for r in rows],report['primitives'],report['joints'],report['keys'],flush=True)
if __name__=='__main__':optimize()
