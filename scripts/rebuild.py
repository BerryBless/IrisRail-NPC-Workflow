"""Rebuild into a new folder. Inputs remain untouched."""
import argparse, shutil, subprocess,sys
from datetime import datetime
from pathlib import Path
base=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument('--blender',default=shutil.which('blender') or 'blender')
ap.add_argument('--movie',action='store_true',help='also render 96 frames and edit with preserved early trials')
args=ap.parse_args()
if not Path(args.blender).is_file():ap.error('Supply --blender with the full path to Blender 5.3.1')
for filename in ('HD.glb','Rig.glb'):
    if not (base/'source'/filename).is_file():ap.error('Missing source/'+filename)
dest=base/('Rebuild_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
for name in ['source','scripts','logs','stages','release','film','shots']:(dest/name).mkdir(parents=True,exist_ok=True)
for p in list((base/'source').glob('*.*'))+list((base/'scripts').glob('*.py')):
    shutil.copy2(p,dest/p.relative_to(base))
def run(step,*argv):
    print(step,flush=True)
    with (dest/'logs'/(step+'.txt')).open('wb') as log:
        subprocess.run(argv,cwd=dest,stdout=log,stderr=subprocess.STDOUT,check=True)
def blender(step,*argv):
    run(step,args.blender,'-b','--factory-startup','--python-exit-code','1','-P','scripts/'+step+'.py','--',*argv)
blender('studio','HD')
blender('look')
blender('reduce')
blender('bind','NPC','Studio','Hero')
blender('perform','Studio','Hero','NPC')
blender('inspect_exports')
if args.movie:
    blender('motion')
    # Editorial inserts are genuine trial and VRM re-import footage from production.
    for p in [base/'shots'/'early_draft_NPC_hand.png',*(base/'shots').glob('06_VRM_*.png')]:
        shutil.copy2(p,dest/'shots')
    for folder in ['face_work','lamp_stages']:
        shutil.copytree(base/folder,dest/folder)
    shutil.copy2(base/'logs'/'HDExport.json',dest/'logs')
    run('film',sys.executable,'scripts/film.py')
print(dest/'release')
