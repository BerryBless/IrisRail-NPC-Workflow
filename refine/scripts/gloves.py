"""Iris's tailored gloves. All patterns are drawn in millimetres, wrist to fingertip along X."""
from math import acos, atan2, cos, pi, radians, sin, sqrt, tau
from collections import defaultdict
import bpy
import bmesh
from mathutils import Matrix, Vector

X,Y,Z = (Vector(p) for p in ((1,0,0),(0,1,0),(0,0,1)))
# MCP, lengths between joints, half-width, relaxed fan angle.
CUT = (-34., -16.3, 1.1, 17.6, 32.5)
FINGERS = (
    ('Index', 85, .3, (32.,21.,18.5), 8.42,-6),
    ('Middle',88,1.2, (34.,22.,19.5), 8.35,-1),
    ('Ring', 85, .4, (32.,21.,18.8), 7.83,4),
    ('Pinky',80,-1.3,(27.,17.,16.2), 6.88,10),
)
THUMB = [Vector(p) for p in [(32,-16,-5),(58,-39,-15),(84,-49,-20),(106,-51,-22)]]
HANDLE = Vector((84,0,-21.5))
MATS = {
    'hide': ('Chestnut kid', (.065,.018,.016), .025,.485),
    'welt': ('Saddle welt', (.138,.042,.022), .025,.49),
    'inset':('Black tea',(.016,.004,.006),.1,.48),
    'silk': ('Silk cuff',(.77,.715,.642),.025,.55),
    'teal': ('Marine trim',(.005,.023,.037),.28,.37),
    'gold': ('Honey gold',(.76,.403,.097),.75,.295),
    'shine':('Lemon gold',(.958,.641,.255),.57,.28),
    'trim': ('Linen thread',(.55,.295,.11),.11,.58),
}
def _material(key):
    name,col,metal,rough=MATS[key]
    name='Bell / '+name
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*col,1)
    node=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value=(*col,1)
    node.inputs['Metallic'].default_value=metal
    node.inputs['Roughness'].default_value=rough
    if key in ('hide','welt','silk'):
        node.inputs['Specular IOR Level'].default_value=.23
    return m

def _frame(r,side):
    sign=1 if side=='Left' else -1
    wrist=r.data.bones[side+'Hand'].head_local.copy()
    arm=(wrist-r.data.bones[side+'ForeArm'].head_local).normalized()
    def axes(x):
        y=sign*Z.cross(x).normalized()
        return Matrix((x,y,sign*x.cross(y))).transposed()
    return wrist,axes((arm+sign*X).normalized()),axes(arm)

def _digits():
    for i,(name,x,z,lengths,radius,fan) in enumerate(FINGERS):
        p=Vector((x,(CUT[i]+CUT[i+1])*.5,z))
        joints=[p]
        for length,bend in zip(lengths,(-2,-4,-6)):
            d=Vector((1,sin(radians(fan)),sin(radians(bend)))).normalized()
            joints.append(joints[-1]+length*d)
        yield name,joints,radius
    yield 'Thumb',THUMB,10.35

def _activate(obj):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)

def _fit_fingers(r):
    # Keep the imported bones and hierarchy, move only the digit pivots.
    frames={s:_frame(r,s) for s in ('Left','Right')}
    _activate(r)
    bpy.ops.object.mode_set(mode='EDIT')
    for side,(origin,orient,_) in frames.items():
        for name,joints,_ in _digits():
            for i,p in enumerate(joints):
                b=r.data.edit_bones[side+'Hand'+name+str(i+1)]
                tip=joints[i+1] if i<3 else p+.28*(p-joints[i-1])
                b.head=origin+orient@p*.001
                b.tail=origin+orient@tip*.001
                b.align_roll(orient@Z)
    bpy.ops.object.mode_set(mode='OBJECT')
    return frames

