import bpy
from math import pi,cos,sin
def brooch(o,high):
    n=48 if high else 16
    vertices=[];faces=[];slots=[]
    # Turned bezel, inlaid stone and a raised eight-point railway star.
    rings=[(1,.154), (1.04,.165), (1,.171),(.95,.173),(.85,.1735),(.81,.171),(.794,.174),(.65,.178),(.42,.180),(.0,.182)]
    for i,(rho,depth) in enumerate(rings[:-1]):
        for j in range(n):
            a=2*pi*j/n
            vertices.append((.0001+rho*.024*cos(a),-depth,1.366+rho*.028*sin(a)))
            if i:
                v=(i-1)*n+j;w=(i-1)*n+(j+1)%n
                faces.append((v,w,w+n,v+n));slots.append([0,0,0,0,1,1,2,2][i-1])
    c=len(vertices);vertices.append((.0001,-.182,1.366))
    for j in range(n):faces.append((c,c-n+j,c-n+(j+1)%n));slots.append(2)
    center=len(vertices);vertices.append((.0001,-.184,1.366))
    for i in range(16):
        a=pi*i/8;rad=.014 if not i%4 else .008 if not i%2 else .0031
        vertices.append((.0001+.83*rad*cos(a),-.1826,1.366+rad*sin(a)))
        faces.append((center,center+i+1,center+(i+1)%16+1));slots.append(0)
    m=bpy.data.meshes.new('North star');m.from_pydata(vertices,[],faces)
    for name,col,metal,rough in [('Vermeil',(.74,.36,.084,1),.74,.26),('Inlay',(.009,.066,.089,1),.45,.38),('Apatite',(.003,.33,.367,1),.36,.26)]:
        mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=col
        bs=mat.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=col;bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
        m.materials.append(mat)
    for p,idx in zip(m.polygons,slots):p.material_index=idx;p.use_smooth=(idx==2)
    gem=bpy.data.objects.new('Iris | Railway badge',m);bpy.context.collection.objects.link(gem)
    gem.vertex_groups.new(name='Spine2').add(list(range(len(vertices))),1,'REPLACE')
    bpy.ops.object.select_all(action='DESELECT');gem.select_set(True);o.select_set(True)
    bpy.context.view_layer.objects.active=o;bpy.ops.object.join()
