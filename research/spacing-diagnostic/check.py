"""Post-run analytical cross-check. No snapshot reads or fitted parameters."""
import json
from math import exp, log
from pathlib import Path
from statistics import fmean
from workbench.learners.practice import initial_state

data = json.loads(Path(__file__).with_name('results.json').read_text())
M, S = (.14, .025, .012), (.06, .10, .018)


def rate(mode, count):
    return .16*(.15+.765*(1-mode[1])**count)


def score(x, mode, events, end, skill):
    time = count = 0
    for t, items in events:
        x *= exp(-rate(mode, count)*(t-time))
        x = 1-(1-x)*(1-mode[0 if skill=='target' else 2])**items
        time, count = t, count+items
    return 12+78*x*exp(-rate(mode, count)*(end-time))


for first, rows in data.items():
    seeds = [initial_state(i)['mastery'] for i in range(int(first), int(first)+128)]
    for name, row in rows.items():
        arm, tick, skill = name.split('/')
        t = int(tick)
        def delta(x):
            if arm.startswith('spacing'):
                gap = int(arm[-1])
                return (score(x,S,[(0,5),(gap,5)],gap*(1+t),skill)
                        -score(x,M,[(0,10)],gap*t,skill))
            if arm.startswith('dose'):
                end = int(arm[-1])*t
                return score(x,M,[(0,9)],end,skill)-score(x,M,[(0,3)],end,skill)
            mode, timing = arm.split('-')
            left, right = {'default':(S,M),'sharedS':(S,S),'sharedM':(M,M)}[mode]
            return (score(x,left,[(i,2) for i in range(4)],t,skill)
                    -score(x,right,[(3 if timing=='aligned' else 0,8)],t,skill))
        values = [delta(seed[skill]) for seed in seeds]
        for key, fn in [('low',min),('mean',fmean),('high',max)]:
            assert abs(row[key]-fn(values)) < 1e-10, (first,name,key)

a,b = rate(S,10),rate(M,10)
peak = log(b/a)/(b-a)
print('Upper bound (pp)',78*(1-.48*.94**10)*(exp(-a*peak)-exp(-b*peak)))
for scale in [1,2,4,8]:
    effects = [fmean(r[f'{k}{scale}/{t}/target']['mean'] for r in data.values())
               for k in ('spacing','dose') for t in (1,4)]
    print(scale, effects, 'MAE', fmean(abs(x-y) for x,y in zip(effects,[5,32,2,1])))
