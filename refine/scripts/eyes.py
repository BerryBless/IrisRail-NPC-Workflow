"""Paint Iris Bell in model space. The planar atlas follows the original skinned triangles."""
import bpy
import numpy as np
import face

X0, Z0, SPAN = -99., 1408., 192.
LABEL = 'Iris | Celadon portrait'


def ease(a,b,x):
    t = np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def wash(canvas,weight,rgb):
    canvas += (np.asarray(rgb,dtype=np.float32)-canvas)*weight[...,None]


def light(x,z,a,b,w,h):
    return np.exp(-((x-a)/w)**2-((z-b)/h)**2)


def dot(x,z,a,b,w,h):
    return ease(1.06,.94,((x-a)/w)**2+((z-b)/h)**2)


def stroke(canvas,x,z,start,bend,end,width,colour,fade=.97):
    """Draw a brush lifted to a point at the end of a quadratic arc."""
    t = np.linspace(0,1,64,dtype=np.float32)
    arc = np.outer((1-t)**2,start)+np.outer(2*t*(1-t),bend)+np.outer(t*t,end)
    if start[0] > end[0]:
        arc,t = arc[::-1],t[::-1]
    mid = np.interp(x,*arc.T).astype(np.float32)
    radius = width * (1-np.interp(x,arc[:,0],t).astype(np.float32))**.75
    in_bounds = (x >= arc[0,0]) & (x <= arc[-1,0])
    wash(canvas,fade*in_bounds*ease(.13,-.06,abs(z-mid)-radius),colour)


def iris(canvas,aperture,u,v,sign):
    # Dark upper vault, luminous pool at the bottom and a fine double limbal ring.
    x,y = (u+.75)*sign/13.25, (v+1.)/16.1
    r = np.hypot(x,y)
    angle = np.arctan2(y,x)
    disk = aperture*ease(1.008,.994,r)
    inside = disk*ease(.935,.872,r)
    wash(canvas,disk,(23,25,53))
    wash(canvas,disk*ease(.997,.955,r)*ease(.0,-.9,y),(17,65,95))
    wash(canvas,inside,(21,41,87))
    wash(canvas,inside*ease(.69,-.29,y),(12,136,169))
    wash(canvas,inside*ease(.08,-.87,y),(85,243,224))
    wash(canvas,inside*ease(.49,.84,r)*ease(-.7,.4,y)*.72,(26,50,94))
    # Interleaved radial strands. Each terminates at a slightly different radius.
    wave = angle + .032*np.sin(11*angle+7*r)+.023*np.sin(17*angle-4*r)
    rays = .5+.5*np.cos(57*wave+np.sin(37*angle))
    veins = .5+.5*np.sin(91*angle+2*np.sin(13*angle+3*r))
    edge = .78+.075*np.sin(21*angle)+.037*np.cos(47*angle)
    fibers = inside*ease(.37,.52,r)*ease(edge+.07,edge-.13,r)
    wash(canvas,fibers*(.28*rays**3+.12*veins**4),(29,57,113))
    wash(canvas,fibers*(.33*(1-rays)**4+.2*(1-veins)**6),(135,255,235))
    wash(canvas,inside*light(x,y,0,-.7,.57,.21)*.66,(175,255,219))
    wash(canvas,inside*ease(.037,.009,abs(r-.845))*ease(-.38,-.82,y)*.88,(202,255,218))
    wash(canvas,inside*ease(.018,.005,abs(r-.955))*.46,(126,245,233))
    # Sapphire pupil with a scalloped turquoise rim.
    p = np.hypot(x/.409,(y-.087)/.52)
    contour = p+.036*np.sin(17*angle)+.022*np.sin(29*angle)
    wash(canvas,inside*ease(1.40,.97,p)*.86,(15,70,105))
    wash(canvas,inside*ease(.092,.005,abs(contour-1.077))*.72,(101,225,206))
    wash(canvas,inside*ease(1.02,.956,p),(18,24,54))
    wash(canvas,inside*ease(.95,.63,p)*ease(.31,-.48,y),(34,59,105))
    wash(canvas,inside*ease(.032,.006,abs(p-.88))*ease(.04,-.31,y)*.84,(41,173,191))
    # Corneal reflections share a light source on the camera's left.
    wash(canvas,disk*light(x,y,-.44,.44,.48,.24)*.48,(127,197,250))
    wash(canvas,disk*light(x,y,.55,.29,.24,.075)*.35,(163,214,255))
    wash(canvas,disk*dot(x,y,-.43,.38,.19,.152),(255,255,246))
    wash(canvas,disk*dot(x,y,-.22,.234,.061,.051),(229,255,253))
    wash(canvas,disk*dot(x,y,-.63,.09,.037,.055)*.91,(173,251,255))
    wash(canvas,disk*dot(x,y,.47,-.51,.063,.055),(253,254,221))
    wash(canvas,disk*dot(x,y,.55,-.38,.03,.026),(246,255,248))
    star = np.sqrt(abs(x-.62)/.162)+np.sqrt(abs(y+.25)/.19)
    wash(canvas,disk*ease(1.05,.96,star),(255,248,204))
    for a,b,w in [(-.42,-.58,.028),(-.32,-.66,.04),(-.244,-.57,.017),
                  (.2,-.74,.02),(.34,-.79,.022),(-.7,-.26,.026)]:
        wash(canvas,disk*dot(x,y,a,b,w,.9*w)*.91,(248,255,222))


