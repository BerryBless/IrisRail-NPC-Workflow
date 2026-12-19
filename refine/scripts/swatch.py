"""Pack the constant metal, leather and enamel surfaces into a tiny shared PBR atlas."""
import bpy,numpy as np,math
def collapse(ob):
    mesh=ob.data
    rows=[]
    for i,m in enumerate(mesh.materials):
        if not m:continue
        if m.node_tree and any(n.type=='TEX_IMAGE' and n.image for n in m.node_tree.nodes):continue
        shader=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.node_tree else None
        if shader:
            get=lambda k:shader.inputs[k].default_value
            color=get('Base Color')[:3];metal=get('Metallic');rough=get('Roughness')
            emission=np.array(get('Emission Color')[:3])*get('Emission Strength')
        else:
            color=m.diffuse_color[:3];metal=m.metallic;rough=m.roughness;emission=np.zeros(3)
        rows.append((i,color,(1,rough,metal),emission))
    if len(rows)<2:return
    n=math.ceil(math.sqrt(len(rows)));tile=32;size=n*tile
    paint=np.ones((3,size,size,4),dtype=np.float32)
    paint[2,:,:,:3]=0
    uv=mesh.uv_layers.active or mesh.uv_layers.new(name='UVMap')
    max_light=max(1.,max(max(v[3]) for v in rows))
    for j,(idx,color,rm,emission) in enumerate(rows):
        a,b=j%n,j//n
        for layer,k in enumerate([color,rm,emission/max_light]):paint[layer,b*tile:(b+1)*tile,a*tile:(a+1)*tile,:3]=k
    m=bpy.data.materials.new(ob.name+' | enamel atlas');m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get('Principled BSDF')
    for i,tag in enumerate(['Trim','Metal','Lamp']):
        if i==2 and not np.any(paint[2,:,:,:3]):continue
        im=bpy.data.images.new(ob.name+' '+tag,size,size,alpha=False)
        im.colorspace_settings.name='Non-Color' if i==1 else 'sRGB'
        im.pixels.foreach_set(paint[i].ravel());im.update();im.pack()
        tex=nodes.new('ShaderNodeTexImage');tex.image=im;tex.location=(-700,300-i*300)
        if i==0:links.new(tex.outputs[0],bs.inputs['Base Color'])
        if i==1:
            split=nodes.new('ShaderNodeSeparateColor');split.location=(-380,50);links.new(tex.outputs[0],split.inputs[0])
            links.new(split.outputs[1],bs.inputs['Roughness']);links.new(split.outputs[2],bs.inputs['Metallic'])
        if i==2:
            links.new(tex.outputs[0],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=max_light
    lookup={v[0]:((j%n+.5)/n,(j//n+.5)/n) for j,v in enumerate(rows)}
    mesh.materials.append(m)
    for p in mesh.polygons:
        spot=lookup.get(p.material_index)
        if spot:
            for i in p.loop_indices:uv.data[i].uv=spot
            p.material_index=len(mesh.materials)-1
    for i in sorted(lookup,reverse=True):mesh.materials.pop(index=i)
    print('PALETTE',ob.name,len(rows),len(mesh.materials),flush=True)
