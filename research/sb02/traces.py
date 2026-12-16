"""D. Run inside a private, new working directory. Only stdout is aggregate."""
import base64
import hashlib
import json
import sys
import zlib
from pathlib import Path
import duckdb
import numpy as np
from workbench.native import require_native_backend
from workbench.population import Population

panel=sys.argv[2] if len(sys.argv)>2 else 'D'
assert panel in ('D','D3')
lo,hi=('c','g') if panel=='D' else ('8','c')
source=Path(sys.argv[1]).resolve()
assert hashlib.sha256(source.read_bytes()).hexdigest()=='26cf9b33f2e9b2e8aa9a8f262a017b30699ca2f625c56a12ce699d4ea7076873'
db=duckdb.connect('analysis.db')
sql=db.execute
sql("set threads=4; set memory_limit='3GB';set preserve_insertion_order=false")
sql("""create table traces as select md5(user_id) u, learning_language lang,
 timestamp::bigint t,delta::bigint gap,history_seen::int n,history_correct::int h,
 session_seen::int m,session_correct::int y,p_recall::double rate,lexeme_id is not null hasword
 from read_csv(?,compression='gzip',all_varchar=true,header=true,auto_detect=false,
 columns={'p_recall':'VARCHAR','timestamp':'VARCHAR','delta':'VARCHAR','user_id':'VARCHAR',
 'learning_language':'VARCHAR','ui_language':'VARCHAR','lexeme_id':'VARCHAR',
 'lexeme_string':'VARCHAR','history_seen':'VARCHAR','history_correct':'VARCHAR',
 'session_seen':'VARCHAR','session_correct':'VARCHAR'})""",[str(source)])
sql("""create view eligible as select *,floor(log2(gap))::int g,y/m truth from traces
 where hasword and u is not null and lang is not null and t is not null and gap>0 and n>0
 and m>0 and h between 0 and n and y between 0 and m""")
sql(f"create view training as select * from eligible where t<1362590490 and u[1]<'{lo}'")
sql(f"create table testing as select * from eligible where t>=1362590490 and u[1]>='{lo}' and u[1]<'{hi}'")
out={}
for name in ['traces','eligible','training','testing']:
    r=sql(f'select count(*),count(distinct u),min(t),max(t) from {name}').fetchone()
    out[name]=dict(zip(['rows','users','first','last'],r))
assert out['training']['last']<out['testing']['first']
assert sql("select count(*) from (select distinct u from training intersect select distinct u from testing)").fetchone()[0]==0
out['rate_discrepancies']=sql("select count(*) from eligible where abs(truth-rate)>1e-5").fetchone()[0]
# Fixed-point sufficient statistics keep reductions independent of thread order.
sql("""create table cells as select lang,n,g,h,count(*) k,sum(truth::decimal(18,12)) s
 from training group by all""")
sql("set threads=1")
sql("copy (select * from cells order by all) to 'cells.csv' (header)")
raw=Path('cells.csv').read_bytes()
backend,info=require_native_backend()
key='sb02-aggregate'
store=backend(root_dir='snapshot')
snapshot=store.save_snapshot(key,dict(payload=base64.b64encode(zlib.compress(raw)).decode()))
del store
restored=backend(root_dir='snapshot').load(key,'snapshot:'+snapshot)['data']
saved=zlib.decompress(base64.b64decode(restored['payload']))
assert saved==raw
Path('restored.csv').write_bytes(saved)
sql("create table recovered as select * from read_csv('restored.csv',types={'s':'DECIMAL(38,12)'})")
assert sql('select count(*) from ((from cells except all from recovered) union all (from recovered except all from cells))').fetchone()[0]==0
out['native_roundtrip']=True
out['cells']=sql('select count(*) from recovered').fetchone()[0]
sql("create table prior as select sum(s)/sum(k) base from recovered")
sql("""create table cnt as select lang,n,(sum(s)+50*base)/(sum(k)+50) pc
 from recovered cross join prior group by lang,n,base""")
