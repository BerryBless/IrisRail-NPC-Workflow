import bpy, bmesh
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parents[1]/'stages/Hero_mesh.blend'))
o=bpy.data.objects['Hero']
bm=bmesh.new();bm.from_mesh(o.data)
pool={v for v in bm.verts if v.co.z<.16}
while pool:
    part=set(); todo=[pool.pop()]
    while todo:
        v=todo.pop();part.add(v)
        for e in v.link_edges:
            w=e.other_vert(v)
            if w in pool:todo.append(w);pool.remove(w)
    if len(part)>50:print('foot',len(part),min(v.co.x for v in part),max(v.co.x for v in part))
for i in range(0,120,5):
    vs=[v.co.x for v in bm.verts if abs(v.co.z*1000-i)<2.5 and -.01<v.co.x<.024]
    if vs: print(i,len(vs),sorted({round(x*1000) for x in vs}))
