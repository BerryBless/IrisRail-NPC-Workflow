"""Read the actual GLB, open it in a clean scene and inspect the skinned result."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
import vrm
report={}
for name in ['NPC','Hero','Studio','Bell']:
    f=OUT/('Iris_'+name+('.vrm' if name=='Bell' else '.glb'))
    d,blob=vrm.read_glb(f)
    count={m['name']:sum(d['accessors'][p['indices']]['count']//3 for p in m['primitives']) for m in d['meshes']}
    keys=next(m.get('extras',{}).get('targetNames') for m in d['meshes'] if m.get('extras',{}).get('targetNames'))
    data=dict(triangles=sum(count.values()),byMesh=count,bytes=f.stat().st_size,joints=len(d['skins'][0]['joints']),expressions=keys,clips=[a.get('name') for a in d.get('animations',[])],primitives=sum(len(m['primitives']) for m in d['meshes']))
    report[name]=data
    if name=='Bell':
        v=d['extensions']['VRMC_vrm'];data.update(humanoid=len(v['humanoid']['humanBones']),preset=list(v['expressions']['preset']),meta=v['meta']);continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    o=max((x for x in bpy.context.scene.objects if x.type=='MESH'),key=lambda x:len(x.data.vertices))
    assert o.find_armature() and len(o.data.shape_keys.key_blocks)==17
    s=setup()
    data['textures']={im.name:list(im.size) for im in bpy.data.images if im.type=='IMAGE'}
    data['unweighted']=sum(not any(g.weight>0 for g in v.groups) for x in s.objects if x.type=='MESH' and x.find_armature() for v in x.data.vertices)
    data['examples']=[]
    for frame in ([1,42,68] if name!='Studio' else [1]):
        s.frame_set(frame)
        arm=o.find_armature()
        data['examples'].append(dict(frame=frame,hand=[round(x,5) for x in arm.matrix_world@arm.pose.bones['LeftHand'].head],face={k.name:round(k.value,4) for k in o.data.shape_keys.key_blocks[1:] if k.value>.001}))
        if frame==42 or name=='Studio':shot('07_'+name+'_glb',12,.861,1.96,800,1000,x=.04)
    print('READBACK',name,data,flush=True)
(ROOT/'logs'/'results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
