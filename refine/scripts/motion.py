"""An uninterrupted 24 fps reveal, followed by a full revolution around the posed model."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R.parent/'scripts'))
import studio
studio.SH=R/'shots'
from studio import *
bpy.ops.wm.open_mainfile(filepath=str(R/'release'/'Iris_Hero.blend'))
s=bpy.context.scene
devices=bpy.context.preferences.addons['cycles'].preferences
try:
    devices.compute_device_type='OPTIX'
    devices.refresh_devices()
    if any(d.type=='OPTIX' for d in devices.devices):
        for d in devices.devices:d.use=d.type=='OPTIX'
        s.cycles.device='GPU'
except (TypeError,RuntimeError):
    s.cycles.device='CPU'
s.cycles.samples=5
s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.render.use_persistent_data=True
kind='orbit' if '--orbit' in sys.argv else 'motion'
dest=SH/kind
dest.mkdir(exist_ok=True)
for f in range(1,97):
    tag=kind+'/%04d'%f
    if '--resume' in sys.argv and (SH/(tag+'.png')).is_file():continue
    t=(f-1)/95.
    if kind=='orbit':
        s.frame_set(42)
        shot(tag,10+360*(f-1)/96,.866,1.898,864,1080,.024,0,2)
    else:
        s.frame_set(f)
        u=.5-.5*cos(pi*min(1.,t/.67))
        v=.5-.5*cos(pi*t)
        shot(tag,-22+42*v,.905+.416*u,1.865-.954*u,864,1080,.041+.075*u,-.07*u,1.+u*2.)