def eye(canvas,u,v,sign):
    t = np.clip(u/24.,-1.,1.)
    arch = np.maximum(1.-t*t,0.)**.74
    upper = 3.25+10.3*arch+1.45*t+1.4*t*arch
    lower = 3.25-18.2*arch+1.45*t+1.1*t*arch
    width = ease(24.1,23.9,abs(u))
    aperture = width*ease(-.12,.12,v-lower)*ease(.14,-.14,v-upper)
    wash(canvas,.32*light(u,v,3,13,23,11),(180,91,81))
    wash(canvas,.17*light(u,v,4,-9,24,9),(220,107,104))
    wash(canvas,.24*width*arch*light(u,v,0,lower-1.4,24,1.9),(222,134,127))
    wash(canvas,.86*width*arch*ease(.43,.14,abs(v-lower+.7)),(255,234,209))
    wash(canvas,aperture,(255,249,240))
    wash(canvas,aperture*ease(11,24,abs(u))*.56,(242,192,182))
    wash(canvas,aperture*ease(-.64,.52,t)*.21,(210,232,244))
    wash(canvas,aperture*ease(8.5,2.,upper-v)*.49,(155,153,181))
    wash(canvas,aperture*ease(4.,3.5,upper-v)*.41,(133,124,155))
    iris(canvas,aperture,u,v,sign)
    # A warm broken waterline, tapering to the inner canthus.
    band = width*ease(.14,-.07,abs(v-lower)-(.10+.53*ease(.25,1.,t))*arch**.35)
    wash(canvas,band*(.54+.46*ease(.28,.86,t)),(107,47,57))
    wash(canvas,band*ease(.36,.79,t),(55,27,40))
    wash(canvas,aperture*light(u,v,-22.,2.,2.1,2.3)*.67,(227,133,134))
    line = (1.1+2.2*arch+1.5*ease(-.26,.75,t))*ease(-1.,-.76,t)
    black = (43,22,32)
    lash = width*ease(-.2,.06,v-upper+.74)*ease(.14,-.11,v-upper-line)
    wash(canvas,lash,black)
    wash(canvas,lash*ease(-.46,-1.,t)*.84,(119,47,42))
    wash(canvas,lash*light(u,v,5,upper+line-.51,14,.34)*.64,(147,64,49))
    wash(canvas,lash*light(u,v,7,upper+line-1.3,8,.21)*.52,(181,91,58))
    stroke(canvas,u,v,(17,11.8),(24,4.8),(29,10.2),2.3,black)
    stroke(canvas,u,v,(18.4,11.5),(24.8,9.7),(27.8,13.6),1.26,black)
    stroke(canvas,u,v,(11.8,15.6),(18,15.8),(20,18.3),1.05,black)
    stroke(canvas,u,v,(21.1,7.95),(25,3.44),(28.3,5.0),1.58,black)
    stroke(canvas,u,v,(19.8,-2.3),(23.2,-3.8),(24.8,-3.1),.49,(92,41,49))
    stroke(canvas,u,v,(17.,-5.8),(19.4,-7.0),(20.5,-6.8),.39,(92,41,49))
    # A lifted fold and a fine swept brow with a softly tinted root.
    fold = upper+line+2.35
    wash(canvas,ease(.37,.08,abs(v-fold))*arch*width*.67,(160,78,58))
    wash(canvas,ease(.72,.14,abs(v-fold-.94))*arch*width*.46,(255,230,199))
    q = (u+1.)/21.7
    taper = np.maximum(0,1-q*q)**.74
    brow = 31.4-4.1*q*q-.85*q
    rad = (1.32-.63*q)*taper
    brow_mask = ease(.21,-.12,abs(v-brow)-rad)*(abs(q)<1.)
    wash(canvas,brow_mask,(107,50,43))
    wash(canvas,brow_mask*ease(.4,-1,q)*.39,(186,99,58))
    wash(canvas,brow_mask*ease(.18,.03,abs(v-brow-.4*rad))*.33,(225,132,80))


