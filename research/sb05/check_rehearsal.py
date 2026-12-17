"""Compare independent executions of the same frozen code on one machine."""
import json
import sys
from pathlib import Path
root=Path(sys.argv[1])
for code in ('009','010','011'):
    a,b=[json.loads((root/(p+code)/'results.json').read_text()) for p in ('','repeat')]
    diff=[k for k in a if a[k]!=b[k]]
    print(code, diff)
    assert set(a)==set(b) and set(diff)<= {'elapsed','versions'}
    if code=='009':
        assert a['all_gates_agree'] and a['scientific_agreement']
    if code=='010':
        assert a['discovery_gates']['efficiency'] is False
    if code=='011':
        assert a['gates']['G1_accuracy'] and not a['gates']['G2_safety']
        assert not a['gates']['G3_efficiency_under_safety']
        failures=a['gates']['G2_detail']['per_world_wrong']
        assert [i for i,x in enumerate(failures) if x>0]==[4]
