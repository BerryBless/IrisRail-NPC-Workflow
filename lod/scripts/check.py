"""Read exported GLBs, compare animation samples and reopen the optimized model in Blender."""
import bpy,numpy as np,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R.parent/'scripts')]
import vrm,studio
studio.SH=R/'shots'
def read(f):
    d,blob=vrm.read_glb(f)
    prim=[p for m in d['meshes'] for p in m['primitives']]
    joints=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
    keys=next(m['extras']['targetNames'] for m in d['meshes'] if m.get('extras',{}).get('targetNames'))
    def values(index):
        acc=d['accessors'][index];v=d['bufferViews'][acc['bufferView']]
        assert acc['componentType']==5126 and 'sparse' not in acc
        n={'SCALAR':1,'VEC3':3,'VEC4':4}[acc['type']]
        return np.frombuffer(blob,dtype='<f4',count=n*acc['count'],offset=v.get('byteOffset',0)+acc.get('byteOffset',0)).copy()
    channels={}
    for action in d['animations']:
        for c in action['channels']:
            t=c['target'];p=t['path'];b=d['nodes'][t['node']]['name'] if p!='weights' else 'face'
            if b not in joints and b!='face':continue
            sam=action['samplers'][c['sampler']]
            channels[b,p]=(values(sam['input']),values(sam['output']))
    return dict(triangles=sum(d['accessors'][p['indices']]['count']//3 for p in prim),bytes=f.stat().st_size,primitives=len(prim),jointNames=joints,keys=keys,clips=[a['name'] for a in d['animations']]),channels
f=R/'release'/'Iris_NPC.glb'
hero,h=read(R.parent/'refine'/'release'/'Iris_Hero.glb')
npc,n=read(f)
assert hero['keys']==npc['keys'] and hero['jointNames']==npc['jointNames']
assert h.keys()==n.keys() and ('face','weights') in n
tmax=max(float(np.max(np.abs(h[k][0]-n[k][0]))) for k in h)
vmax=max(float(np.max(np.abs(h[k][1]-n[k][1]))) for k in h)
report=dict(hero=hero,npc=npc,matchedChannels=len(h),maxKeyTimeDifference=tmax,maxChannelDifference=vmax,faceFrames=len(n['face','weights'][0]))
print('CHANNELS',len(n),tmax,vmax,report['faceFrames'],flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
s=studio.setup()
controls={b.custom_shape for a in s.objects if a.type=='ARMATURE' for b in a.pose.bones if b.custom_shape}
report['importerControls']=[dict(name=ob.name,vertices=len(ob.data.vertices),triangles=len(ob.data.loop_triangles)) for ob in controls if ob.type=='MESH']
meshes=[o for o in s.objects if o.type=='MESH' and o not in controls]
report['assetMeshes']=[dict(name=ob.name,triangles=len(ob.data.loop_triangles)) for ob in meshes]
assert len(meshes)==2 and all(ob.find_armature() for ob in meshes)
o=max(meshes,key=lambda o:len(o.data.vertices));r=o.find_armature()
report['unweighted']=sum(not any(g.weight>0 for g in v.groups) for x in meshes for v in x.data.vertices)
report['maxInfluences']=max(sum(g.weight>0 for g in v.groups) for x in meshes for v in x.data.vertices)
report['textures']={im.name:list(im.size) for im in bpy.data.images if im.type=='IMAGE'}
report['reimportTriangles']=sum(len(x.data.loop_triangles) for x in meshes)
report['frames']=[]
for frame in (1,19,33,42,49,68,83,96):
    s.frame_set(frame)
    active={k.name:round(k.value,5) for k in o.data.shape_keys.key_blocks[1:] if k.value>.001}
    report['frames'].append(dict(frame=frame,keys=active,hand=list(r.matrix_world@r.pose.bones['LeftHand'].head)))
    if frame==42:studio.shot('GLB_42',10,.861,1.902,900,1125,x=.038)
    if frame in (19,68):studio.shot('GLB_'+str(frame),5,1.47,.57,750,800,x=.01,y=-.065)
print('READBACK',report['unweighted'],report['maxInfluences'],report['reimportTriangles'],flush=True)
(R/'readback.json').write_text(json.dumps(report,indent=2),encoding='utf8')
assert report['reimportTriangles']==npc['triangles'] and report['unweighted']==0 and report['maxInfluences']<=4