def _cut_sleeves(o,frames):
    _activate(o)
    if o.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bm=bmesh.new()
    bm.from_mesh(o.data)
    layer=bm.verts.layers.deform.active
    rims={}
    for side,(origin,_,axes) in frames.items():
        outward=axes@X
        plane=origin-outward*.026
        region=[v for v in bm.verts if (v.co-origin).length_squared<.23**2]
        faces={f for v in region for f in v.link_faces}
        elements=region+list({e for f in faces for e in f.edges})+list(faces)
        cut=bmesh.ops.bisect_plane(bm,geom=elements,plane_co=plane,plane_no=outward,
                                   dist=1e-7,clear_outer=True)
        rim=[axes.transposed()@(v.co-origin)*1000 for v in cut['geom_cut']
             if isinstance(v,bmesh.types.BMVert) and v.is_valid]
        center=Vector((0,0,0))
        for j in [1,2]:
            vals=[v[j] for v in rim]
            center[j]=(max(vals)+min(vals))*.5
        rad=max((v-center+X*26).length for v in rim)
        rims[side]=center,rad
        print('CUT',side,len(rim),tuple(round(x,2) for x in center),round(rad,2),flush=True)
        group=o.vertex_groups[side+'ForeArm'].index
        for v in bm.verts:
            if (v.co-origin).length_squared < .084**2:
                w=v[layer]
                w.clear()
                w[group]=1.
        edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        caps=bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']
        if caps:
            bmesh.ops.triangulate(bm,faces=caps)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return rims

