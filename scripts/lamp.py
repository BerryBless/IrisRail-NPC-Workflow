"""Iris Rail's reversible signal lamp. Run with blender -b -t 4 -P lamp.py."""
import math
from pathlib import Path
from datetime import datetime

import bpy
from mathutils import Vector


TAU = math.tau
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
UP = (X, Y, Z)
FRONT = (X, Z, -Y)
BACK = (-X, Z, Y)


def _materials():
    # Linear base colour, metalness, roughness, optional emissive radiance.
    palette = {
        "ink": ((.005, .011, .017), .63, .33),
        "teal": ((.009, .072, .079), .52, .23),
        "edge": ((.018, .152, .155), .46, .25),
        "old": ((.176, .068, .024), .82, .38),
        "gold": ((.535, .264, .077), .83, .285),
        "polish": ((.85, .51, .188), .78, .2),
        "hide": ((.076, .021, .012), .04, .51),
        "seam": ((.25, .068, .025), .15, .39),
        "sea": ((.002, .15, .175), .31, .14, (.003, .42, .39), .58),
        "aqua": ((.006, .43, .48), .18, .15, (.009, .93, .83), 1.45),
        "ice": ((.06, .68, .64), .09, .16, (.25, 1., .9), 2.9),
        "claret": ((.21, .005, .014), .28, .19, (.52, .005, .003), .24),
        "ruby": ((.62, .014, .015), .16, .14, (1., .017, .007), 1.42),
    }
    result = {}
    for key, (rgb, metallic, roughness, *light) in palette.items():
        name = 'IR.Lantern.' + key
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = bpy.data.materials.new(name)
            mat.use_nodes = True
            mat.diffuse_color = (*rgb, 1)
            mat.metallic, mat.roughness = metallic, roughness
            bsdf = mat.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Base Color'].default_value = (*rgb, 1)
            bsdf.inputs['Metallic'].default_value = metallic
            bsdf.inputs['Roughness'].default_value = roughness
            if light:
                bsdf.inputs['Emission Color'].default_value = (*light[0], 1)
                bsdf.inputs['Emission Strength'].default_value = light[1]
        result[key] = mat
    return result


def _ring(n):
    return [(math.cos(TAU*i/n), math.sin(TAU*i/n)) for i in range(n)]