def paint_atlas(size):
    tex = np.empty((size,size,4),np.float32)
    tex[:,:,3] = 1.
    rgb = tex[:,:,:3]
    rgb[:] = (248,213,185)
    xx = X0+(np.arange(size,dtype=np.float32)+.5)*SPAN/size
    zz = Z0+(np.arange(size,dtype=np.float32)+.5)*SPAN/size
    x,z = xx[None,:]+3.,zz[:,None]
    # Warm cheek planes and cool reflected light around the jaw.
    wash(rgb,.59*ease(42,78,abs(x))*ease(1540,1450,z),(234,165,150))
    wash(rgb,.33*ease(1464,1426,z)*ease(6,46,abs(x)),(211,138,134))
    wash(rgb,.52*light(x,z,0,1510,53,82),(255,225,198))
    wash(rgb,.31*light(x,z,0,1545,81,28),(255,235,206))
    wash(rgb,.39*light(abs(x),z,45,1493,22,11),(254,141,140))
    wash(rgb,.16*light(abs(x),z,44,1493,33,21),(254,153,146))
    wash(rgb,.33*light(x,z,0,1487,8.2,5.4),(233,125,119))
    wash(rgb,.93*light(x,z,-.6,1490.6,1.53,.78),(255,248,228))
    wash(rgb,.58*light(x,z,-.22,1494.2,1.18,2.54),(255,240,216))
    wash(rgb,.54*light(x,z,-1.7,1484.9,1.79,.87),(184,82,70))
    for _,cx,sign in face.EYES:
        sx = slice(*np.searchsorted(xx,(cx-36,cx+36)))
        sz = slice(*np.searchsorted(zz,(1481,1559)))
        u,v = (xx[None,sx]-cx)*sign, zz[sz,None]-1520.
        field = rgb[sz,sx]
        for j in range(4):
            wash(field,.30*light(u+.45*(v+27),v,.2+2.2*j,-27.-.41*j,.36,1.46),(215,96,97))
        wash(field,.82*dot(u,v,-4,-24.8,.84,.43),(255,243,210))
        wash(field,.78*dot(u,v,-5.6,-25,.36,.26),(255,242,208))
        eye(field,u,v,sign)
    # The painted closed lip rests directly under face.py's animated mouth insert.
    sx = slice(*np.searchsorted(xx,(-31,23)))
    sz = slice(*np.searchsorted(zz,(1444,1476)))
    lip = rgb[sz,sx]
    a,b = xx[None,sx]-face.MOUTH_X, zz[sz,None]-face.LIP_Z
    t = a/13.2
    bow = .3*t*t-.27+.29*np.exp(-((abs(a)-3)/2.4)**2)
    wash(lip,.49*light(a,b,0,-.52,10.7,3.4),(231,116,120))
    wash(lip,.38*light(a,b,0,-1.6,6.5,1.41),(239,120,125))
    wash(lip,.56*light(a,b,0,bow,12.4,.87),(163,60,67))
    wash(lip,ease(13.6,12.,abs(a))*ease(.54,.15,abs(b-bow))*.94,(144,54,61))
    wash(lip,.58*light(abs(a),b,12.7,.33,1,.97),(158,55,64))
    wash(lip,.9*light(a,b,-1.5,-1.96,2.21,.41),(255,233,206))
    wash(lip,.8*light(a,b,1.4,-2.,.54,.32),(255,232,204))
    rgb /= 255.
    return tex


