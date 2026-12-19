"""Millimetre dressmaking and metalwork in the bind pose."""
import bpy, math, sys
from math import pi,sin,cos,sqrt
from pathlib import Path
from mathutils import Vector,Quaternion
import numpy as np
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R.parent/'scripts'))
from studio import active,save,shot
TAU=2*pi
X,Y,Z=map(Vector,[(1,0,0),(0,1,0),(0,0,1)])
palette=[
 ('Honey gold',(.76,.403,.097),.75,.295),
 ('Antique edges',(.245,.08,.018),.66,.31),
 ('Lemon gold',(.958,.641,.255),.57,.28),
 ('Tassel silk',(.348,.142,.053),.16,.48),
 ('Marine trim',(.005,.023,.037),.28,.37),
 ('Cordovan',(.069,.010,.01),.05,.51),
 ('Black tea',(.016,.004,.006),.1,.48),
 ('Lagoon',(.003,.27,.298),.43,.21),
 ('Merlot',(.152,.004,.013),.21,.33),
 ('Parchment',(.741,.566,.342),.06,.5),
 ('Ink blue',(.006,.049,.075),.16,.53)]
def material(i):
    label,col,metal,rough=palette[i]
    label='Bell / '+label
    if label in bpy.data.materials:return bpy.data.materials[label]
    mat=bpy.data.materials.new(label);mat.use_nodes=True;mat.diffuse_color=(*col,1)
    n=mat.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value=(*col,1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
    return mat
def smooth(path,count):
    pts=list(map(Vector,path));a=np.linspace(0,len(pts)-1,count)
    result=[]
    for val in a:
        i=min(len(pts)-2,int(val));t=val-i
        A,B,C,D=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(i+2,len(pts)-1)]
        result.append(B+(C-A)*.5*t+(2*A-5*B+4*C-D)*.5*t*t+(3*(B-C)+D-A)*.5*t**3)
    return result
