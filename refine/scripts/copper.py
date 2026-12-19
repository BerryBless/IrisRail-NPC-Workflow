"""Iris Bell. Raised copper locks and a cloisonne iris barrette.

All modelling dimensions are millimetres in the bound mesh's rest frame.
The original character, materials and shape keys remain untouched.
"""
from math import cos, sin, pi, tau, radians, exp

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


BRASS, LACQUER, JADE, FIRE, COPPER = range(5)


class Relief:
    def __init__(self, tier):
        self.level = {'NPC': 0, 'Studio': 1, 'Hero': 2}[tier]
        self.verts, self.faces, self.slots, self.smooth, self.uv = [], [], [], [], []

    def point(self, p, uv=(.5,.5)):
        self.verts.append(tuple(p*.001))
        self.uv.append(uv)
        return len(self.verts)-1

    def polygon(self, indices, tone, smooth=True):
        self.faces.append(indices)
        self.slots.append(tone)
        self.smooth.append(smooth)

    def join(self, a, b, tone, closed=True, smooth=True):
        for i in range(len(a) if closed else len(a)-1):
            j=(i+1)%len(a)
            self.polygon((a[i],a[j],b[j],b[i]),tone,smooth)

    def form(self, o, r):
        mesh=bpy.data.meshes.new('Iris | Copper locks and cloisonne')
        mesh.from_pydata(self.verts, [], self.faces)
        for label, col, metal, rough in [
            ('Burnished brass',(.87,.425,.105),.76,.262),
            ('Midnight lacquer',(.006,.049,.068),.43,.26),
            ('Pool enamel',(.013,.421,.429),.34,.208),
            ('Tourmaline fire',(.112,.806,.748),.24,.18),
            ('Copper silk',(.39,.045,.009),.02,.62),
        ][:max(self.slots)+1]:
            mat=bpy.data.materials.new('Iris | '+label)
            mat.use_nodes=True
            mat.diffuse_color=(*col,1)
            mat.metallic=metal
            mat.roughness=rough
            shader=mat.node_tree.nodes['Principled BSDF']
            shader.inputs['Base Color'].default_value=mat.diffuse_color
            shader.inputs['Metallic'].default_value=metal
            shader.inputs['Roughness'].default_value=rough
            if label=='Copper silk':
                silk(mat,shader)
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.array(self.slots,dtype=np.int32))
        mesh.polygons.foreach_set('use_smooth',np.array(self.smooth,dtype=bool))
        layer=mesh.uv_layers.new(name=o.data.uv_layers.active.name)
        loops=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get('vertex_index',loops)
        layer.data.foreach_set('uv',np.asarray(self.uv,dtype=np.float32)[loops].ravel())
        mesh.update()
        obj=bpy.data.objects.new('Iris | Copper and iris',mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent=r
        obj.matrix_world=o.matrix_world.copy()
        obj.vertex_groups.new(name='Head').add(list(range(len(self.verts))),1,'REPLACE')
        obj.modifiers.new('Iris | Head','ARMATURE').object=r
        return obj


def barrette(m):
    # The two curved rails sit at different depths on the existing temple.
    anchor=Vector((111.6,-146.7,1628))
    normal=Vector((.824,-.552,.12)).normalized()
    across=Vector((-normal.y,normal.x,0)).normalized()
    up=normal.cross(across)
    def xyz(x,y,z):
        return anchor + across*x + up*y + normal*z
    def flower(x,y,z):
        return xyz(x,y,z-.231*x)
    def polar(r,a,h):
        return flower(r*cos(a),r*sin(a),h)
    def bead(x,y,h,size,steps=8,stone=BRASS):
        prev=None
        for angle in (-.52,.18,.98):
            ring=[m.point(flower(x+size*cos(a)*cos(angle),y+size*sin(a)*cos(angle),
                                 h+size*sin(angle))) for a in np.arange(steps)*tau/steps]
            if prev:
                m.join(prev,ring,stone)
            prev=ring
        m.polygon(ring,stone)
    def thread(points,radius,metal=BRASS,sides=5,loop=False):
        prev=None
        for i,p in enumerate(points):
            tangent=(points[(i+1)%len(points) if loop else min(i+1,len(points)-1)] -
                     points[i-1 if loop else max(0,i-1)]).normalized()
            v=tangent.cross(normal).normalized()
            w=tangent.cross(v)
            rad=radius if not callable(radius) else radius(i/(len(points)-1))
            row=[m.point(p+(v*cos(a)+w*sin(a))*rad) for a in np.arange(sides)*tau/sides]
            if prev:
                m.join(prev,row,metal)
            else:
                first=row
            prev=row
        if loop:
            m.join(prev,first,metal)
        else:
            m.polygon(row,metal)
            m.polygon(first[::-1],metal)

    q=m.level
    for sign in (-1,1):
        # Half-oval cross section with a recessed enamel channel.
        def wing(t,bump=0,relief=0):
            x=sign*(16+(50 if sign<0 else 81)*t)
            y=(1.8-19.7*t if sign<0 else 1.8-31.8*t)+1.45*sin(t*pi)
            h=(3-2.2*t-12.6*t*t if sign<0 else -4.7-21*t-15.4*t*t)
            width=(10.7 if sign<0 else 11.1)*(1-.43*t)*(1-t**9)**.52+.08
            return xyz(x,y+bump*width,h+relief)
        old=None
        profile=[(-1,-2),(-.81,.6),(0,2.9),(.81,.6),(1,-2),(.84,-7),(-.84,-7)]
        if q:
            profile=[(-1,-3),(-.97,-.6),(-.83,1.1),(-.63,1.8),(-.56,1.15),
                     (0,2.4),(.56,1.15),(.63,1.8),(.83,1.1),(.97,-.6),(1,-3),(.8,-9),(-.8,-9)]
        for t in np.linspace(0,1,[7,16,24][q]):
            row=[m.point(wing(t,b,h)) for b,h in profile]
            if old:
                for j in range(len(profile)):
                    k=(j+1)%len(profile)
                    face=(old[j],row[j],row[k],old[k])
                    m.polygon(face if sign>0 else face[::-1],LACQUER if q and j in (4,5) else BRASS)
            old=row
        if q:
            ts=np.linspace(.10,.96,20 if q==2 else 12)
            thread([wing(t,.10*sin(t*pi*2),2.83) for t in ts],lambda t:.12+.58*sin(t*pi)**.5)
            for start,span in ([(.17,.36),(.45,.32),(.68,.23)] if sign>0 else [(.24,.36),(.52,.31)]):
                for s in (-1,1):
                    path=[wing(start+t*span,s*.47*sin(pi*t)+.05,2.4-.37*sin(pi*t))
                          for t in np.linspace(0,1,10 if q==2 else 6)]
                    thread(path,lambda t:.21+.27*sin(t*pi),sides=4)

    # Turned, scalloped backing, raised rims and enamel dial.
    n=(32,64,112)[q]
    def scallop(a):
        return .5+.5*cos(8*a)
    profiles=[(29.1,1.6,-10,BRASS),(30.4,2.3,.9,BRASS),(30.,2.4,4.4,BRASS),
              (28.5,2.4,5.6,BRASS),(27.4,2.1,5.5,BRASS),(26.8,1.7,5.1,LACQUER),
              (23.,.5,6.,LACQUER),(11.5,0,6.9,LACQUER),(7.,0,6.9,LACQUER)]
    if not q:
        profiles=[profiles[i] for i in (0,2,4,7)]
    prev=None
    for radius,wave,h,tone in profiles:
        row=[m.point(polar(radius+wave*scallop(a),a,h)) for a in np.arange(n)*tau/n]
        if prev:
            m.join(prev,row,tone)
        prev=row
    m.polygon(row,LACQUER)
    if q:
        for rad,height,radius in [(29.7,5.36,.62),(10.7,9.3,.72)]:
            thread([polar(rad+(2.26 if rad>20 else 0)*scallop(a),a,height)
                    for a in np.arange(n)*tau/n],radius,loop=True)
    for i in range(8):
        a=i*pi/4
        # Each folded petal has its own rising centre and a low dark throat.
        def petal(t,b,boost=0):
            d=8.8+t*(19.8 if i%2==0 else 17.8)
            w=(5.5 if i%2==0 else 5.3)*(.023+sin(pi*t)**.73)*(.63+.68*t)
            z=7.22+1.38*t+1.92*(1-abs(b)**1.4)*sin(pi*t)+boost
            return flower(cos(a)*d-sin(a)*w*b,sin(a)*d+cos(a)*w*b,z)
        prev=None
        profile=[-1,-.75,-.25,0,.25,.75,1] if q else [-1,0,1]
        ts=np.linspace(0,1,(5,9,15)[q])
        for j,t in enumerate(ts):
            row=[m.point(petal(t,b)) for b in profile]
            if prev:
                for k in range(len(row)-1):
                    tone=JADE
                    if q and k in (0,5):
                        tone=BRASS
                    elif k==(3 if q else 1) and t>.32:
                        tone=FIRE
                    m.polygon((prev[k],row[k],row[k+1],prev[k+1]),tone)
            prev=row
        if q:
            border=[petal(t,s,.2) for s in (1,-1) for t in (ts[:-1] if s==1 else ts[:0:-1])]
            thread(border,.57 if q==2 else .61,loop=True)
            if q==2:
                thread([petal(t,.02,.2) for t in np.linspace(.1,.91,13)],lambda t:.055+.33*(1-t))
        b=a+pi/8
        if q:
            bead(cos(b)*25.7,sin(b)*25.7,6.64,1.54,8 if q==2 else 6)
            for s in (-1,1):
                def scroll(t):
                    r=13.4+7.5*t-1.7*sin(2*pi*t)
                    phase=b+s*(.092*sin(pi*t)+.036*sin(2*pi*t))
                    return polar(r,phase,7.12+.47*sin(pi*t))
                thread([scroll(t) for t in np.linspace(0,1,16 if q==2 else 8)],.48,sides=4)
            if q==2:
                for offset,rad in [(-.086,.68),(.086,.68)]:
                    bead(cos(b+offset)*25.45,sin(b+offset)*25.45,6.25,rad,6)
                bead(cos(a)*29.1,sin(a)*29.1,6.12,.8,7,FIRE)

    # Faceted central stone with alternating crown facets and a metal seat.
    prev=None
    sides=12 if q else 8
    for radius,h,phase,tone in [(11.1,6.3,0,BRASS),(11.5,9.5,0,BRASS),(10.5,11,0,BRASS),
                                (9.1,11.,0,BRASS),(8.9,11.4,0,LACQUER),(7.,14.2,.5,JADE),
                                (4.6,15.,0,FIRE)]:
        row=[m.point(polar(radius,(i+phase)*tau/sides,h)) for i in range(sides)]
        if prev:
            if tone in (JADE,FIRE):
                for j in range(sides):
                    k=(j+1)%sides
                    m.polygon((prev[j],prev[k],row[j]),JADE if j%3 else FIRE,False)
                    m.polygon((row[j],prev[k],row[k]),tone if j%3 else JADE,False)
            else:
                m.join(prev,row,tone)
        prev=row
    m.polygon(row,JADE,False)
    if q:
        for a in np.arange(8)*pi/4:
            bead(9.42*cos(a),9.42*sin(a),11.05,.94,8 if q==2 else 6)
        for a in np.arange(4)*pi/2:
            apex=m.point(polar(0,a,16.05))
            point=m.point(polar(5.7 if sin(a)**2>.7 else 4.25,a,15.13))
            left=m.point(polar(1.48,a+pi/4,15.24))
            right=m.point(polar(1.48,a-pi/4,15.24))
            m.polygon((apex,right,point),BRASS,False)
            m.polygon((apex,point,left),BRASS,False)


def silk(mat,shader):
    """Bake the brush grain, edge shadows and broken satin glints into glTF base colour."""
    w,h=192,512
    y,x=np.mgrid[0:h,0:w]
    s=x/(w-1)
    t=y/(h-1)
    cols=[]
    for i in range(4):
        f=s*2-1+.024*np.sin(5*t+i)
        hot=.37+.078*i+.035*np.sin(f*3.7+i)+.008*np.sin(f*23)
        reflect=np.exp(-((t-hot)/.107)**2)
        flash=np.exp(-((t-hot+.03)/.04)**2)
        grain=.022*np.sin(53*f+.7*np.sin(t*7))+.013*np.sin(127*f)+.007*np.cos(244*f)
        body=(.94+.085*np.sin(pi*t)+grain-.155*abs(f)**3+.059*np.sin(f*5.2+.5)-
              .12*t**4-.08*np.exp(-((f-.48)/.06)**2))
        hair=np.multiply.outer(body,[(170,60,24),(152,48,16),(193,73,30),(164,56,20)][i])
        hair+=np.multiply.outer(reflect*(.61+.31*np.cos(f*4+.4)),(27,18,13))
        hair+=np.multiply.outer(flash*np.clip(.5+.46*np.sin(f*9)+.24*np.sin(f*19),0,1),(20,16,12))
        cols.append(hair)
    pixels=np.ones((h,w*4,4),np.float32)
    pixels[:,:,:3]=np.clip(np.concatenate(cols,axis=1)/255.,0,1)
    img=bpy.data.images.new('Iris_CopperSilk',width=w*4,height=h,alpha=False)
    img.pixels.foreach_set(pixels.ravel())
    img.update()
    img.pack()
    tx=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tx.image=img
    tx.location=(-400,380)
    mat.node_tree.links.new(tx.outputs['Color'],shader.inputs['Base Color'])
    shader.inputs['Specular IOR Level'].default_value=.11


def preview(o):
    """Apply the same production lighting to the new copper as to the original hair."""
    import ink
    for index,src in enumerate(o.data.materials):
        if src and src.name.startswith('Iris | Copper silk'):
            src.use_fake_user=True
            lit=ink.paint(src)
            lit.name='Iris | Printed copper'
            o.data.materials[index]=lit


def hair_surface(o):
    # Only intersect red hair. This prevents a tapered tip from following an eyelid
    # or jumping over the barrette when the camera-facing guide changes layers.
    mesh=o.data
    p=np.empty((len(mesh.vertices),3),dtype=np.float32)
    mesh.vertices.foreach_get('co',p.ravel())
    p*=1000.
    tri=np.empty((len(mesh.loop_triangles),3),dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    tri=tri[(p[tri,2]>1410).all(1)]
    image=next(n.image for n in mesh.materials[0].node_tree.nodes
               if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB')
    rgba=np.empty(len(image.pixels),dtype=np.float32)
    image.pixels.foreach_get(rgba)
    uv=np.empty((len(mesh.loops),2),dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    vi=np.empty(len(uv),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',vi)
    keep=p[vi,2]>1410
    ij=(uv[keep]*image.size).astype(int)%image.size
    pix=rgba.reshape((image.size[1],image.size[0],4))[ij[:,1],ij[:,0]]
    r,g,b=pix[:,:3].T
    hair=np.zeros(len(p),dtype=bool)
    hair[vi[keep]]=(r>g*1.85)&(r>b*2.1)&(r>.37)
    tri=tri[hair[tri].sum(1)>1]
    ids,cells=np.unique(tri.ravel(),return_inverse=True)
    return BVHTree.FromPolygons(p[ids].tolist(),cells.reshape((-1,3)).tolist(),all_triangles=True)


def bezier(points,t):
    a,b,c,d=np.asarray(points,dtype=float)
    t=t[:,None]
    return a*(1-t)**3+3*b*(1-t)**2*t+3*c*t*t*(1-t)+d*t**3


def blur(a,sigma):
    radius=int(3*sigma)+1
    kernel=np.exp(-.5*(np.arange(-radius,radius+1)/sigma)**2)
    kernel/=kernel.sum()
    return np.convolve(np.pad(a,(radius,radius),mode='edge'),kernel,mode='valid')


def locks(m,o):
    bvh=hair_surface(o)
    q=m.level
    up=Vector((0,0,1))
    origin=Vector((0,-46,0))
    # Guides are cubic arcs drawn in orthographic frames of the rest head.
    # Width denotes half width at the belly. The rails pass over these locks.
    front=[
        (0,9,[(8,1676),(30,1622),(23,1568),(-11,1529)]),
        (3,5,[(14,1670),(48,1619),(31,1565),(13,1541)]),
        (1,3.8,[(4,1672),(-12,1626),(6,1579),(-27,1538)]),
        (0,10,[(1,1675),(-21,1643),(-17,1573),(-61,1547)]),
        (3,6,[(-5,1674),(-51,1632),(-53,1593),(-70,1564)]),
        (0,7,[(16,1672),(42,1649),(58,1596),(68,1552)]),
        (0,8,[(6,1681),(-41,1698),(-115,1592),(-90,1522)]),
        (3,8,[(-43,1669),(-120,1607),(-107,1501),(-52,1489)]),
        (1,4.6,[(-80,1626),(-108,1585),(-100,1522),(-67,1497)]),
        (0,7,[(-102,1583),(-129,1508),(-84,1465),(-46,1445)]),
        (0,6,[(11,1680),(47,1696),(91,1631),(82,1559)]),
        (3,7,[(72,1632),(95,1573),(91,1514),(66,1479)]),
        (0,7,[(88,1595),(121,1516),(80,1461),(51,1427)]),
    ]
    sides=[
        (3,9,[(-22,1704),(22,1680),(45,1550),(16,1467)]),
        (0,9,[(-52,1709),(4,1678),(22,1543),(-8,1458)]),
        (1,6,[(-72,1707),(-10,1650),(-1,1528),(-36,1457)]),
        (0,8,[(-101,1686),(-52,1662),(-26,1540),(-61,1457)]),
        (3,6,[(-92,1669),(-41,1610),(-42,1529),(-72,1463)]),
        (0,6,[(-109,1660),(-73,1641),(-52,1531),(-85,1471)]),
    ]
    back=[]
    for j,x in enumerate([-84,-63,-43,-21,-4,20,42,64,84]):
        k=1 if x>0 else -1
        back.append(([3,0,1,0,3,0,0,3,0][j],8+3*cos(j*2.4),
                    [(x*.32,1697-abs(x)*.15),(x*.89+8*k,1660),
                     (x*1.26+5*k,1525),(x*.54+6*k,1463+abs(x)*.2)]))

    def strip(path,normals,width,sample,colour,stature,free=False):
        prev=None
        steps=3 if not q else (5 if width>3.6 else 3) if q==1 else (9 if width>3.6 else 5)
        for i,(p,n,t) in enumerate(zip(path,normals,sample)):
            tangent=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
            side=tangent.cross(n).normalized()
            n=side.cross(tangent).normalized()
            taper=.009+.991*(sin(pi*t)**.72)*(1.21-.53*t)
            row=[]
            for a in np.linspace(-1,1,steps):
                bow=(1-a*a)**.66
                lift=stature*taper*(bow-.22)+.11*(1-taper)
                if free:
                    lift=stature*taper*bow
                point=p+side*(width*taper*a)+n*lift
                row.append(m.point(point,((colour+.5+.489*a)/4,.012+.976*t)))
            if prev:
                m.join(prev,row,COPPER,closed=False)
            prev=row

    def family(angle,index,guide,offset,scale,colour,split):
        a=radians(angle)
        n=Vector((sin(a),-cos(a),0))
        u=Vector((cos(a),sin(a),0))
        tone,width,points=guide
        sub=scale<1
        count=(12,22,37)[q] if not sub else (9,16,28)[q]
        x=np.linspace(0,1,65)
        t=x if not sub else .056*split+x*(.94-.043*split)
        samples=bezier(points,t)
        if sub:
            deriv=np.gradient(samples,axis=0)
            across=np.column_stack((deriv[:,1],-deriv[:,0]))
            across/=np.linalg.norm(across,axis=1,keepdims=True)
            samples+=across*(offset*width*(.20+np.sin(pi*x)**.73)+split*(x-.48)*2.4)[:,None]
        rays=[origin+u*px+up*z for px,z in samples]
        depths=[]
        for ray in rays:
            hit=bvh.ray_cast(ray+n*285,-n,275)[3]
            depths.append(285-hit if hit else np.nan)
        depths=np.array(depths)
        valid=np.isfinite(depths)
        if not valid.any():
            return
        # Follow one lock continuously, ignoring jumps to an underlying layer.
        ids=np.flatnonzero(valid)
        breaks=(np.diff(ids)>1)|(np.abs(np.diff(depths[ids]))>8.5)
        segment=max(np.split(ids,np.flatnonzero(breaks)+1),key=len)
        start,end=segment[[0,-1]]
        if end-start<16:
            return
        depths=np.interp(x,x[segment],depths[segment])
        heights=blur(depths,2.35)
        for _ in range(3):
            heights=blur(np.clip(depths,heights-2.,heights+2.),1.95)
        heights=.68*heights+.32*depths
        ts=np.linspace(0,1,count)
        take=np.rint(np.linspace(start,end,count)).astype(int)
        path=[]; norms=[]
        for i in take:
            p=rays[i]+n*heights[i]
            loc,normal,_,_=bvh.find_nearest(p)
            if normal.dot(n)<.18:
                normal=n
            path.append(p)
            norms.append(normal)
        norms=[sum(norms[max(0,i-2):i+3],Vector()).normalized() for i in range(count)]
        for i,t in enumerate(ts):
            path[i]+=norms[i]*((.30 if sub else .07)*sin(t*pi)-.6*abs(2*t-1)**11)
        strip(path,norms,width*scale,ts,colour,(.98 if sub else .225*width)+.2)

    for az,group in [(0,front),(90,sides),(-90,[(c,w,[(-x,z) for x,z in pts]) for c,w,pts in sides]),(180,back)]:
        for j,guide in enumerate(group):
            c,w,pts=guide
            if q==0 and j%3==2:
                continue
            family(az,j,guide,0,1,c,0)
            if q and (q==2 or j%2==0):
                family(az,j,guide,1.03 if j%2 else -1.02,.244,2 if j%3 else 1,1)
            if q==2:
                family(az,j,guide,-.94 if j%2 else 1.12,.146,1 if j%3 else 2,2)

    # The open tips have an oval section all the way round. Both sides remain
    # visible in profile and during a turn, including with backface culling.
    tufts=[
        (3,4.6,[(-93,-165,1617),(-116,-177,1551),(-108,-171,1498),(-49,-160,1484)]),
        (0,4.3,[(85,-154,1584),(106,-161,1529),(82,-151,1495),(61,-147,1475)]),
        (0,3.8,[(10,-195,1653),(25,-231,1607),(11,-218,1554),(-23,-183,1527)]),
        (3,4.7,[(-21,-180,1659),(-52,-220,1610),(-51,-202,1569),(-71,-171,1542)]),
        (3,3.5,[(100,-126,1552),(117,-139,1496),(76,-133,1447),(49,-117,1423)]),
        (0,4.1,[(-101,-140,1555),(-117,-147,1507),(-90,-139,1468),(-51,-139,1442)]),
        (3,2.4,[(-114,-79,1620),(-148,-93,1573),(-168,-71,1541),(-149,-72,1503)]),
        (0,3.4,[(100,-65,1625),(158,-42,1531),(117,-60,1483),(87,-61,1452)]),
        (0,1.7,[(-3,-137,1682),(-20,-170,1724),(-83,-167,1664),(-91,-138,1637)]),
        (3,1.6,[(9,-146,1689),(37,-161,1722),(91,-148,1651),(93,-134,1633)]),
        (3,2.3,[(-12,-182,1657),(-26,-217,1639),(-11,-220,1570),(-42,-180,1545)]),
        (1,2.6,[(19,-176,1666),(62,-211,1613),(43,-205,1573),(28,-185,1545)]),
        (3,3.1,[(65,-162,1620),(91,-184,1595),(64,-171,1559),(72,-156,1532)]),
        (0,3.3,[(-78,-160,1578),(-87,-184,1539),(-79,-168,1501),(-56,-168,1491)]),
        (3,2.2,[(84,-130,1552),(103,-152,1511),(87,-142,1466),(53,-124,1434)]),
    ]
    for idx,(swatch,width,pts) in enumerate(tufts):
        if (not q and idx>7) or (q==1 and idx>12):
            continue
        for child in range(2 if q==2 and idx not in (4,5,6,7,8,9,13,14) else 1):
            ts=np.linspace(0,1,(10,22,32)[q])
            guide=bezier(pts,ts)
            sides=(4,6,10)[q] if not child else 5
            if child:
                guide[:,0]+=np.sin(ts*pi*.86)*(-1 if idx%2 else 1)*(width+1.9)
                guide[:,1]-=1.5*np.sin(pi*ts)
                guide[:,2]-=ts*ts*(3+idx%6)
            axis=Vector((0,-1,0))
            old=None
            for i,t in enumerate(ts):
                centre=Vector(guide[i])
                direction=Vector(guide[min(len(guide)-1,i+1)]-guide[max(i-1,0)]).normalized()
                across=direction.cross(axis).normalized()
                forward=direction.cross(across).normalized()
                shape=(.003+(sin(t*pi)**.74)*(1.39-.86*t))
                rad=(.59+.13*(idx%4) if child else width)*shape
                row=[]
                for a in np.arange(sides)*tau/sides:
                    p=centre+across*rad*cos(a)+forward*(.47*rad)*sin(a)
                    row.append(m.point(p,(((2 if child else swatch)+.5+.489*cos(a))/4,.012+.976*t)))
                if old:
                    m.join(old,row,COPPER)
                else:
                    m.polygon(row[::-1],COPPER)
                old=row
            m.polygon(old,COPPER)


def apply(o,r,tier):
    m=Relief(tier)
    barrette(m)
    locks(m,o)
    return m.form(o,r)
