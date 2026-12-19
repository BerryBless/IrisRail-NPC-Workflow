import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
from ink import sky
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
assert 'FINISHED' in bpy.ops.import_scene.vrm(filepath=str(OUT/'Iris_Bell.vrm'),use_addon_preferences=False,extract_textures_into_folder=False,enable_mtoon_outline_preview=False)
r=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
o=max((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
v=r.data.vrm_addon_extension.vrm1
print('HUMANOID',v.humanoid.human_bones.head.node.bone_name)
for n in ['aa','blink','happy','look_left']:
    exp=getattr(v.expressions.preset,n)
    print('EXPRESSION',n,[(e.node.mesh_object_name,e.index,e.weight) for e in exp.morph_target_binds],flush=True)
s=setup();sky()
shot('06_VRM_rest',0,.862,1.96,900,1080)
for name in ['aa','blink','happy','look_left']:
    exp=getattr(v.expressions.preset,name)
    exp.preview=1;bpy.context.view_layer.update()
    print('ACTUAL',name,[(k.name,k.value) for k in o.data.shape_keys.key_blocks[1:] if k.value>.001],flush=True)
    shot('06_VRM_'+name,4,1.47,.56,720,780)
    exp.preview=0;bpy.context.view_layer.update()
