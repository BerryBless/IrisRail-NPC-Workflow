import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Iris_Hero.blend'))
s=bpy.context.scene;s.cycles.samples=3;s.cycles.use_denoising=True;s.cycles.max_bounces=1;s.render.use_persistent_data=True
dest=SH/'motion';dest.mkdir(exist_ok=True)
for f in range(1,97):
    if '--resume' in sys.argv and (dest/('%04d.png'%f)).is_file():continue
    s.frame_set(f)
    u=(1-cos(2*pi*(f-1)/95))/2
    shot('motion/%04d'%f, -14+u*26,.91+u*.404,1.92-u*.944,800,1000,.05+.05*u,0,1+u*2)