for table,col in [('lagged','g'),('success','h')]:
    sql(f"""create table {table} as select lang,n,{col},(sum(s)+50*pc)/(sum(k)+50) p{col}
         from recovered join cnt using(lang,n) group by lang,n,{col},pc""")
sql("""create table combined as select lang,n,g,h,(s+50*pg)/(k+50) pf
 from recovered join lagged using(lang,n,g)""")
# Compare literal native practice histories with the vectorized population mean.
pop=Population.initialize('native','D',seeds=list(range(321000,321128)))
ids=pop.learner_ids()
start=np.mean([pop.state(b)['mastery']['target'] for b in ids])
def expected(n,d):
    return .12+.78*(1-(1-start)*.86**n)*np.exp(-.16*d*(.15+.765*.975**n))
with pop.batch():
    for n,d in [(1,0),(2,1),(8,7),(31,30),(100,2)]:
        ps=[]
        for b in ids:
            child=pop.fork(b,f'n{n}d{d}')['learner_id']
            pop.apply_many(child,[dict(type='practice',mode='massed',items=n),
                                  dict(type='advance',ticks=d)])
            ps.append(pop.expected_score(child,'target'))
        assert abs(np.mean(ps)-expected(n,d))<1e-12
sql(f"""create table scored as select u,lang,n,h,g,gap,truth,base,
 coalesce(pc,base) as count_only,coalesce(pg,pc,base) as with_gap,
 coalesce(ph,pc,base) as with_success,coalesce(pf,pg,pc,base) as full_model,
 pf is not null as seen_cell,
 .12+.78*(1-(1-{start})*pow(.86,n)) as native_now,
 .12+(native_now-.12)*exp(-.16*floor(gap/86400+.5)*(.15+.765*pow(.975,n))) as native_wait
 from testing cross join prior left join cnt using(lang,n) left join lagged using(lang,n,g)
 left join success using(lang,n,h) left join combined using(lang,n,h,g)""")
assert sql("select count(*) from scored").fetchone()[0]==out['testing']['rows']
out['mean_recall'],out['seen_fraction']=sql("select avg(truth),avg(seen_cell::int) from scored").fetchone()
names=['base','count_only','with_gap','with_success','full_model','native_now','native_wait']
metrics=','.join(f'avg(({p}-truth)^2) {p}' for p in names)
sql('create table users as select u,'+metrics+' from scored group by u')
out['models']={}
for p in names:
    mae,bias=sql(f'select avg(abs({p}-truth)),avg({p}-truth) from scored').fetchone()
    out['models'][p]=dict(mse=sql(f'select avg({p}) from users').fetchone()[0],mae=mae,bias=bias)
def difference(tab,other):
    n,m,se,win,tie=sql(f"""select count(*),avg(d),stddev_samp(d)/sqrt(count(*)),
      avg((d<0)::int),avg((d=0)::int) from (select full_model-{other} d from {tab})""").fetchone()
    return dict(users=n,change=m,interval=[m-1.96*se,m+1.96*se],wins=win,ties=tie)
out['full_minus_gap']=difference('users','with_gap')
out['full_minus_success']=difference('users','with_success')
out['slices']={}
for name,clause in [('one','n=1'),('2to5','n between 2 and 5'),('6plus','n>=6'),('2plus','n>=2')]+[
    (x,"lang='"+x+"'") for x, in sql('select distinct lang from scored order by lang').fetchall()]:
    sql('create or replace temp view sliced as select u,avg((full_model-truth)^2) full_model,avg((with_gap-truth)^2) with_gap from scored where '+clause+' group by u')
    out['slices'][name]=difference('sliced','with_gap')
def rounded(d):
    if isinstance(d,dict): return {k:rounded(v) for k,v in d.items()}
    if isinstance(d,list): return [rounded(v) for v in d]
    return round(d,10) if isinstance(d,float) else d
print(json.dumps(rounded(out),indent=2,allow_nan=False))
