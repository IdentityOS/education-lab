"""Read-only SB01 research client. Keep native stores and raw draws local."""
import csv
import json
import sys
from pathlib import Path
from workbench.population import Population

HERE = Path(__file__).resolve().parent
QUESTIONS = list(csv.DictReader((HERE/'questions.psv').open(), delimiter='|'))
GAPS = {7:[0,1,2,7,21,105],35:[0,1,4,7,11,21,105],
        70:[0,1,7,14,21,105],350:[0,1,7,21,35,70,105]}
SCHEDULES = {'W0','W1','W4','W8','M4','M4.W8','M8','S4','M6','M6.W4','M6.W8'}
for q in QUESTIONS:
    if ':' in q['test']:
        for arm in q['test'].split(':')[:2]:
            if arm[0] in 'AHBJ':
                SCHEDULES.update('M'+str(n)+arm[1:] for n in [0,4])
            else:
                SCHEDULES.add(arm)
for delay, gaps in GAPS.items():
    SCHEDULES.update(f'S1.W{g}.S1.W{delay}' for g in gaps)
for t in [1,2,4,8]:
    SCHEDULES.update([f'S2.W{t}.S2.W{t}',f'M4.W{t}',f'M2.W{t}'])


def arm(pop, base, label, code):
    child = pop.fork(base, label)['learner_id']
    events = []
    for item in code.split('.'):
        if item == 'Q':
            if events:
                pop.apply_many(child, events)
                events = []
            pop.assess(child, 'target')
        elif item.startswith('W'):
            events.append(dict(type='advance', ticks=int(item[1:])))
        else:
            events.append(dict(type='practice', items=int(item[1:]),
                               mode={'M':'massed','S':'spaced'}[item[0]]))
    if events:
        pop.apply_many(child, events)
    return [pop.expected_score(child,k)*100 for k in ('target','transfer')], child


def collect(root):
    root.mkdir(exist_ok=False)
    assert len(QUESTIONS)==len({q['id'] for q in QUESTIONS})==100
    with (root/'data.jsonl').open('x') as output:
        for block in (121000,131000):
            for first in range(block,block+128,4):
                pop = Population.initialize(root/str(first),'SB01',seeds=list(range(first,first+4)))
                bases = pop.learner_ids()
                with pop.batch():
                    for b in bases:
                        state = pop.state(b)
                        if first == block and b == bases[0]:
                            for q in QUESTIONS:
                                if q['test'].startswith('!'):
                                    try:
                                        pop.apply(b,dict(type=q['test'][1:]))
                                    except ValueError as err:
                                        assert 'unknown event type' in str(err)
                                    else:
                                        raise AssertionError(q)
                        quiz = pop.assess(b,'target',8)
                        row = dict(seed=state['learner_seed'],q=quiz['correct'],
                                   repeat=quiz==pop.assess(b,'target',8),
                                   long=pop.assess(b,'target',32)['correct'])
                        for i,code in enumerate(sorted(SCHEDULES)):
                            row[code],child = arm(pop,b,'a'+str(i),code)
                            if code=='W1':
                                row['q1']=pop.assess(child,'target',8)['correct']
                        # Fresh branches in both orders. Do not serve these from the cache.
                        pairs = []
                        for j,seq in enumerate([['M4.W8','W8'],['W8','M4.W8']]):
                            pairs.append({c:arm(pop,b,f'r{j}n{i}',c)[0] for i,c in enumerate(seq)})
                        row['order']=pairs[0]==pairs[1]
                        row['clone']=arm(pop,b,'copy','M3.W1')[0]==row['M3.W1']
                        row['cloneT']=arm(pop,b,'copyT','M6')[0]==row['M6']
                        row['parent']=pop.state(b)==state
                        print(json.dumps(row,sort_keys=True,allow_nan=False),file=output)
                output.flush()
                print(first,flush=True)


if __name__=='__main__':
    collect(Path(sys.argv[1]))
