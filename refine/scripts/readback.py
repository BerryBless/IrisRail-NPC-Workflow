"""Reopen the exported files in a new Blender process. Pass -- vrm to use the VRM add-on."""
from pathlib import Path
import sys, runpy
R=Path(__file__).resolve().parents[1]
base=R.parent/'scripts'
sys.path.insert(0,str(base))
import studio
studio.ROOT=R
studio.OUT=R/'release'
studio.SH=R/'shots'
runpy.run_path(str(base/('receive.py' if sys.argv[-1]=='vrm' else 'inspect_exports.py')),run_name='__main__')
