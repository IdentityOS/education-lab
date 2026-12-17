"""Apply SB03 checks to published arm means. Preserve endpoint-specific contrasts."""
import json
from research.sb03.actions import registry, summarize

specs = registry()
rows = []
def pair(case,doi,label,a,b):
    r = specs[case]
    rows.append(dict(case=case,study=doi,contrast=label,measure=r['measure'],context=r['contexts'],
                     a=dict(action=r['left'],mean=a),b=dict(action=r['right'],mean=b)))

rk = '10.1111/j.1467-9280.2006.01693.x'
pair('R03',rk,'Exp 2 week STTT vs SSST',.61,.56)
pair('R05',rk,'Exp 2 week STTT vs SSSS',.61,.40)
for case in ['R06','R09']:
    pair(case,'10.1037/a0015729','Exp 1 fictional questions, same data in R06 and R09',.41,.31)
pair('T03','10.1037/a0019902','Exp 2 factual inference vs passage',.53,.31)
pair('T03','10.1037/a0019902','Exp 2 conceptual inference vs passage',.58,.41)
bk = '10.1037/1076-898X.13.4.273'
pair('B01',bk,'Exp 1 standard correction vs none given initial error, day 1 follow-up',.53,.11)
pair('B02',bk,'Exp 1 initial MC, final cued recall one day',.68,.73)
pair('B02',bk,'Exp 2 initial MC, final cued recall one week',.60,.70)
summary = summarize(rows)
prior = {'R01','R02','R04'}
screen = []
for k,r in specs.items():
    if k in prior:
        continue
    status = 'open'
    if not summary[k]['missing']:
        status = 'proxy' if k=='B02' else 'observed'
    screen.append(dict(case=k,status=status,question=r['question'],required=[r[x] for x in
                  ['left','right','measure','contexts']]))
assert len(screen)==42 and len({i['case'] for i in screen})==42
print(json.dumps(dict(screen=screen,arms=rows),indent=2))
