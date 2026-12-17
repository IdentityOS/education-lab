"""Additional panels with the frozen scoring code."""
from research.sb06 import run
from pathlib import Path
import json,sys
run.panels={'f4q8g':(0,1),'em2a6':(0,1),'mpq2d':(0,1),'zaxup':(1,4)}
print(json.dumps({k:run.evaluate(k,Path(sys.argv[1])/k) for k in run.panels},indent=2))
