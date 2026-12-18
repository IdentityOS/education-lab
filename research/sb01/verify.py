"""Post-run arithmetic and protocol checks, separate from the runtime transition code."""
import json
import math
from pathlib import Path
import sys
from collect import SCHEDULES, QUESTIONS
from scipy.stats import binomtest,binom

loc=Path(__file__).resolve().parent
atlas=json.loads((loc/'atlas.json').read_text())
assert len(atlas)==100 and all(atlas[q['id']]['test']==q['test'] for q in QUESTIONS)
for k,r in atlas.items():
    if r['track']=='control':
        for block in ['first','second']:
            v=r[block]
            if 'equal' in v:
                assert v['equal']==v['n']==128
            else:
                assert max(abs(v['min']),abs(v['max']))<1e-9
    if r['track']=='unsupported':
        assert 'first' not in r and 'second' not in r

n=0
for line in Path(sys.argv[1]).read_text().splitlines():
    row=json.loads(line)
    for code in SCHEDULES:
        for j in (0,1):
            # Infer starting mastery from observed native expectation at time zero.
            m=(row['W0'][j]-12)/78
            unprotected=.9
            for s in code.split('.'):
                if s=='Q':
                    continue
                count=int(s[1:])
                if s[0]=='W':
                    m*=math.exp(-.16*count*(.15+.85*unprotected))
                else:
                    retention=(.86,.988) if s[0]=='M' else (.94,.982)
                    m=1-(1-m)*retention[j]**count
                    unprotected*= (.975 if s[0]=='M' else .9)**count
            assert abs(12+78*m-row[code][j])<1e-9
            n+=1
assert n==38400
for count in range(1,91):
    p=sum(binom.pmf(k,count,.65) for k in range(count+1)
          if binomtest(k,count).pvalue<=.05)
    assert (p>=.8)==(count==90)
print('Verified 38,400 score cells, 11 controls, registry and exact planning calculation.')
