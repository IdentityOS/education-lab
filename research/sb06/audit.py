"""Recompute all published values, including snapshot checks."""
from research.sb06 import run
from pathlib import Path
import json,sys
here=Path(__file__).parent
run.panels.update({'f4q8g':(0,1),'em2a6':(0,1),'mpq2d':(0,1),'zaxup':(1,4)})
reference=json.loads((here/'results.json').read_text())|json.loads((here/'extension.json').read_text())
out={}
for k in run.panels:
    p=Path(sys.argv[1])/k
    baseline=run.evaluate(k,p)
    assert json.loads(json.dumps(baseline))==reference[k], k
    out[k]=baseline['brier']['blend']
print(json.dumps(out,indent=2))