class _Glove:
    def __init__(self,tier,side,frame):
        self.hi=tier=='Hero'
        self.low=tier=='NPC'
        self.side=side
        self.origin,self.axes,self.arm=frame
        self.n=8 if self.low else 12 if not self.hi else 16
        self.verts,self.faces,self.keys=[],[],[]
        self.weights=defaultdict(list)

    def vert(self,p,weights):
        idx=len(self.verts)
        self.verts.append(Vector(p))
        if isinstance(weights,str):
            weights={weights:1}
        for k,a in weights.items():
            if a>.0001:
                self.weights[(self.side+k,round(a,5))].append(idx)
        return idx

    def face(self,row,key):
        self.faces.append(tuple(row if self.side=='Left' else reversed(row)))
        self.keys.append(key)

    def bridge(self,a,b,key):
        for j in range(len(a)):
            k=key[j] if isinstance(key,list) else key
            self.face([a[j-1],a[j],b[j],b[j-1]],k)

    def shell(self,rows):
        prev=None
        for points,key,weights in rows:
            row=[self.vert(p,weights) for p in points]
            if prev is None:
                self.face(row[::-1],key)
            else:
                self.bridge(prev,row,prev_key)
            prev,prev_key=row,key
        self.face(row,key)

    def welt(self,path,radius,key='welt',weights='Hand',n=5):
        cross=Y if abs((path[1]-path[0]).normalized().dot(Y))<.94 else Z
        rows=[]
        for i,p in enumerate(path):
            tangent=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
            up=tangent.cross(cross).normalized()
            cross=up.cross(tangent).normalized()
            radius_i=radius[i] if isinstance(radius,list) else radius
            ring=[p+radius_i*(cos(t)*cross+sin(t)*up) for t in _angles(n)]
            rows.append((ring,key,weights[i] if isinstance(weights,list) else weights))
        self.shell(rows)

    def palm(self):
        # Two continuous rows per station. At the last station each adjacent pair
        # of digits shares exactly one edge at the interdigital web.
        q=self.n//2-1
        levels=[(-17,22,17,0),(-4,24.9,19,0),(11,25.2,18.9,0),(25,26.1,18.1,-.8),
                (37,28.8,18,-1),(51,32,17.8,-1.3),(64,33.6,16.35,-.6),
                (73,33.7,14.9,-.3),(81,33.5,12.7,0)]
        if self.low:levels=[levels[i] for i in (0,2,3,5,6,8)]
        prev=None
        self.stations=[]
        for x,width,thick,z in levels:
            lower,upper=[],[]
            for j in range(q*4+1):
                i=min(3,j//q)
                t=j/q-i
                u=j/(q*2)-1
                # Ease into a rectangular palm from a rounded wrist.
                blend=max(0,min(1,(x-25)/50))
                p=sin(u*pi*.465)*(1-blend)+u*blend
                y=p*width
                h=thick*(.08+.92*sqrt(max(0,1-abs(p)**(2.15+1.6*blend))))
                h+=blend*(1.3-.53*abs(p))
                a=x
                if x>=64:
                    f=(x-64)/17
                    palm_x=(80,83,84,80,74)
                    a+=f*((1-t)*palm_x[i]+t*palm_x[i+1]-81)
                    y+=(CUT[i]*(1-t)+CUT[i+1]*t-y)*f
                    h+=f*(.85*sin(pi*t)-2.5*(abs(2*t-1)**3))
                    h=max(h,3.35)
                base=z-1.7*blend*p*p
                weights='Hand' if x>=11 else {'ForeArm':min(1,(11-x)/28),'Hand':max(0,(x+17)/28)}
                hold=.52 if self.low and self.side=='Left' and x>=64 else 0
                lower.append(self.vert((a,y,base-h-max(0,-p)*1.2-hold),weights))
                upper.append(self.vert((a,y,base+h*(1-.14*blend)),weights))
            row=lower+upper[::-1]
            if prev is None:self.face(row[::-1],'hide')
            else:self.bridge(prev,row,'hide')
            self.stations.append([self.verts[i] for i in upper])
            prev=row
        for i,(name,joints,radius) in enumerate(_digits()):
            anchor=None
            if i<4:
                anchor=lower[i*q:(i+1)*q+1]+upper[i*q:(i+1)*q+1][::-1]
            self.digit(name,joints,radius,anchor)
        self.palm_seams()

    def digit(self,name,joints,radius,prev):
        thumb=name=='Thumb'
        radii=(1.35,1.06,.92,.83) if thumb else (1.04,.97,.88,.82)
        # Additional support rings round the fingertips, raised knuckles and fold lines.
        samples=[
            (0,0,1), (0,.17,1.025),(0,.4,.97),(0,.67,.955),
            (0,.78,.98),(0,.86,1.02),(0,.94,1.045),
            (1,0,1.06),(1,.12,1.035),(1,.2,1.005),(1,.38,.965),(1,.66,.985),(1,.84,1.02),
            (2,0,1.05),(2,.15,1.01),(2,.38,.99),(2,.585,.98),
            (2,.735,.92),(2,.86,.78),(2,.946,.54),(2,.99,.265)]
        if not thumb:samples=samples[1:]
        if self.low:samples=[s for s in samples if s[1] in (0,.17,.67,.66,.38,.735,.946)]
        elif not self.hi:samples=[s for s in samples if s[1] not in (.78,.86,.12,.2,.84,.15)]
        if thumb:
            samples=[(0,-.16,.51),(0,-.073,.81)]+samples
        path1,path2,skin=[],[],[]
        for seg,t,k in samples:
            p=joints[seg].lerp(joints[seg+1],t)
            forward=(joints[seg+1]-joints[seg]).normalized()
            lateral=Z.cross(forward).normalized()
            up=forward.cross(lateral).normalized()
            if thumb:
                lateral=Vector((.25,-.75,.6)).cross(forward).normalized()
                up=forward.cross(lateral).normalized()
                if seg==0:
                    p+=max(0,.57-t)**2*(Y*4.5+Z*5.5)
            r=radius*(radii[seg]*(1-t)+radii[seg+1]*t)*k
            bone='Hand'+name+str(seg+1)
            parent='Hand' if seg==0 else 'Hand'+name+str(seg)
            child='Hand'+name+str(seg+2)
            weight=1.
            other=parent
            if t<.38:
                weight=.5+.5*min(1,t/.34)
            if seg==0 and thumb:
                f=min(1,max(0,(t+.11)/.78))
                weight=f*f*(3-2*f)
                other=parent
            if seg<2 and t>.65:
                other=child
                weight=.5+.5*min(1,(1-t)/.32)
            w={bone:weight,other:1-weight}
            row=[]
            for j in range(self.n):
                ang=-pi+(j+.5)*tau/self.n
                # The flatter dorsal surface and plumper pad meet at the finger seam.
                a,b=cos(ang),sin(ang)
                # The octagonal game grip recedes between its corners. Raise only
                # the pads on the gripping surface, preserving the outer silhouette.
                depth=1.16 if self.low else 1.11
                if self.low and self.side=='Left' and not thumb:
                    depth+=.105
                b=b*(1.035+.12*(1-b)) if b>0 else b*depth
                damp=1 if seg<2 else 1-.14*t
                row.append(self.vert(p+r*(a*lateral+damp*b*up),w))
            if prev is None:self.face(row[::-1],'hide')
            else:self.bridge(prev,row,'hide')
            prev=row
            if (seg or t>=.4) and (seg!=2 or t<=.86):
                path1.append(self.verts[row[0]])
                path2.append(self.verts[row[self.n//2-1]])
                skin.append(w)
        tip=self.vert(joints[3],bone)
        for j in range(self.n):self.face([row[j-1],row[j],tip],'hide')
        if self.hi:
            for path in (path1,path2):
                self.welt(path,.32,'welt',skin,5)
            for seg in (1,2):
                p=joints[seg]
                u=(joints[seg]-joints[seg-1]).normalized()
                lateral=Z.cross(u).normalized()
                up=u.cross(lateral)
                if thumb:
                    lateral=Vector((.25,-.75,.6)).cross(u).normalized()
                    up=u.cross(lateral)
                r=radius*radii[seg]*1.045
                creases=[-.47,-.235,0,.235,.47]
                line=[p+r*(lateral*sin(a)+up*cos(a)*1.025)-u*(.84+2*abs(a)) for a in creases]
                self.welt(line,[.09,.24,.32,.24,.09],'inset',
                          {'Hand'+name+str(seg):.59,'Hand'+name+str(seg+1):.41},4)

    def palm_seams(self):
        # Three inset points follow the changing crown of the glove.
        q=self.n//2-1
        for n in (-1,0,1):
            points=[]
            for row in self.stations:
                if row[0].x<25 or row[0].x>=78:continue
                idx=2*q+n*q*(.5+.44*(row[0].x-25)/50)
                j=int(idx)
                points.append(row[j].lerp(row[j+1],idx-j))
            if len(points)<2:continue
            if self.low:
                self.welt(points,.73,'welt',n=3)
            else:
                points=[p-Z*.12 for p in points]
                self.welt(points,[.3]+[.93]*(len(points)-2)+[.29],'welt',n=6)
                if self.hi:
                    radii=[.3]+[.93]*(len(points)-2)+[.29]
                    for i,(p,b) in enumerate(zip(points,points[1:])):
                        for t in (.07,.4,.73):
                            def edge(u):
                                h=radii[i]*(1-u)+radii[i+1]*u
                                return p.lerp(b,u)+Z*(h-.065)
                            self.welt([edge(t),edge(t+.19)],.18,'trim',n=4)

    def cuff(self,center,rad):
        into_hand=self.axes.transposed()@self.arm
        n=32 if self.low else 64 if not self.hi else 128
        # The last row rolls in on itself, hiding the sleeve's cut edge behind a silk lining.
        rows=[(-29,1.045,'teal'),(-27,1.07,'gold'),(-25.6,1.067,'teal'),
              (-21,1.05,'gold'),(-19.7,1.045,'silk'),(-16,1.01,'silk'),
              (-11,1.018,'silk'),(-5,1.04,'silk'),(-2,1.052,'gold'),
              (-.9,1.064,'silk'),(.5,1.07,'silk'),(1.3,1.033,'silk'),
              (-.1,.95,'silk'),(-5,.65,'silk'),(-8,.42,'silk')]
        if self.low:rows=[rows[i] for i in (0,1,2,4,6,8,9,11,13)]
        def section(x,k):
            curve=max(0,min(1,(x+16)/15))
            c=center*(1-.38*curve)
            for a in _angles(n):
                wave=cos(a*8)
                rr=rad*k+curve*(3.8*wave+1.15*cos(16*a))
                yield into_hand@(c+X*(x+curve*(3.65*wave+.3*cos(a*16)))+rr*(Y*cos(a)+Z*sin(a)))
        self.shell([(list(section(x,k)),key,'ForeArm') for x,k,key in rows])
        if self.hi:
            # The narrow gold chevrons point toward the eight peaks of the scalloped cuff.
            for k in range(16):
                a=k*tau/16
                ornament=[]
                for j in range(5):
                    angle=a+(j-2)*.038
                    x=-22.91+1.44*(1-abs(j-2))
                    rr=rad*(1.05-.017*(x+21)/3.6)+.11
                    ornament.append(into_hand@(center+X*x+rr*(Y*cos(angle)+Z*sin(angle))))
                self.welt(ornament,[.16,.28,.37,.28,.16],'gold','ForeArm',5)
        band=[(4,26,20,'inset'),(6,27.7,21.5,'gold'),(7,27.8,21.6,'welt'),
              (8,27.7,21.6,'hide'),(15,27.9,21.2,'welt'),(16,28,21.35,'gold'),
              (17,27.8,21.2,'inset'),(19,26.8,19.6,'hide')]
        if self.low:band=[band[i] for i in (0,1,2,5,6,7)]
        self.shell([([Vector((x,a*cos(t),b*sin(t))) for t in _angles(n//2)],key,'Hand') for x,a,b,key in band])
        self.button()

    def button(self):
        # Brass octagram in a turned teal cabochon on the radial side of the wrist.
        n=10 if self.low else 24 if not self.hi else 40
        a=radians(35)
        u=X
        v=Y*cos(a)+Z*sin(a)
        normal=u.cross(v)
        c=X*11.6-Y*14.9+Z*17.9
        ring=[(-2,8.7,'inset'),(.5,8.75,'gold'),(1.4,8.2,'shine'),(1.6,7.5,'gold'),
              (1.5,6.94,'teal'),(2.4,6.25,'teal'),(2.9,4.8,'teal'),(3.2,2.6,'teal')]
        if self.low:ring=[ring[i] for i in (0,1,3,4,6)]
        self.shell([([c+normal*z+r*(u*cos(t)+v*sin(t)) for t in _angles(n)],key,'Hand') for z,r,key in ring])
        star=[]
        for j in range(16):
            t=j*pi/8
            rad=5.9 if not j%4 else 3.96 if not j%2 else 1.53
            star.append(self.vert(c+normal*(3.42-.02*rad**2)+rad*(u*cos(t)+v*sin(t)),'Hand'))
        top=self.vert(c+normal*4.65,'Hand')
        for j in range(16):self.face([star[j-1],star[j],top],'gold' if j%2 else 'shine')

    def join(self,o):
        mesh=bpy.data.meshes.new(self.side+' tailored glove')
        mesh.from_pydata([self.origin+self.axes@p*.001 for p in self.verts],[],self.faces)
        keys=list(dict.fromkeys(self.keys))
        for k in keys:mesh.materials.append(_material(k))
        for f,k in zip(mesh.polygons,self.keys):
            f.material_index=keys.index(k)
            f.use_smooth=True
        uv=mesh.uv_layers.new(name=o.data.uv_layers.active.name)
        for loop in mesh.loops:
            p=self.verts[loop.vertex_index]
            uv.data[loop.index].uv=((p.x+36)/224,(p.y+64)/128)
        mesh.update()
        part=bpy.data.objects.new(mesh.name,mesh)
        bpy.context.collection.objects.link(part)
        for (name,w),idx in self.weights.items():
            group=part.vertex_groups.get(name) or part.vertex_groups.new(name=name)
            group.add(idx,w,'REPLACE')
        _activate(o)
        part.select_set(True)
        bpy.ops.object.join()

def _angles(n):
    return [tau*i/n for i in range(n)]

def apply(o,r,tier):
    """Replace the two fused hand ends on a fresh bound body, before expressions."""
    frames=_fit_fingers(r)
    rims=_cut_sleeves(o,frames)
    for side,frame in frames.items():
        glove=_Glove(tier,side,frame)
        glove.palm()
        glove.cuff(*rims[side])
        glove.join(o)
    bpy.context.view_layer.update()

def _aim(b,rot):
    m=rot@b.bone.matrix_local.to_3x3()
    b.matrix=Matrix.Translation(b.head)@m.to_4x4()

def _curl(joints,radius):
    p=joints[0].copy()
    for i in range(3):
        v=p-HANDLE
        # Each bend follows a tangent of the leather grip plus the finger pad.
        d=sqrt(v.x*v.x+v.z*v.z)
        contact=6.27+radius*(1.11,1.03,.92)[i]
        angle=atan2(v.z,v.x)-acos(min(.998,contact/d))-pi/2
        direction=Vector((cos(angle),0,sin(angle)))
        yield direction
        p+=(joints[i+1]-joints[i]).length*direction

def grip(r,lift,wind):
    """Pose both hands and move the separate lamp by the same wrist transform."""
    lamp=Matrix.Rotation(radians(16+5*lift),3,'Z')@Matrix.Rotation(radians(wind*2.2),3,'Y')
    phi=radians(-13+26*lift)
    forward=lamp@Vector((0,-cos(phi),sin(phi)))
    across=lamp@X
    left=Matrix((forward,across,forward.cross(across))).transposed()
    forward=Vector((-.18,-.23,-1)).normalized()
    back=Vector((-.87,-.5,.22)).normalized()
    across=forward.cross(back).normalized()
    right=Matrix((forward,across,across.cross(forward))).transposed()
    poses={'Left':left,'Right':right}
    rest={}
    for side,axes in poses.items():
        rest[side]=_frame(r,side)[1]
        _aim(r.pose.bones[side+'Hand'],axes@rest[side].transposed())
    bpy.context.view_layer.update()
    for side,axes in poses.items():
        for k,(name,joints,radius) in enumerate(_digits()):
            if side=='Left' and k==4:
                goals=[Vector(p) for p in [(49,-31,-33),(69,-27,-47.95),(87,-13,-48.1)]]
                starts=[joints[0]]+goals[:-1]
                directions=[(p-q).normalized() for p,q in zip(goals,starts)]
            elif side=='Left':
                directions=list(_curl(joints,radius))
            elif k==4:
                directions=[Vector(p).normalized() for p in [(.8,-.44,-.38),(.9,-.23,-.39),(.94,-.06,-.34)]]
            else:
                directions=[]
                for i,angle in enumerate((9+4.5*k,22+8*k,32+10*k)):
                    angle=radians(angle)
                    directions.append(Vector((cos(angle),sin(radians(FINGERS[k][4]*.63)),-sin(angle))).normalized())
            for i,target in enumerate(directions):
                local=(joints[i+1]-joints[i]).normalized()
                b=r.pose.bones[side+'Hand'+name+str(i+1)]
                # Align the phalanx frame, preserving the nail side even past 180 degrees.
                a=Z.cross(local).normalized()
                b0=Matrix((local,a,local.cross(a))).transposed()
                axis_y=Y if side=='Left' and k!=4 else Z.cross(target).normalized()
                b1=Matrix((target,axis_y,target.cross(axis_y))).transposed()
                _aim(b,axes@b1@b0.transposed()@rest[side].transposed())
                bpy.context.view_layer.update()
    sig=r.pose.bones['Signal']
    pos=r.pose.bones['LeftHand'].head+left@HANDLE*.001
    sig.matrix=Matrix.Translation(pos)@lamp.to_4x4()@sig.bone.matrix_local.to_3x3().to_4x4()
    bpy.context.view_layer.update()

