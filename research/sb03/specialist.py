"""Offline benchmark. Private working directory only, stdout contains aggregates."""
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from fsrs import Scheduler, Card, Rating
from workbench.native import require_native_backend
from workbench.population import Population
from importlib.metadata import version

source,mathfile=map(Path,sys.argv[1:])
assert version('fsrs')=='6.3.4'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='26cf9b33f2e9b2e8aa9a8f262a017b30699ca2f625c56a12ce699d4ea7076873'
assert hashlib.sha256(mathfile.read_bytes()).hexdigest()=='21bf1ccfa9f7cafe6adec700f1cffe0fcdb5e106dfe6c876af1277f36c899d15'
db=duckdb.connect()
sql=db.execute
sql("set threads=4; set memory_limit='2GB'")
sql("""create table obs as select md5(user_id) u,learning_language lang,
timestamp::bigint t,delta::int gap,history_correct::int h,session_correct::double/session_seen::int y
from read_csv(?,compression='gzip',all_varchar=true,header=true,auto_detect=false,
columns={'p_recall':'VARCHAR','timestamp':'VARCHAR','delta':'VARCHAR','user_id':'VARCHAR',
'learning_language':'VARCHAR','ui_language':'VARCHAR','lexeme_id':'VARCHAR',
'lexeme_string':'VARCHAR','history_seen':'VARCHAR','history_correct':'VARCHAR',
'session_seen':'VARCHAR','session_correct':'VARCHAR'}) where history_seen='1'""",[str(source)])
sql('set threads=1')
sql("create view train as from obs where t<1362590490 and u[1]<'c'")
sql("create view test as from obs where t>=1362590490 and u[1]>='c'")
assert sql('select count(*) from obs where h not in (0,1) or gap<=0 or y not between 0 and 1').fetchone()[0]==0
sql("create table base as select avg(y::decimal(18,12)) p from train")
sql("""create table fit as select lang,h,floor(log2(gap)) g,
(sum(y::decimal(18,12))+50*p)/(count(*)+50) emp from train cross join base group by lang,h,g,p""")
# Only two synthetic sufficient histories. Never persist real identifiers.
backend,_=require_native_backend()
store=backend(root_dir='switch')
start=datetime(2020,1,1,tzinfo=timezone.utc)
pop=Population.initialize('learners','SB03',seeds=list(range(321000,321128)))
initial=np.mean([pop.state(i)['mastery']['target'] for i in pop.learner_ids()])
def predict(provider,event,days):
    if event['action']!='attempt' or type(event['correct']) is not bool:
        raise ValueError('unrecognized event')
    if provider=='iel':
        # SB02 single-exposure closed form, default learner ignores correctness.
        return [.12+.78*(1-(1-initial)*.86)*np.exp(-.16*d*(.15+.765*.975)) for d in days]
    if provider!='fsrs':
        raise ValueError('unknown provider')
    then=datetime.fromisoformat(event['at'])
    scheduler=Scheduler(enable_fuzzing=False)
    card,_=scheduler.review_card(Card(card_id=event['item'],due=then),
        Rating.Good if event['correct'] else Rating.Again,review_datetime=then)
    return [scheduler.get_card_retrievability(card,then+timedelta(days=d)) for d in days]

days=[r[0] for r in sql('select distinct floor(gap/86400+.5)::int day_index from test order by day_index').fetchall()]
lookup=[]
for flag in [0,1]:
    event=dict(action='attempt',correct=bool(flag),item=42,at=start.isoformat())
    payload=json.dumps(event,sort_keys=True)
    sid=store.save_snapshot('trace'+str(flag),dict(events=[event],sha=hashlib.sha256(payload.encode()).hexdigest()))
    def replay(provider):
        saved=backend(root_dir='switch').load('trace'+str(flag),'snapshot:'+sid)['data']
        e=saved['events'][0]
        assert e==event and saved['sha']==hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest()
        return predict(provider,e,days)
    first=replay('iel')
    second=replay('fsrs')
    assert replay('iel')==first and replay('fsrs')==second
    lookup.extend(zip([flag]*len(days),days,first,second))
pred=pd.DataFrame(lookup,columns=['h','day_index','iel','fsrs'])
sql("""create table scored as select u,gap,y,p,coalesce(emp,p) empirical,iel,fsrs
from (select *,floor(log2(gap)) g,floor(gap/86400+.5)::int day_index from test)
cross join base left join fit using(lang,h,g) join pred using(h,day_index)""")
assert sql('select count(*) from scored').fetchone()==sql('select count(*) from test').fetchone()
out=dict(training=sql('select count(*) from train').fetchone()[0],roundtrip=True,days=len(days))
for label,filter_ in [('all','true'),('under24h','gap<86400'),('dayplus','gap>=86400')]:
    sql('create or replace view part as select * from scored where '+filter_)
    names=['p','empirical','iel','fsrs']
    sql('create or replace view losses as select u,'+','.join(f'avg(({n}-y)^2) {n}' for n in names)+' from part group by u')
    row=dict(rows=sql('select count(*) from part').fetchone()[0],users=sql('select count(*) from losses').fetchone()[0])
    for n in names:
        mae,bias=sql(f'select avg(abs({n}-y)),avg({n}-y) from part').fetchone()
        row[n]=dict(mse=sql(f'select avg({n}) from losses').fetchone()[0],mae=mae,bias=bias)
    for n in ('iel','empirical'):
        avg,se=sql(f'select avg(fsrs-{n}),stddev_samp(fsrs-{n})/sqrt(count(*)) from losses').fetchone()
        row['fsrs_minus_'+n]=[avg,avg-1.96*se,avg+1.96*se]
    out[label]=row
d=pd.read_csv(zipfile.ZipFile(mathfile).open('data_and_analyses/Processed data/es.csv'),encoding='latin1')
r=d[d.SRP_type=='Retrieval']
assert np.isfinite(r.yi).all() and len(r)==20
def summary(z):
    means=z.groupby('study_id').yi.mean()
    return dict(rows=len(z),positive=int(sum(z.yi>0)),study_ids=len(means),
                positive_studies=int(sum(means>0)),mean_standardized=means.mean() if len(means) else None)
out['retrieval']=dict(all=summary(r),restudy=summary(r[r.c_tp_tt=='Restudy']))
for name in ['feedback_uni','RI_uni']:
    out['retrieval'][name]={str(k):summary(z) for k,z in r.groupby(name,dropna=False)}
print(json.dumps(json.loads(json.dumps(out,allow_nan=False),parse_float=lambda x:round(float(x),10)),indent=2))
