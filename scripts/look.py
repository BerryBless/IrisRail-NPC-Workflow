import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
runpy.run_module('ink',run_name='__main__')
