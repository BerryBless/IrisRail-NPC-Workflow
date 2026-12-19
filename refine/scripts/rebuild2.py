"""Reproduce the refined release in a new workspace, preserving the originals."""
import argparse, shutil, subprocess, sys
from pathlib import Path
from datetime import datetime
here=Path(__file__).resolve().parents[1]
base=here.parent
parser=argparse.ArgumentParser()
parser.add_argument('--blender',default=shutil.which('blender') or 'blender')
parser.add_argument('--bound',action='store_true',help='Start after binding, using the three archived scenes')
parser.add_argument('--movie',action='store_true',help='Requires the enabled Blender VRM add-on, Pillow, Windows fonts and ffmpeg')
options=parser.parse_args()
if not Path(options.blender).is_file():parser.error('Set --blender to the Blender executable')
out=base/('Iris_rebuild_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
v2=out/'refine'
for root in (out,v2):
    for sub in ('stages','release','logs','shots','scripts','film'):
        (root/sub).mkdir(parents=True,exist_ok=True)
    for p in ((base if root==out else here)/'scripts').glob('*.py'):
        shutil.copy2(p,root/'scripts'/p.name)
def run(tag,*args):
    print(tag,flush=True)
    file=v2/'logs'/(tag+'.txt')
    with file.open('wb') as fp:
        code=subprocess.call(args,cwd=out,stdout=fp,stderr=subprocess.STDOUT)
    if code:raise SystemExit('Failed at '+tag+' | '+str(file))
def bl(tag,script,*args,addons=False):
    run(tag,options.blender,'-b',*(() if addons else ('--factory-startup',)),'-t','8','--python-exit-code','1','-P',script,'--',*args)
if options.bound:
    for key in ('Hero','NPC','Studio'):
        shutil.copy2(base/'stages'/(key+'_bound.blend'),out/'stages')
else:
    (out/'source').mkdir()
    for k in ('HD','Rig'):shutil.copy2(base/'source'/(k+'.glb'),out/'source')
    bl('reduce','scripts/reduce.py')
    bl('bind','scripts/bind.py','NPC','Studio','Hero')
bl('finish','refine/scripts/finish.py','V2','Hero','NPC','Studio')
bl('inspect','refine/scripts/readback.py')
if options.movie:
    bl('receive','refine/scripts/readback.py','vrm',addons=True)
    for d in ['eye_work','hair_work','tailor_work','glove_work']:
        for p in (here/d).rglob('*.png'):
            target=v2/p.relative_to(here)
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(p,target)
    for sub in ['shots/HD_front.png','shots/01_wire.png','shots/01_ink_body.png','shots/03_rig.png']:
        shutil.copy2(base/sub,out/sub)
    for p in (base/'lamp_stages'/'20261219_180919_432278').glob('*.png'):
        target=out/p.relative_to(base)
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(p,target)
    bl('motion','refine/scripts/motion.py')
    bl('orbit','refine/scripts/motion.py','--orbit')
    run('edit',sys.executable,'refine/scripts/film2.py')
print('Saved to',v2/'release')
