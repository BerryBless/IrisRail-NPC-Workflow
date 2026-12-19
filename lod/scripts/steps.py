"""Take real wireframe samples between saved reduction stages, without changing those stages."""
import json,sys,bpy,math
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from optimize import collapse,collect,read,np,coords
from photo import configure,wire,shot
out=R/'shots'/'samples';out.mkdir(exist_ok=True)
for start,end,limits in [('trim','mid',(205000,28600,9200)),('mid','low',(83800,13000,3650)),('low','npc',(37500,7300,1950))]:
    if '--' in sys.argv and start not in sys.argv[sys.argv.index('--')+1:]:continue
    bpy.ops.wm.open_mainfile(filepath=str(R/'stages'/(start+'.blend')))
    scene=configure();scene.frame_set(42);scene.cycles.samples=5;scene.cycles.use_denoising=False
    objs=[bpy.data.objects[n] for n in ('NPC','Iris | detail','Bell | Signal lamp')]
    body=objs[0];mix=[k.value for k in body.data.shape_keys.key_blocks[1:]]
    body.shape_key_clear()
    original=[ob.data for ob in objs]
    src=[len(m.loop_triangles) for m in original]
    lamp=wire();samples=[]
    for m in original:
        for i in range(len(m.materials)):m.materials[i]=lamp
    for j in range(1,9):
        tag='samples/'+end+'_%02d'%j
        for i,(ob,mesh) in enumerate(zip(objs,original)):
            ob.data=mesh.copy()
            goal=round(src[i]*(limits[i]/src[i])**(j/9))
            collapse(ob,goal)
        pos=coords(body)
        for k,value in enumerate(mix):
            if value:pos+=value*read(body.data.attributes['morph%02d'%k].data,'vector',3,np.float32)
        body.data.vertices.foreach_set('co',pos.ravel());body.data.update()
        sample=collect(tag,*objs)
        shot(tag+'_wire',10,1.372,.812,960,1024,x=.046,y=-.09)
        samples.append(sample)
        for ob,mesh in zip(objs,original):
            work=ob.data;ob.data=mesh
            if not work.users:bpy.data.meshes.remove(work)
    (out/(end+'.json')).write_text(json.dumps(samples,indent=2),encoding='utf8')
