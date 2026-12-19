from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'scripts'))
from tailor import *
import studio,ink,jewel
studio.SH=R/'tailor_work'
bpy.ops.wm.open_mainfile(filepath=str(R.parent/'stages/Hero_bound.blend'))
o=bpy.data.objects['Hero'];src=o.data.materials[0];src.use_fake_user=True
jewel.brooch(o,True);o.data.materials[0]=ink.paint(src)
w=Work(o,'Hero')
for item in sys.argv[sys.argv.index('--')+1:]:
    call,tag=item.split(':')
    if call in ['hem','crest']:
        from regalia import hem,crest
    globals()[call](w);w.finish(call)
    a,z,width,x={'tunic':(0,1.22,.46,0),'belt':(0,1.077,.30,0),'boots':(0,.19,.42,0),'hem':(0,.672,.69,0),'crest':(180,1.11,.57,0)}[call]
    shot(tag+'_'+call,a,z,width,1000,1000,x)
    shot(tag+'_'+call+'_side',a+32,z,width,840,840,x,y=.089 if a else -.125)
    active(o);save(R/'tailor_work'/(tag+'_'+call+'.blend'))
