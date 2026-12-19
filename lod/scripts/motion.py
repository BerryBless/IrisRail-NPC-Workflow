"""Use the exact lens, angles, path and action frames of the original high-poly performance."""
import bpy,sys
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'scripts'))
from photo import configure
bpy.ops.wm.open_mainfile(filepath=str(R/'release'/'Iris_NPC.blend'))
s=configure();cam=s.camera;s.cycles.samples=5
dest=R/'shots'/'motion';dest.mkdir(exist_ok=True)
s.render.filepath=str(dest)+'/'
s.render.resolution_x=864;s.render.resolution_y=1080
for f in range(1,97):
    t=(f-1)/95.;u=.5-.5*cos(pi*min(1.,t/.67));v=.5-.5*cos(pi*t)
    a=radians(-22+42*v);b=radians(1.+u*2.)
    target=Vector((.041+.075*u,-.07*u,.905+.416*u))
    cam.location=target+Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*5
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=1.865-.954*u
    cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
    cam.data.keyframe_insert(data_path='ortho_scale',frame=f)
if '--' in sys.argv:
    args=sys.argv[sys.argv.index('--')+1:]
    if args:s.frame_start=int(args[0]);s.frame_end=int(args[1])
bpy.ops.render.render(animation=True)