class Work:
    def __init__(self,o,tier):
        self.o=o;self.tier=tier;self.high=tier=='Hero';self.low=tier=='NPC';self.reset()
        self.tree=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
        self.back=False
    def reset(self):
        self.v=[];self.f=[];self.ids=[]
    def on(self,x,z,d=0):
        sign=-1 if self.back else 1
        p,_,_,_=self.tree.ray_cast(Vector((x*.001,-1*sign,z*.001)),(0,sign,0))
        if p is None:raise ValueError(('No surface',x,z))
        return Vector((x,p.y*1000-sign*d,z))
    def lay(self,ctrl,d=1,count=36,filtering=1):
        line=[self.on(x,z,d) for x,z in smooth(ctrl,count)]
        for it in range(filtering):
            ys=[q.y for q in line]
            for i in range(1,len(line)-1):line[i].y=(ys[i-1]+ys[i]*2+ys[i+1])*.25
        return line
    def face(self,ids,mat):
        self.f.append(ids);self.ids.append(mat)
    def tube(self,path,r,mat=0,sides=0,loop=False):
        if not sides:sides=7 if self.high else 5 if not self.low else 3
        path=list(map(Vector,path));m=len(path);p0=len(self.v);b=None
        for i,c in enumerate(path):
            prev=path[i-1] if i or loop else c
            nxt=path[(i+1)%m] if loop or i<m-1 else c
            t=(nxt-prev).normalized()
            if b is None:b=Y if abs(t.y)<.95 else X
            a=t.cross(b).normalized();b=a.cross(t).normalized()
            rad=r if isinstance(r,(int,float)) else r[i]
            for j in range(sides):
                th=TAU*j/sides;self.v.append(c+rad*(cos(th)*b+sin(th)*a))
        for i in range(m if loop else m-1):
            u=p0+i*sides;v=p0+((i+1)%m)*sides
            for j in range(sides):
                k=(j+1)%sides;self.face((u+j,u+k,v+k,v+j),mat)
        if not loop:
            self.face(tuple(reversed(range(p0,p0+sides))),mat)
            self.face(tuple(range(p0+(m-1)*sides,p0+m*sides)),mat)
    def line(self,pts,r,mat=0,d=1,n=28):
        self.tube(self.lay(pts,d,n),r,mat)
    def ring(self,c,a,b,r,mat=0,u=X,v=Z,n=0):
        n=n or (32 if self.high else 16 if not self.low else 8)
        self.tube([c+u*(a*cos(TAU*i/n))+v*(b*sin(TAU*i/n)) for i in range(n)],r,mat,loop=True)
    def stud(self,c,r,mat=0,ry=0,rz=0,n=0):
        ry=ry or r;rz=rz or r
        n=n or (14 if self.high else 9 if not self.low else 6)
        rows=max(3,n//2);start=len(self.v)
        self.v.append(c-Z*rz)
        for j in range(1,rows):
            a=pi*j/rows
            for i in range(n):
                b=TAU*i/n;self.v.append(c+Vector((r*sin(a)*cos(b),ry*sin(a)*sin(b),-rz*cos(a))))
        top=len(self.v);self.v.append(c+Z*rz)
        for i in range(n):
            k=(i+1)%n;self.face((start,start+1+k,start+1+i),mat)
            for j in range(rows-2):
                t=start+1+j*n;self.face((t+i,t+k,t+k+n,t+i+n),mat)
            self.face((top,top-n+i,top-n+k),mat)
    def star(self,c,r,mat=2,slender=1):
        k=len(self.v);self.v.extend([c-Y*r*.18,c+Y*r*.12])
        for j in range(16):
            t=j*pi/8;d=r*(1 if j%4==0 else .66 if not j%2 else .275)
            self.v.append(c+Vector((d*cos(t)*slender,0,d*sin(t))))
        for j in range(16):
            b=k+2+j;e=k+2+(j+1)%16
            self.face((k,b,e),mat);self.face((k+1,e,b),mat)
    def piping(self,ctrl,width=1.4,col=0,offset=1.1):
        path=self.lay(ctrl,offset,60)
        self.tube(path,width,col)
    def stitch(self,ctrl,col=9,d=1.4,r=.31,pitch=4.1):
        path=self.lay(ctrl,d,90)
        lengths=np.cumsum([0]+[(a-b).length for a,b in zip(path,path[1:])])
        def pos(t):
            i=min(len(path)-2,np.searchsorted(lengths,t,side='right')-1)
            return path[i].lerp(path[i+1],(t-lengths[i])/(lengths[i+1]-lengths[i]))
        for t in np.arange(.2,lengths[-1]-pitch*.62,pitch):
            self.tube([pos(t),pos(t+pitch*.62)],r,col,4)
    def finish(self,label):
        if not self.v:return None
        me=bpy.data.meshes.new(label)
        me.from_pydata([tuple(p*.001) for p in self.v],[],self.f)
        slots=sorted(set(self.ids))
        for i in slots:me.materials.append(material(i))
        for p,mat in zip(me.polygons,self.ids):p.material_index=slots.index(mat);p.use_smooth=len(p.vertices)==4
        ob=bpy.data.objects.new(label,me);bpy.context.collection.objects.link(ob)
        o=self.o;ob.parent=o.parent;active(ob)
        for g in o.vertex_groups:ob.vertex_groups.new(name=g.name)
        m=ob.modifiers.new('Stitch to uniform','DATA_TRANSFER');m.object=o
        m.use_vert_data=True;m.data_types_verts={'VGROUP_WEIGHTS'};m.vert_mapping='POLYINTERP_NEAREST'
        bpy.ops.object.modifier_apply(modifier=m.name)
        ob.modifiers.new('Rail uniform','ARMATURE').object=o.parent
        print('DETAIL',label,len(me.loop_triangles),flush=True)
        self.reset();return ob
