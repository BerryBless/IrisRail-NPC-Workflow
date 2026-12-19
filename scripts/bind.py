import sys, bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from reduce import *
from mathutils import Quaternion
def boots(o):
    active(o)
    if o.data.has_custom_normals:bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bm=bmesh.new();bm.from_mesh(o.data)
    x0=.006
    edges=[e for e in bm.edges if max(v.co.z for v in e.verts)<.118 and (e.verts[0].co.x-x0)*(e.verts[1].co.x-x0)<=0]
    faces={f for e in edges for f in e.link_faces}
    cut=bmesh.ops.bisect_plane(bm,geom=list(faces)+list({e for f in faces for e in f.edges})+list({v for f in faces for v in f.verts}),plane_co=(x0,0,0),plane_no=(1,0,0),dist=.00000001)
    seam=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
    bmesh.ops.split_edges(bm,edges=seam)
    rim=[e for e in bm.edges if e.is_boundary and all(abs(v.co.x-x0)<1e-6 and v.co.z<.118 for v in e.verts)]
    caps=bmesh.ops.holes_fill(bm,edges=rim,sides=0)['faces']
    print('BOOTS seam / caps',len(seam),len(caps),flush=True)
    mat=bpy.data.materials.new('Sole | inner leather');mat.diffuse_color=(.025,.008,.011,1);o.data.materials.append(mat)
    for f in caps:f.material_index=len(o.data.materials)-1
    for v in bm.verts:
        if v.co.z>=.16:continue
        d=v.co.x-x0
        if abs(d)<1e-6:d=sum(e.other_vert(v).co.x-x0 for e in v.link_edges)
        v.co.x+=math.copysign(.005,d)*min(1,(.16-v.co.z)/.08)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    bm.to_mesh(o.data);bm.free();o.data.update()
    xyz=coords(o);x,y,z=xyz.T
    idx=np.flatnonzero(z<.105)
    for g in o.vertex_groups:g.remove(idx.tolist())
    for side,mask in [('Left',x>x0),('Right',x<=x0)]:
        weights=np.round(np.clip((-y-.112)/.052,0,1)*np.clip((.092-z)/.034,0,1),2)
        for w in np.unique(weights[idx]):
            ids=np.flatnonzero((z<.105)&mask&(weights==w)).tolist()
            if not ids:continue
            if w<1:o.vertex_groups[side+'Foot'].add(ids,1-float(w),'REPLACE')
            if w>0:o.vertex_groups[side+'ToeBase'].add(ids,float(w),'REPLACE')
def dress(o,r):
    active(r);bpy.ops.object.mode_set(mode='EDIT');eb=r.data.edit_bones
    n=10
    for i in range(n):
        a=2*pi*i/n
        b=eb.new('Skirt.%02d'%i);b.parent=eb['Hips'];b.head=(.12*sin(a),-.074-.09*cos(a),.946);b.tail=(.276*sin(a),-.021-.195*cos(a),.47)
    b=eb.new('Signal');b.parent=eb['LeftHand'];b.head=eb['LeftHand'].head.lerp(eb['LeftHandMiddle1'].head,.68);b.head.z-=.017;b.tail=b.head+Vector((0,0,-.216))
    bpy.ops.object.mode_set(mode='OBJECT')
    p=coords(o);x,y,z=p.T;rad=np.hypot(x,y+.056)
    mask=(z>.227)&(z<.974)&((rad>.157)|(z>.613)|((z>.454)&(rad>.13)))
    ids=np.flatnonzero(mask).tolist()
    for g in o.vertex_groups:g.remove(ids)
    a=(np.arctan2(x,-y-.054)*n/(2*pi))%n
    blend=np.clip((.974-z)/.31,0,1)
    groups=[o.vertex_groups.new(name='Skirt.%02d'%i)for i in range(n)]
    def assign(g,w):
        levels=np.rint(w*128).astype(np.int32)
        for t in np.unique(levels[mask]):
            if t:g.add(np.flatnonzero(mask&(levels==t)).tolist(),int(t)/128,'REPLACE')
    assign(o.vertex_groups['Hips'],1-blend)
    for i,g in enumerate(groups):
        delta=np.abs((a-i+n/2)%n-n/2)
        assign(g,blend*np.maximum(1-delta,0))
    normalize(o)