def feather(tex,coords,idx,selected,original_uv,original):
    """Sample the unchanged neighbouring surface only along the new atlas seam.

    Distances run over the selected triangles, so a lock crossing in front of the
    brow cannot cut a hole in it. The source stays packed and is never written to.
    """
    size = len(tex)
    cells = idx[selected]
    distance = np.full(len(coords),8.,np.float32)
    outside = np.ones(len(idx),bool)
    outside[selected] = False
    distance[idx[outside]] = 0.
    a = cells.ravel()
    b = np.roll(cells,-1,axis=1).ravel()
    lengths = np.linalg.norm(coords[a]-coords[b],axis=1)
    for _ in range(12):
        np.minimum.at(distance,a,distance[b]+lengths)
        np.minimum.at(distance,b,distance[a]+lengths)
    border = selected[distance[cells].min(axis=1)<7.]
    triangles = idx[border]
    screen = (coords[triangles][:,:,(0,2)]-[X0,Z0])*(size/SPAN)-.5
    start = np.floor(screen.min(axis=1)-1).astype(np.int32)
    dims = np.ceil(screen.max(axis=1)+2).astype(np.int32)-start
    count = dims.prod(axis=1)
    height,width = original.shape[:2]
    for j in range(0,len(triangles),256):
        block = slice(j,j+256)
        n = count[block]
        tri = np.repeat(np.arange(j,j+len(n)),n)
        local = np.arange(len(tri))-(np.cumsum(n)-n)[tri-j]
        px = start[tri,0]+local%dims[tri,0]
        py = start[tri,1]+local//dims[tri,0]
        A,B,C = screen[block].transpose(1,0,2)
        m = np.stack((B-A,C-A),axis=2)
        delta = np.column_stack((px,py))-screen[tri,0]
        inv = np.linalg.pinv(m)[tri-j]
        f,g = np.einsum('ijk,ik->ij',inv,delta).T
        w = np.column_stack((1-f-g,f,g))
        keep = (w.min(axis=1)>=-.07)&(px>=0)&(py>=0)&(px<size)&(py<size)
        tri,px,py,w = tri[keep],px[keep],py[keep],w[keep]
        w = np.clip(w,0,1)
        w /= np.sum(w,axis=1)[:,None]
        d = np.einsum('ij,ij->i',distance[triangles[tri]],w)
        uv = np.einsum('ijk,ij->ik',original_uv[border[tri]],w)
        sx,sy = (uv*[width,height]-.5).T
        x1,y1 = np.floor(sx).astype(int),np.floor(sy).astype(int)
        fx,fy = (sx-x1)[:,None],(sy-y1)[:,None]
        x2,y2 = (x1+1)%width,(y1+1)%height
        x1,y1 = x1%width,y1%height
        top = original[y1,x1,:3]*(1-fx)+original[y1,x2,:3]*fx
        bottom = original[y2,x1,:3]*(1-fx)+original[y2,x2,:3]*fx
        source = top*(1-fy)+bottom*fy
        alpha = ease(0,6.,d)
        # Preserve the new lash and lip ink right up to the silhouette.
        ax = X0+(px+.5)*SPAN/size
        az = Z0+(py+.5)*SPAN/size
        y = np.einsum('ij,ij->i',coords[triangles[tri],1],w)
        for _,cx,sign in face.EYES:
            u,v = (ax-cx)*sign,az-1520.
            depth = -162.+.22*u+.004*u*u-.28*v-.48*np.maximum(v-10.,0.)
            lid = ease(35.,31.,u)*ease(-29.,-24.,u)*ease(25.,19.,abs(v))*ease(14.,10.,abs(y-depth))
            brow = ease(26.,21.,abs(u))*ease(40.,35.,v)*ease(15.,21.,v)
            brow *= ease(12.,8.,abs(y-depth))*ease(.42,.61,source[:,1]/np.maximum(.02,source[:,0]))
            alpha = np.maximum(alpha,np.maximum(lid,brow))
        alpha = np.maximum(alpha,ease(20,10,abs(ax+3))*ease(50.,32.,abs(az-1481)))
        tex[py,px,:3] = source+(tex[py,px,:3]-source)*alpha[:,None]


