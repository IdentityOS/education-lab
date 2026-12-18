"""D2. Run from a new private directory with D DB and verified gzip as arguments."""
import hashlib
import json
import sys
from pathlib import Path
from statistics import NormalDist
import duckdb
from workbench.native import require_native_backend

panel=sys.argv[3] if len(sys.argv)>3 else 'D'
assert panel in ('D','D3')
lo,hi=('c','g') if panel=='D' else ('8','c')
src=Path(sys.argv[2]).resolve()
assert hashlib.sha256(src.read_bytes()).hexdigest()=='26cf9b33f2e9b2e8aa9a8f262a017b30699ca2f625c56a12ce699d4ea7076873'
db=duckdb.connect('profile.db')
sql=db.execute
sql("set threads=4;set memory_limit='3GB';set preserve_insertion_order=false")
db.execute("attach '"+str(Path(sys.argv[1]).resolve()).replace("'","''")+"' as frozen (read_only)")
sql(f"""create table held as select md5(user_id) u,md5(lexeme_id) w,learning_language lang,
 timestamp::bigint t, floor(log2(delta::bigint))::int g,history_seen::int n,
 history_correct::int h, session_correct::int/session_seen::int truth
 from read_csv(?,compression='gzip',all_varchar=true,header=true,auto_detect=false,
 columns={{'p_recall':'VARCHAR','timestamp':'VARCHAR','delta':'VARCHAR','user_id':'VARCHAR',
 'learning_language':'VARCHAR','ui_language':'VARCHAR','lexeme_id':'VARCHAR',
 'lexeme_string':'VARCHAR','history_seen':'VARCHAR','history_correct':'VARCHAR',
 'session_seen':'VARCHAR','session_correct':'VARCHAR'}}) where md5(user_id)[1]>='{lo}' and md5(user_id)[1]<'{hi}'""",[str(src)])
sql("set threads=1")
sql("""create table estimated as select u,w,lang,t,truth,coalesce(pf,pg,pc,base) pred from held
 cross join frozen.prior left join frozen.cnt using(lang,n) left join frozen.lagged using(lang,n,g)
 left join frozen.combined using(lang,n,g,h)""")
sql("create view earlier as from estimated where t<1362590490")
sql("create view later as from estimated where t>=1362590490")
assert sql("select count(*) from later").fetchone()[0]==sql('select count(*) from frozen.scored').fetchone()[0]
assert abs(sql('select avg(abs(pred-truth)) from later').fetchone()[0]-sql('select avg(abs(full_model-truth)) from frozen.scored').fetchone()[0])<1e-9
profiles=sql("""select u,lang,count(*),sum((truth-pred)::decimal(18,12))::double
 from earlier group by u,lang order by u,lang""").fetchall()
backend,_=require_native_backend()
identity='sb02-private'
serial=json.dumps(profiles,separators=(',',':'))
sid=backend(root_dir='private').save_snapshot(identity,dict(records=serial))
restored=backend(root_dir='private').load(identity,'snapshot:'+sid)['data']['records']
assert serial==restored
sql("""create table profiles as select j.value->>0 as u,j.value->>1 as lang,
 (j.value->>2)::integer as k, .5*(j.value->>3)::double/(k+50) as adj
 from json_each(?) j""",[restored])
assert sql('select count(*) from profiles').fetchone()[0]==len(profiles)
sql('create view overlapping as select * from later join profiles using(u,lang)')
sql('create table novel as select * from overlapping anti join earlier using(u,w)')
# Rotate among profiles with at least one eligible later row, using no later outcomes.
sql("""create table shuffled as select u,lang,coalesce(lead(adj) over bucket,first_value(adj) over bucket) placebo,
 coalesce(lead(u) over bucket,first_value(u) over bucket) donor
 from (select distinct u,lang,k,adj from novel)
 window bucket as (partition by lang,floor(log2(k)) order by u)""")
sql("""create table evaluation as select u,lang,donor,truth,pred,
 greatest(0,least(1,pred+adj)) own,greatest(0,least(1,pred+placebo)) rotated
 from novel join shuffled using(u,lang) where u<>donor""")
assert sql('select count(*) from novel semi join earlier using(u,w)').fetchone()[0]==0
assert sql('select count(*) from evaluation where donor=u or donor is null').fetchone()[0]==0
out=dict(roundtrip=True)
for name in ['earlier','later','overlapping','novel','evaluation']:
    rows,users=sql('select count(*),count(distinct u) from '+name).fetchone()
    out[name]=dict(rows=rows,users=users)
def summarize(where):
    sql("""create or replace temp view risk as select u,avg((truth-pred)^2) original,
     avg((truth-own)^2) personal,avg((truth-rotated)^2) other
     from evaluation """+where+" group by u")
    n=sql('select count(*) from risk').fetchone()[0]
    data=dict(users=n)
    for name in ['original','personal','other']:
        data[name]=sql('select avg('+name+') from risk').fetchone()[0]
        if name=='personal':
            continue
        mean,sd,w=sql(f'select avg(personal-{name}),stddev_samp(personal-{name}),avg((personal<{name})::int) from risk').fetchone()
        margin=NormalDist().inv_cdf(.9875)*sd/n**.5
        data['vs_'+name]=dict(delta=mean,interval=[mean-margin,mean+margin],wins=w,
                              relative_reduction=-mean/data[name])
    return data
out['all']=summarize('')
out['mae']=dict(zip(['original','personal','other'],sql('select avg(abs(truth-pred)),avg(abs(truth-own)),avg(abs(truth-rotated)) from evaluation').fetchone()))
out['languages']={v:summarize("where lang='"+v+"'") for v, in sql("select lang from evaluation group by lang having count(distinct u)>=100 order by lang").fetchall()}
print(json.dumps(json.loads(json.dumps(out,allow_nan=False),parse_float=lambda v:round(float(v),10)),indent=2))