def point(r,first,second,vec):
    pb=r.pose.bones;a=pb[first]
    q=(pb[second].head-a.head).rotation_difference(Vector(vec))
    mat=a.matrix.copy();mat=Matrix.Translation(a.head)@q.to_matrix().to_4x4()@Matrix.Translation(-a.head)@mat
    a.matrix=mat;bpy.context.view_layer.update()
def turn(r,b,axis,angle):
    a=r.pose.bones[b];q=Quaternion(axis,radians(angle))
    a.matrix=Matrix.Translation(a.head)@q.to_matrix().to_4x4()@Matrix.Translation(-a.head)@a.matrix
    bpy.context.view_layer.update()
def tpose(o,r):
    for side,j in [('Right',-1),('Left',1)]:
        for start,end in [('Arm','ForeArm'),('ForeArm','Hand'),('Hand','HandMiddle1')]:point(r,side+start,side+end,(j,0,0))
    active(o);bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
    active(r);bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.armature_apply(selected=False);bpy.ops.object.mode_set(mode='OBJECT')
    o.modifiers.new('Body','ARMATURE').object=r
    bpy.context.view_layer.update()
def rigview(r):
    import mathutils
    verts=[];faces=[];materials=[]
    for b in r.data.bones:
        if b.name.endswith('End') or b.name.endswith('4') and 'Hand' in b.name:continue
        h=b.head_local.copy();tail=next((c.head_local for c in b.children if not c.name.startswith(('Skirt','Signal'))),b.tail_local)
        dv=tail-h
        if dv.length<.001:continue
        width=min(.018,dv.length*.085)
        q=dv.to_track_quat('Z','Y')
        ring=[h+.22*dv+q@Vector((width*cos(i*pi/2),width*sin(i*pi/2),0)) for i in range(4)]
        k=len(verts)
        verts.extend([h,tail]+ring)
        for i in range(4):
            a=k+2+i;d=k+2+(i+1)%4
            faces.extend([(k,d,a),(k+1,a,d)]);materials.extend([int(b.name.startswith(('Skirt','Signal')))]*2)
    mesh=bpy.data.meshes.new('Rest bone display');mesh.from_pydata(verts,[],faces)
    display=bpy.data.objects.new('Rest bone display',mesh);bpy.context.scene.collection.objects.link(display);display.location.y=-.45
    for col in [(.18,.97,.88,1),(1,.45,.054,1)]:
        m=bpy.data.materials.new('Joint');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=col;bs.inputs['Emission Color'].default_value=col;bs.inputs['Emission Strength'].default_value=.36;mesh.materials.append(m)
    for f,i in zip(mesh.polygons,materials):f.material_index=i
    shot('03_rig',0,.86,1.95,1080,1350)
    bpy.data.objects.remove(display,do_unlink=True)
def main(name):
    bpy.ops.wm.open_mainfile(filepath=str(D/(name+'_mesh.blend')))
    s=bpy.context.scene;o=bpy.data.objects[name];r=o.parent;ref=bpy.data.objects['Iris Rig']
    boots(o);dress(o,r)
    if name!='Hero':
        active(o);ref.hide_set(False)
        mod=o.modifiers.new('Transfer shade','DATA_TRANSFER');mod.object=ref
        mod.use_loop_data=True;mod.data_types_loops={'CUSTOM_NORMAL'};mod.loop_mapping='POLYINTERP_NEAREST'
        bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0);bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(ref,do_unlink=True)
    if name=='Studio':tpose(o,r)
    src=o.data.materials[0];src.use_fake_user=True;o.data.materials[0]=paint(src)
    if name=='NPC':
        rigview(r);shot('03_boot_rest',22,.133,.34,780,810,y=-.08,tilt=12)
        turn(r,'LeftLeg',(1,0,0),-16);shot('03_boot_flex',42,.21,.55,780,810,y=-.08,tilt=14)
        r.pose.bones['LeftLeg'].matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
    shot('03_'+name+'_bind');o.data.materials[0]=src
    active(o);save(D/(name+'_bound.blend'))
if __name__=='__main__':
    for n in sys.argv[sys.argv.index('--')+1:]:main(n)