def assign_skin(obj,tex):
    """Identify the front skin using source swatches, excluding fringe and side locks."""
    mesh = obj.data
    coords = np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',coords.ravel())
    coords *= 1000
    loops = np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',loops)
    if len(loops)!=len(mesh.polygons)*3:
        raise ValueError('Run eyes.apply on the triangulated bound mesh before adding details')
    idx = loops.reshape(-1,3)
    centers = coords[idx].mean(axis=1)
    x,y,z = centers.T
    normals = np.empty((len(idx),3),np.float32)
    mesh.polygons.foreach_get('normal',normals.ravel())
    front = (abs(x+3)<79)&(y<-132)&(z>1434)&(z<1565)
    front &= (normals[:,1]<-.16) | (z>1500) | ((abs(x+3.)<19)&(z>1460))
    candidates = np.flatnonzero(front)
    uv = np.empty((len(loops),2),np.float32)
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    sample = uv.reshape(-1,3,2)[candidates].mean(axis=1)
    src = next(n.image for n in mesh.materials[0].node_tree.nodes
               if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB')
    pixels = np.empty(len(src.pixels),np.float32)
    src.pixels.foreach_get(pixels)
    width,height = src.size
    i,j = (sample*(width,height)).astype(int).T
    r,g,b,_ = pixels.reshape(height,width,4)[j%height,i%width].T
    # Image.pixels gives the source PNG's encoded swatches for this packed image.
    hair = (r>.4)&((g<.73*r)|(b<.53*r))
    hair &= ~((abs(x[candidates]+4)<25)&(abs(z[candidates]-1476)<24))
    for _,cx,sign in face.EYES:
        u = (x[candidates]-cx)*sign
        v = z[candidates]-1520.
        depth = -162.+.22*u+.004*u*u-.28*v-.48*np.maximum(v-10.,0.)
        eyelid = (u>-28.)&(u<33.5)&(v<22)&(v>-18)&(abs(y[candidates]-depth)<10.)
        brow = (abs(u)<26)&(v>=18)&(v<39)&(abs(y[candidates]-depth)<10.)&(g>.45*r)
        hair &= ~(eyelid|brow)
        # Reject folded-back fringe surfaces projecting on top of the face.
        hair |= (u>17)&(u<43)&(v>-22)&(v<22)&(y[candidates]<depth-10.)
        hair |= (u>19)&(u<45)&(normals[candidates,0]*sign<-.55)&(r>.47)&(g<.68*r)
        hair |= (abs(u)<23)&(v>18)&(v<41)&(y[candidates]<depth-5.)&(g<.73*r)
    selected = candidates[~hair]
    feather(tex,coords,idx,selected,uv.reshape(-1,3,2),pixels.reshape(height,width,4))
    uvs = (coords[idx[selected]][:,:,(0,2)]-[X0,Z0])/SPAN
    uv.reshape(-1,3,2)[selected] = uvs
    mesh.uv_layers.active.data.foreach_set('uv',uv.ravel())
    material = np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get('material_index',material)
    material[selected] = len(mesh.materials)-1
    mesh.polygons.foreach_set('material_index',material)
    mesh.update()


def apply(o,tier):
    """Assign a packed, glTF-compatible base colour to the original face triangles."""
    if LABEL in o.data.materials:
        return o.data.materials[LABEL]
    size = {'Hero':2048,'Studio':2048,'NPC':1024}[tier]
    tex = paint_atlas(size)
    mat = bpy.data.materials.new(LABEL)
    o.data.materials.append(mat)
    assign_skin(o,tex)
    image = bpy.data.images.new('Celadon | '+tier,width=size,height=size,alpha=False)
    image.colorspace_settings.name = 'sRGB'
    image.pixels.foreach_set(tex.ravel())
    image.update()
    image.pack()
    mat.use_nodes = True
    tree = mat.node_tree
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    node.location = (-360,280)
    node.label = 'Painted portrait, local XZ'
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .78
    bsdf.inputs['Specular IOR Level'].default_value = .1
    tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
    return mat


def finish(o):
    """Keep brows and cheek highlights from stretching when the eyelids close."""
    keys = o.data.shape_keys.key_blocks
    base = np.empty((len(o.data.vertices),3),np.float32)
    keys['Basis'].data.foreach_get('co',base.ravel())
    triangles = np.empty(len(o.data.polygons),np.int32)
    o.data.polygons.foreach_get('material_index',triangles)
    loops = np.empty(len(o.data.loops),np.int32)
    counts = np.empty(len(triangles),np.int32)
    o.data.loops.foreach_get('vertex_index',loops)
    o.data.polygons.foreach_get('loop_total',counts)
    slots = np.repeat(triangles,counts)
    skin = np.zeros(len(base),bool)
    skin[loops[(slots==o.data.materials.find(LABEL))|(slots==0)]] = True
    region = np.flatnonzero(skin&(base[:,1]<-.105)&(base[:,2]>1.482)&(base[:,2]<1.57)&(abs(base[:,0])<.09))
    x,y,z = (base[region]*1000.).T
    v = z-1520.
    for name in ('blinkLeft','blinkRight','happy','relaxed'):
        key = keys[name]
        pose = np.empty_like(base)
        key.data.foreach_get('co',pose.ravel())
        moved = pose[region]-base[region]
        upper = ease(21.,27.,v)
        lower = ease(-17.,-27.,v)
        keep = 1-upper-lower
        offset = moved*keep[:,None]
        if name in ('happy','relaxed'):
            for _,cx,sign in face.EYES:
                u = (x-cx)*sign
                brow = ease(32,19,abs(u))*ease(48,36,v)*upper
                brow *= ease(14.,9.,abs(y-(-162.+.22*u+.004*u*u-.28*v-.48*np.maximum(v-10.,0.))))
                offset[:,2] += (.002 if name=='happy' else -.0005)*brow
            if name=='happy':
                offset[:,2] += lower*.0025*np.exp(-.5*(((abs(x+3.)-41)/17.)**2+((z-1491)/13.)**2))*ease(128,155,-y)
        below = v < -33.
        offset[below] = moved[below]
        pose[region] = base[region]+offset
        key.data.foreach_set('co',pose.ravel())
    o.data.update()