class _Metalwork:
    """Millimetre drawings become a single, transform-free mesh in metres."""
    def __init__(self, high):
        self.high = high
        self.vertices, self.faces, self.finish, self.smooth = [], [], [], []

    def loop(self, points):
        start = len(self.vertices)
        self.vertices.extend(tuple(p * .001) for p in points)
        return list(range(start, len(self.vertices)))

    def face(self, ids, finish, smooth=False):
        self.faces.append(ids)
        self.finish.append(finish)
        self.smooth.append(smooth)

    def shell(self, sections, smooth=True):
        # Each section supplies its own perimeter and the material up to the next.
        previous = None
        for points, finish in sections:
            row = self.loop(points)
            if previous is None:
                self.face(row[::-1], finish)
            else:
                for j in range(len(row)):
                    self.face((previous[j-1], previous[j], row[j], row[j-1]), prev_mat, smooth)
            previous, prev_mat = row, finish
        self.face(previous, prev_mat)

    def turn(self, center, basis, profile, n):
        u, v, w = basis
        directions = [u*a + v*b for a, b in _ring(n)]
        self.shell((([Vector(center) + w*h + d*r for d in directions], mat)
                    for h, r, mat in profile))

    def stamp(self, center, basis, outline, thick, mat):
        # Outward face follows the local XY drawing. Flat inlays on the game mesh.
        u, v, w = basis
        pts = [Vector(center) + u*a + v*b for a, b in outline]
        if sum((a.cross(b)).dot(w) for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
            pts.reverse()
        if thick == 0:
            self.face(self.loop(pts), mat)
        else:
            self.shell([(pts, mat), ([p+w*thick for p in pts], mat)], False)

    def body(self):
        hi = self.high
        # Z, half-width, half-depth, corner radius, finish above the bead.
        rows = [
            (-120, 48, 38, 10, "old"), (-117, 53, 42, 11, "gold"),
            (-112, 53, 42, 11, "teal"), (-106, 50, 40, 10, "gold"),
            (-101, 51, 40, 10, "old"), (-97, 47, 37, 8, "teal"),
            (8, 47, 37, 8, "gold"), (12, 50, 40, 10, "teal"),
            (17, 53, 42, 11, "gold"), (21, 53, 42, 11, "teal"),
            (32, 35, 30, 15, "gold"), (34, 34, 29, 15, "old"),
        ]
        if hi:
            rows.extend([
                (-118.4, 51.6, 41, 11, "polish"), (-115, 53.2, 42.3, 11, "polish"),
                (-113.8, 53.1, 42.15, 11, "old"), (-111, 51, 40.7, 10, "ink"),
                (-109.7, 50, 40, 10, "teal"), (-107, 49.7, 39.8, 10, "polish"),
                (-104, 51.3, 40.4, 10, "polish"), (-102.8, 51.3, 40.4, 10, "gold"),
                (-99.6, 49.6, 39, 9, "ink"), (-98.7, 48, 38, 9, "gold"),
                (-94.5, 47.2, 37.2, 8, "gold"), (-93.5, 47.2, 37.2, 8, "teal"),
                (5.7, 47, 37, 8, "polish"), (6.6, 47.1, 37.1, 8, "old"),
                (9, 49.6, 39.6, 9, "polish"), (10.4, 50.2, 40.2, 10, "gold"),
                (11.5, 50.2, 40.2, 10, "old"), (14.6, 50, 40, 10, "ink"),
                (16, 51, 41, 10, "old"), (18, 53.5, 42.5, 11, "polish"),
                (19.3, 53.5, 42.5, 11, "gold"), (22, 52, 41, 11, "old"),
                (23.3, 48, 39, 11, "teal"), (29, 42, 34, 12, "edge"),
                (30, 39.5, 32, 13, "teal"), (31.3, 36.2, 31, 14, "old"),
            ])
        steps = 5 if hi else 1
        sections = []
        for z, a, b, r, mat in sorted(rows):
            pts = []
            for k, (sx, sy) in enumerate(((1,1), (-1,1), (-1,-1), (1,-1))):
                for i in range(steps+1):
                    t = (k+i/steps)*math.pi/2
                    pts.append(Vector((sx*(a-r)+r*math.cos(t), sy*(b-r)+r*math.sin(t), z)))
            sections.append((pts, mat))
        self.shell(sections, False)
        chimney = [(33, 28, "gold"), (37, 28, "ink"), (47, 25, "gold"),
                   (49, 31, "gold"), (52, 31, "teal"), (58, 17, "gold"),
                   (59, 11, "gold")]
        if hi:
            chimney.extend([(34.4, 29, "polish"), (35.4, 29, "gold"), (36.7, 28, "old"),
                            (38, 25, "ink"), (46.7, 25, "old"), (48.7, 31, "polish"),
                            (50.5, 31.4, "polish"), (51.4, 31.4, "gold"), (53, 28, "edge"),
                            (54.2, 26, "teal"), (56, 22, "teal"), (58.6, 15, "polish")])
        self.turn((0,0,0), UP, sorted(chimney), 56 if hi else 12)
        for k in range(16 if hi else 10):
            a = TAU*k/(16 if hi else 10)
            d = X*math.cos(a) + Y*math.sin(a)
            self.stamp(d*(24.8 if hi else 27) + Z*42, (Z.cross(d), Z, d),
                       [(-1.45,-5), (1.45,-5), (1.45,5), (-1.45,5)], 2.2 if hi else 0, "gold")
        self.handle()

    def handle(self):
        hi = self.high
        for s in (-1, 1):
            pivot = [(45, 9, "old"), (54, 9, "gold"), (57.5, 6, "gold")]
            if hi:
                pivot.extend([(49, 10.5, "polish"), (50.5, 10.5, "gold"), (52, 8, "ink"),
                              (53.4, 8, "gold"), (55.4, 8, "polish"), (56, 6, "old"),
                              (56.4, 4.5, "gold"), (57.1, 4.5, "polish")])
            basis = (Y*s, Z, X*s)
            self.turn((0,0,8), basis, sorted(pivot), 32 if hi else 8)
            if hi:
                self.stamp(X*(s*57.55)+Z*8, basis, [(-3,-.5),(3,-.5),(3,.5),(-3,.5)], .1, "old")
        steps = 10 if hi else 2
        arch = [(-51.5, 8), (-51.5, 79)]
        for i in range(steps+1):
            a = math.pi-i*math.pi/(2*steps)
            arch.append((-32+19.5*math.cos(a), 93.5+19.5*math.sin(a)))
        arch += [(-x, z) for x, z in reversed(arch)]
        path = [X*x + Z*z for x, z in arch]
        sections = []
        for i, p in enumerate(path):
            tangent = (path[min(len(path)-1, i+1)] - path[max(0,i-1)]).normalized()
            normal = Y.cross(tangent)
            sections.append(([p+normal*(a*3.05)+Y*(b*3.85) for a,b in _ring(12 if hi else 6)], "gold"))
        self.shell(sections)
        grip = [(-33, 5.2, "polish"), (-29, 7, "hide"), (-24, 6.6, "hide"),
                (24, 6.6, "hide"), (29, 7, "polish"), (33, 5.2, "gold")]
        if hi:
            grip.extend([(-32, 6.4, "old"), (-30, 6.4, "gold"), (30, 6.4, "old"), (32, 6.4, "gold")])
            for k in range(-5, 6):
                grip.extend([(k*4.2-.4, 6.65, "seam"), (k*4.2+.1, 6.75, "hide"),
                             (k*4.2+.5, 6.66, "hide")])
            for s in (-1,1):
                for height in (20, 75):
                    self.turn((s*51.5,0,height), UP, [(0,3.9,"old"), (1,4.6,"polish"),
                              (2.4,4.6,"gold"), (3,4,"gold")], 16)
        self.turn((0,0,113), (Y,Z,X), sorted(grip), 28 if hi else 8)

    def optics(self):
        for front, basis in ((True, FRONT), (False, BACK)):
            hi = self.high
            dark, mid, bright = ("sea","aqua","ice") if front else ("claret","ruby","ruby")
            center = Z*(-44)
            bezel = [(34, 42, "old"), (40, 44, "gold"), (45, 41, "teal"),
                     (49, 39, "polish"), (51, 34.7, "ink"), (50, 32.6, dark)]
            lens = [(53, 29, mid), (58, 21, mid), (62.35, 11, bright)]
            if not front and not hi:
                bezel = [(34, 41, "old"), (41, 42, "gold"), (46, 37, "ink"), (45.5, 33, dark)]
                lens = [(53, 28, mid), (62.35, 14, bright)]
            if hi:
                bezel = [(34, 42, "old"), (37.5, 44, "gold"), (38.1, 44.8, "polish"),
                         (39.3, 44.8, "gold"), (40, 44, "old"), (40.6, 42.5, "ink"),
                         (41.5, 42.5, "gold"), (42.4, 43, "polish"), (43.5, 43, "gold"),
                         (44.5, 41.5, "old"), (45.2, 41, "teal"), (48, 40, "edge"),
                         (48.8, 39.6, "gold"), (49.6, 40, "polish"), (51, 40, "gold"),
                         (52, 39, "gold"), (52.6, 36.3, "polish"), (52.25, 35, "old"),
                         (51, 34.5, "ink"), (50, 33, dark)]
                lens = [(51.6, 31.8, dark), (53.4,30.4,mid), (54.1,29.1,dark),
                        (53.4,28.2,dark), (54.6,27.6,mid), (55.5,25.2,mid),
                        (56,23.7,dark), (55.5,22.9,mid), (56.8,22,mid), (57.8,19.1,mid),
                        (58,18.2,dark), (57.7,17.6,mid), (59,16.6,mid), (59.75,14,mid),
                        (60,13.2,dark), (59.4,12.3,mid), (60.6,11,bright), (61.5,8,bright),
                        (62.2,4,bright), (62.35,1.7,bright)]
            scale = 1 if front else .77
            self.turn(center, basis, [(35+(h-35)*scale, r, m) for h,r,m in bezel+lens],
                      72 if hi else (16 if front else 12))
            if hi:
                u,v,w = basis
                for i in range(12):
                    a = TAU*(i+.5)/12
                    pos = center + (u*math.cos(a)+v*math.sin(a))*37.8 + w*(35+17.1*scale)
                    self.turn(pos, basis, [(-.2,1.18,"old"), (.32,1.16,"polish"), (.78,.8,"gold")], 10)
            # The projecting hood distinguishes the forward signal in silhouette.
            if front:
                rows = []
                steps = 40 if hi else 6
                for i in range(steps+1):
                    a = (i/steps-.5)*2.32
                    d = Z*math.cos(a) + X*math.sin(a)
                    extent = 53 + 14*math.cos(a*1.35)
                    rows.append(([center+basis[2]*h+d*r for h,r in
                                  [(42,44.1),(extent,44.6),(extent,43.5),(42,42.7)]], "gold"))
                self.shell(rows, False)

    def crest(self, origin, basis, scale):
        u,v,w = basis
        hi = self.high
        def piece(outline, z, col, amount=.62):
            self.stamp(origin+w*z, basis, [(a*scale,b*scale) for a,b in outline],
                       amount if hi else 0, col)
        for sign in (-1, 1):
            for row in range(3):
                shape = [(4,-2.2-row*2.05), (7.3+row*.3,1.3-row*2.6),
                         (27-row*4.6,7.1-row*4.9), (24-row*4.6,3.7-row*4.6),
                         (21-row*4.6,2.4-row*4.4)]
                piece([(a*sign,b) for a,b in shape], 0, "polish" if row == 0 else "gold")
        piece([(0,9),(2,3),(6,1),(2,-2),(0,-9),(-2,-2),(-6,1),(-2,3)], .18, "polish")
        piece([(0,4),(2,1),(0,-3),(-2,1)], .93, "sea")

    def details(self):
        hi = self.high
        for s in (-1,1):
            basis = (Y*s, Z, X*s)
            panel = [(-24,-38),(24,-38),(28,-34),(28,34),(24,38),(-24,38),(-28,34),(-28,-34)]
            self.stamp(X*(47*s)+Z*(-46), basis, panel, 1.2 if hi else .65, "old")
            self.stamp(X*(48.1*s if hi else 47.8*s)+Z*(-46), basis,
                       [(a*.952,b*.965) for a,b in panel], .45 if hi else 0, "teal")
            for i in range(5):
                z = -19-i*6.3
                center = X*((48.6 if hi else 47.9)*s) + Z*z
                w = 17 if i in (0,4) else 20
                self.stamp(center, basis, [(-w,-2),(w,-2),(w,2),(-w,2)], .26 if hi else 0, "ink")
                if hi:
                    self.stamp(center+basis[2]*.32, basis, [(-w-1,0),(w+1,0),(w,1.7),(-w,1.7)], 2.1, "gold")
                    self.stamp(center+basis[2]*2.45, basis, [(-w,.2),(w,.2),(w,.66),(-w,.66)], .12, "polish")
            self.crest(X*((48.7 if hi else 48.05)*s)-Z*64, basis, .86)
            for face in (-1,1):
                pos = Vector((s*43.85, face*33.85, -98))
                self.turn(pos, UP, [(0,3.4,"gold"),(107,3.4,"gold")], 12 if hi else 4)
                if hi:
                    for h in (2, 97):
                        self.turn(pos+Z*h, UP, [(0,4,"old"),(1.5,4.5,"polish"),
                                  (3,4.5,"gold"),(5,4,"gold"),(7,3.65,"old")], 16)
            if hi:
                for y in (-23.2,23.2):
                    for z in (-79,-13):
                        self.turn(X*(48.5*s)+Y*y+Z*z, basis,
                                  [(0,1.6,"old"),(.55,1.6,"gold"),(1.1,1.2,"polish"),(1.4,.5,"gold")],12)
        for basis in (FRONT, BACK):
            u,v,w = basis
            self.crest(w*40.6-Z*106.7, basis, .64)
            for s in (-1,1):
                for h in (-86,-3):
                    pos = w*37.17 + u*(s*35) + Z*h
                    if hi:
                        self.turn(pos, basis, [(-.4,3,"old"),(.5,3,"gold"),(1,2.7,"polish"),
                                  (1.5,2.35,"gold"),(1.9,1.7,"gold")], 16)
                        self.stamp(pos+w*1.92, basis, [(-1.5,-.27),(1.5,-.27),(1.5,.27),(-1.5,.27)],.12,"old")
                    else:
                        self.stamp(pos,basis,[(a*2.95,b*2.95) for a,b in _ring(6)],0,"gold")
            if hi:
                # Engraved sunburst along the upper corners of the lens housing.
                for sign in (-1,1):
                    for k in range(3):
                        center = w*37.14 + u*(sign*(21+4.1*k)) - Z*(1+3*k)
                        self.stamp(center, basis, [(0,-2),(1.2,0),(0,2),(-1.2,0)], .8, "gold")

    def build(self, stage):
        self.body()
        if stage >= 2:
            self.optics()
        if stage >= 3:
            self.details()
        mesh = bpy.data.meshes.new("IR_SignalLamp_" + ("Hero" if self.high else "Game"))
        mesh.from_pydata(self.vertices, [], self.faces)
        palette = _materials()
        used = list(dict.fromkeys(self.finish))
        for key in used:
            mesh.materials.append(palette[key])
        indices = {key: i for i,key in enumerate(used)}
        mesh.polygons.foreach_set("material_index", [indices[key] for key in self.finish])
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def build_lamp(high=True, stage=3):
    """Return one mesh. Local grip at (0,0,.113), front -Y, height .240 m."""
    return _Metalwork(high).build(stage)


def _studio():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_x, scene.render.resolution_y = 864, 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    world = bpy.data.worlds.new("Ink studio")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.11,.145,.19,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .48
    # Roll the floor up behind both viewing angles to keep a continuous backdrop.
    rings = [(.48,-.1201)] + [(.48+.3*math.sin(i*math.pi/32), .1799-.3*math.cos(i*math.pi/32))
                                for i in range(1,17)] + [(.78,.8)]
    points = [(a*r,b*r,h) for r,h in rings for a,b in _ring(96)]
    faces = [tuple(range(96))]
    for row in range(len(rings)-1):
        for i in range(96):
            a,b = row*96+i, row*96+(i+1)%96
            faces.append((a,a+96,b+96,b))
    floor = bpy.data.meshes.new('Cove')
    floor.from_pydata(points, [], faces)
    floor.polygons.foreach_set('use_smooth', [True]*len(faces))
    scene.collection.objects.link(bpy.data.objects.new('Ink cyclorama',floor))
    slate = bpy.data.materials.new("Studio slate")
    slate.use_nodes = True
    slate.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.012,.019,.033,1)
    floor.materials.append(slate)
    for name, pos, power, hue, size, height in [
        ('Overhead silk', (-.28,-.29,.37), 4.5, (1,.84,.66), .22, .42),
        ('Silver card', (.33,-.14,.14), 2.65, (.64,.85,1), .115, .36),
        ('Hot edge', (.09,.215,.29), 6.2, (1,.68,.39), .17, .21),
        ('Blue strip', (-.22,.08,.085), 1.15, (.31,.67,1), .085, .26),
    ]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy, data.color, data.shape = power, hue, 'RECTANGLE'
        data.size, data.size_y = size, height
        light = bpy.data.objects.new(name,data)
        scene.collection.objects.link(light)
        light.location = pos
        light.rotation_euler = (-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam = bpy.data.objects.new('Optics study',bpy.data.cameras.new('Portrait'))
    scene.collection.objects.link(cam)
    cam.data.lens = 70
    cam.data.clip_start = .005
    scene.camera = cam
    return scene


def _stages():
    dest = Path(__file__).resolve().parents[1] / 'lamp_stages'
    if dest.exists() and any(dest.iterdir()):
        dest = dest / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    dest.mkdir(exist_ok=True, parents=True)
    for stage, hi, name in ((1,True,'01_body'), (2,True,'02_optics'),
                            (3,True,'03_winged_signal'), (3,False,'04_game')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = _studio()
        obj = build_lamp(hi, stage)
        bpy.context.view_layer.update()
        obj.data.calc_loop_triangles()
        print("IRIS_LAMP",name,len(obj.data.loop_triangles),"triangles",tuple(round(x,5) for x in obj.dimensions),flush=True)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for suffix, pos in [('',(.313,-.489,.143))] + ([('_ruby',(-.359,.459,.122))] if stage == 3 and hi else []):
            scene.camera.location = pos
            scene.camera.rotation_euler = (Vector((0,0,-.005))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath = str(dest / (name+suffix+'.png'))
            if not suffix:
                bpy.ops.wm.save_as_mainfile(filepath=str(dest / (name+'.blend')),compress=True)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    _stages()
