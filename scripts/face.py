"""Iris's facial morphs, in the normalized coordinates used by studio.load."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.interpolate import poly_3d_calc


# Face measurements are in millimetres. Left and right refer to Iris's own sides.
EYES = (('Left', 39.7, 1), ('Right', -45.7, -1))
MOUTH_X, LIP_Z = -4.3, 1462.
# Half width, total opening, corner lift, jaw drop, projected lip depth.
LIPS = {
    'neutral': (13.2, .2, .3, 0, 0),
    'aa': (14.6, 18, 2., 7.1, .7),
    'ih': (18.4, 6., 2.8, 2., .1),
    'ou': (6.4, 8.7, .2, 2.5, 3.7),
    'ee': (18., 10., 3.4, 3.7, .5),
    'oh': (9.6, 16., .7, 5.9, 2.9),
    'happy': (18.1, 9.4, 6.8, 2.4, .1),
    'angry': (13.8, .8, -2.9, 0, .7),
    'sad': (11.8, .6, -3.9, .3, .7),
    'relaxed': (14.2, .25, 2.6, 0, 0),
    'surprised': (8.6, 12., .1, 4.5, 2.3),
}
GAZE = {'lookUp': (0., 4.1), 'lookDown': (0., -4.5),
        'lookLeft': (5.7, 0.), 'lookRight': (-5.7, 0.)}
KEYS = ('blinkLeft', 'blinkRight', *list(LIPS)[1:], *GAZE)


def ramp(x, lo, hi):
    t = np.clip((x-lo)/(hi-lo), 0., 1.)
    return t*t*(3.-2.*t)


def deform(points, name):
    """Map the original painted skin and the added contour vertices together."""
    x, y, z = points.T
    p = points.copy()
    dx, dy, dz = p.T
    if name in LIPS:
        width, opening, lift, jaw, protrude = LIPS[name]
        a, b = x-MOUTH_X, z-LIP_Z
        mask = ramp(-y, 131, 158) * ramp(abs(a), 43, 15) * ramp(abs(b), 37, 10)
        lip = mask * np.exp(-.5*(b/9.)**2)
        side = np.clip(a/13.2, -1., 1.)
        dx += (width-13.2)*side*lip
        dz += ((lift-.3)*side**2 - .26*(opening-.2))*lip
        dz -= jaw * ramp(b, -6, -22) * ramp(b, -55, -31) * ramp(abs(a), 58, 18) * ramp(-y, 112, 156)
        dy -= protrude*lip
        if name == 'happy':
            dz += 2.5*np.exp(-.5*(((abs(x+3.)-41)/17.)**2 + ((z-1491)/13.)**2))*ramp(-y,128,155)
    for eye, cx, sign in EYES:
        u, v = (x-cx)*sign, z-1520.
        outer = ramp(abs(u), 36, 21)
        # Exclude the hair in front of the painted lids and the rear of the skull.
        front = -162. + .22*u + .004*u*u - .28*v
        skin = ramp(abs(y-front), 16., 8.) * outer
        if name in GAZE:
            gx, gz = GAZE[name]
            gaze = ramp(abs(u), 24., 10.) * ramp(abs(v+2), 21., 12.) * skin
            dx += gx*gaze
            dz += gz*gaze
            dy += (.24*gx*sign - .23*gz)*gaze
        if name == 'blink'+eye or name in ('relaxed', 'happy'):
            close = .33 if name == 'relaxed' else 1.
            curve = (u/25.)**2
            level = 1514.6 + 3.6*curve
            if name == 'happy':
                level = 1522. - 7.*curve
            # The lower lid comes up to meet the descending upper lash line.
            shut = skin * ramp(v,-32.,-19.) * ramp(v,33.,21.) * close
            lash_line = .40*np.clip(v-13.5,0.,8.)
            dz += (level+lash_line-z)*shut
            dy += (-161.8 + .18*u + .005*u*u - y)*shut
        if name in ('happy', 'angry', 'sad', 'relaxed', 'surprised'):
            brow = ramp(v, 16, 27)*ramp(v, 45, 34)*skin
            tilt = np.clip(u/17.,-1.,1.)
            shift = {'happy': 2.0, 'angry': -4.6 + 6.0*tilt, 'sad': 1.-6.7*tilt,
                     'relaxed': -.5, 'surprised': 6.8}[name]
            dz += shift*brow
            lash = ramp(v,-4,11)*ramp(v,29,17)*skin
            if name == 'angry':
                dz += (-3.8 + 5.*tilt)*lash
            elif name == 'sad':
                dz += (-1.1 - 4.8*tilt)*lash
            elif name == 'surprised':
                dz += .26*v*skin*ramp(abs(v), 32., 15.)
    return p


def material(label, srgb):
    mat = bpy.data.materials.new('Iris | '+label)
    mat.use_nodes = True
    colour = tuple(((x/255.+.055)/1.055)**2.4 for x in srgb) + (1.,)
    mat.diffuse_color = colour
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = colour
    bsdf.inputs['Roughness'].default_value = .7
    bsdf.inputs['Specular IOR Level'].default_value = .12
    return mat


def face_surface(points, mesh):
    """Keep only the face triangles used to place the contours and transfer skinning."""
    keep = ((points[:,2]>1420) & (points[:,2]<1560) & (points[:,1]<-130)
            & (abs(points[:,0])<85))
    tri = np.empty((len(mesh.loop_triangles),3), dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', tri.ravel())
    tri = tri[keep[tri].all(axis=1)]
    ids, cells = np.unique(tri.ravel(), return_inverse=True)
    return ids, cells.reshape(-1,3).tolist()


def lip_grid(face, cells, name):
    bvh = BVHTree.FromPolygons(face.tolist(),cells,all_triangles=True)
    width, opening, lift, _, _ = LIPS[name]
    u = np.linspace(-.999,.999,25)
    t = np.array([-.5,-.44,-.28,-.19,.18,.33,.44,.5])[:,None]
    arc = (1-u*u)**(.5 if name in ('ou','oh','surprised') else .78)
    x = MOUTH_X + width*u + np.zeros_like(t)
    z = LIP_Z + lift*u*u + (t*arc-.26)*opening
    y = np.array([bvh.ray_cast((a,-240,b), (0,1,0))[0][1]
                  for a,b in zip(x.ravel(),z.ravel())]).reshape(x.shape)
    y -= 1.05 + arc*1.1 if opening > .4 else -.12
    return np.column_stack((x.ravel(),y.ravel(),z.ravel()))


def lash_grid(name):
    """A tapered lash covers the compressed painted iris at full lid closure."""
    grids = []
    for eye, cx, sign in EYES:
        closed = name in ('happy','blink'+eye)
        t = np.linspace(-.999,.999,25)
        u = sign*22.5*t
        level = 1522.-7.*(u/25.)**2 if name == 'happy' else 1514.6+3.6*(u/25.)**2
        depth = -161.8+.18*u+.005*u*u+(-1.45 if closed else 13.)
        height = (1.-t*t)**.58 * (1.95 if closed else .03)
        for edge in (-1.,1.):
            grids.append(np.column_stack((cx+22.5*t,depth,level+.5+edge*height)))
    return np.vstack(grids)


def transfer_weights(obj, part, points, cells, ids, neutral):
    """Interpolate the original Head/Neck split so the mouth follows head turns."""
    if not len(obj.vertex_groups):
        return
    bvh = BVHTree.FromPolygons(points.tolist(),cells,all_triangles=True)
    groups = {}
    for i,point in enumerate(neutral):
        loc,_,idx,_ = bvh.find_nearest(point)
        tri = cells[idx]
        weights = poly_3d_calc([Vector(points[j]) for j in tri],loc)
        for j,ratio in zip(tri,weights):
            for g in obj.data.vertices[int(ids[j])].groups:
                if g.group not in groups:
                    groups[g.group] = part.vertex_groups.new(name=obj.vertex_groups[g.group].name)
                groups[g.group].add([i],float(ratio*g.weight),'ADD')


def add_details(obj, neutral, points, cells, ids):
    faces, indices = [], []
    for row, swatch in enumerate([0, 2, 2, 1, 1, 3, 0]):
        for i in range(row*25, row*25+24):
            faces.append((i,i+1,i+26,i+25))
            indices.append(swatch)
    for start in (200,250):
        for i in range(start,start+24):
            faces.append((i,i+1,i+26,i+25))
            indices.append(4)
    mesh = bpy.data.meshes.new('Iris facial details')
    mesh.from_pydata(neutral*.001, [], faces)
    mesh.uv_layers.new(name=obj.data.uv_layers.active.name)
    mesh.materials.append(material('Lip line', (149,57,59)))
    mesh.materials.append(material('Oral cavity', (94,25,46)))
    mesh.materials.append(material('Tongue', (229,102,119)))
    mesh.materials.append(material('Teeth', (254,235,213)))
    mesh.materials.append(material('Lashes', (54,24,20)))
    for f, colour in zip(mesh.polygons, indices):
        f.material_index = colour
        f.use_smooth = True
    for loop in mesh.loops:
        j,i = divmod(loop.vertex_index,25)
        mesh.uv_layers.active.data[loop.index].uv = (i/24,j/11)
    part = bpy.data.objects.new('Iris facial details', mesh)
    bpy.context.collection.objects.link(part)
    part.matrix_world = obj.matrix_world
    transfer_weights(obj,part,points,cells,ids,neutral)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    part.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()


def add_expressions(obj):
    """Append the morphs once, preserving the rig, original UVs, and body weights."""
    mesh = obj.data
    if mesh.shape_keys and all(n in mesh.shape_keys.key_blocks for n in KEYS):
        return obj
    base = np.empty((len(mesh.vertices),3),dtype=np.float32)
    mesh.vertices.foreach_get('co',base.ravel())
    mm = base*1000.
    head = np.flatnonzero((mm[:,2]>1400) & (mm[:,1]<-105) & (abs(mm[:,0])<90.))
    ids,cells = face_surface(mm,mesh)
    region = np.searchsorted(head,ids)
    closed_lips = lip_grid(mm[ids],cells,'neutral')
    neutral = np.vstack((closed_lips,lash_grid('neutral')))
    add_details(obj,neutral,mm[ids],cells,ids)
    coords = np.empty((len(obj.data.vertices),3),dtype=np.float32)
    obj.shape_key_add(name='Basis', from_mix=False)
    for name in KEYS:
        key = obj.shape_key_add(name=name, from_mix=False)
        key.value = 0.0
        coords[:len(mm)] = base
        pose = deform(mm[head],name)
        coords[head] = pose*.001
        lips = lip_grid(pose[region],cells,name) if name in LIPS else closed_lips
        coords[len(mm):] = np.vstack((lips,lash_grid(name)))*.001
        key.data.foreach_set('co',coords.ravel())
    obj.data.update()
    return obj
