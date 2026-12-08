"""Aggregate-only evaluation: preserve all reference outcomes, export no trajectories."""
import json,sys,hashlib
from pathlib import Path
from datetime import datetime,timedelta,timezone
from collections import Counter
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from evaluate import clean, rows, schedule, generate, stats, comparison
from learner_engine import Engine
from empirical_event_bridge import Observation,project,recover

def run(csv):
    d=clean(csv);out={'dataset_sha256':hashlib.sha256(Path(csv).read_bytes()).hexdigest(),'clean_rows':len(d),'clean_students':int(d.user_id.nunique()),'network_requests':0,'model':'unchanged v0.2','seeds':[4101,4102],'splits':{}}
    for name,key,seed in [('student','user_id',42),('school','school_id',71)]:
        a,b=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr,te=d.iloc[a],d.iloc[b];assert not set(tr.user_id)&set(te.user_id)
        if name=='school':assert not set(tr.school_id)&set(te.school_id)
        engine=Engine().fit(rows(tr));inputs=schedule(te);actual=stats(rows(te));counts=Counter();ref=[];after=[]
        for rng in out['seeds']:
            source=generate(engine,inputs,rng);result=[];last=None;ordinal=-1;clock=datetime(2026,1,1,tzinfo=timezone.utc)
            for u,k,i,*obs in source:
                if u!=last:ordinal+=1;sequence=0;clock=datetime(2026,1,1,tzinfo=timezone.utc);last=u
                o=Observation(*obs);events=project(f'{name}-{rng}',ordinal,sequence,o,clock);sequence+=1
                counts['observations']+=1
                if events:
                    rebuilt=recover(events);assert rebuilt==o;counts['projected_observations']+=1;counts['caliper_events']+=len(events);clock+=timedelta(milliseconds=o.first_response_ms+1)
                else:
                    rebuilt=o;counts['retained_internal_only']+=1
                    if o.first_response_ms<=0:counts['missing_positive_time']+=1
                    if o.hints:counts['hinted']+=1
                    if o.attempts!=1:counts['not_single_attempt']+=1
                result.append((u,k,i,*rebuilt.tuple()))
            assert result==source;ref.append(stats(source));after.append(stats(result))
        mean=lambda xs:{k:float(np.mean([m[k] for m in xs])) for k in actual}
        orig,rebuilt=mean(ref),mean(after);assert orig==rebuilt
        out['splits'][name]={'counts':dict(counts),'metrics_before':orig,'metrics_after':rebuilt,'comparison':comparison(actual,rebuilt),'all_15_metrics_identical':True,'test_students':int(te.user_id.nunique()),'train_students':int(tr.user_id.nunique())}
        print(name,dict(counts),sum(out['splits'][name]['comparison']['passed'].values()),flush=True)
    return out
if __name__=='__main__':Path('empirical_bridge_results.json').write_text(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
