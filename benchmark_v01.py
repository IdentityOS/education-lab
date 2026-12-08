import argparse,json,hashlib,time
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score,log_loss,brier_score_loss,accuracy_score
from scipy.optimize import minimize
from numba import njit
@njit
def bkt(y,k,p):
    init,learn,guess,slip=p; q=init;old=-1;out=np.empty(len(y))
    for i in range(len(y)):
        if k[i]!=old:q=init;old=k[i]
        v=q*(1-slip)+(1-q)*guess;out[i]=v
        q=q*(1-slip)/v if y[i] else q*slip/(1-v)
        q=q+(1-q)*learn
    return out
def arrays(d):
    s=d.sort_values(['user_id','skill_id','order_id']);return s.index.to_numpy(),s.correct.to_numpy(),s.groupby(['user_id','skill_id'],sort=False).ngroup().to_numpy()
def metrics(y,p):return dict(auc=roc_auc_score(y,p),log_loss=log_loss(y,p),brier=brier_score_loss(y,p),accuracy=accuracy_score(y,p>=.5))
def roll(s,keys):return s.groupby(keys,sort=False).transform(lambda x:x.shift().rolling(5,min_periods=1).mean())
def prior(train,target,c):
    z=train.groupby(c).correct.agg(['sum','count']);base=train.correct.mean();return target[c].map((z['sum']+20*base)/(z['count']+20)).fillna(base).to_numpy()
def boot(y,a,b,ids):
    loss=lambda p:-(y*np.log(np.clip(p,1e-9,1))+(1-y)*np.log(np.clip(1-p,1e-9,1)))
    q=pd.DataFrame({'id':ids,'d':loss(a)-loss(b)}).groupby('id').d.agg(['sum','count']).to_numpy();rng=np.random.default_rng(2026);out=[]
    for _ in range(2000):
        z=q[rng.integers(len(q),size=len(q))];out.append(z[:,0].sum()/z[:,1].sum())
    return dict(delta=q[:,0].sum()/q[:,1].sum(),ci95=np.quantile(out,[.025,.975]).tolist())
def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='real_results.json');a=p.parse_args();start=time.monotonic();path=Path(a.csv)
    raw=pd.read_csv(path,encoding='latin1',usecols=['order_id','user_id','skill_id','original','correct','problem_id','school_id','ms_first_response','hint_count','attempt_count']);keys=['user_id','order_id'];e=raw[raw.original.eq(1)&raw.skill_id.notna()&raw.correct.isin([0,1])];assert e.groupby(keys).correct.nunique().max()==1
    u=e.drop_duplicates(keys+['skill_id']);size=u.groupby(keys).skill_id.transform('size');d=u[size.eq(1)].sort_values(keys).reset_index(drop=True);assert not d.duplicated(keys).any()
    counts=dict(raw_rows=len(raw),raw_students=raw.user_id.nunique(),raw_schools=raw.school_id.nunique(),raw_skills=raw.skill_id.nunique(),eligible_rows=len(e),duplicate_skill_tags_removed=len(e)-len(u),unique_eligible_interactions=u[keys].drop_duplicates().shape[0],multiskill_interactions_excluded=u.loc[size.gt(1),keys].drop_duplicates().shape[0],analysis_rows=len(d),analysis_students=d.user_id.nunique(),analysis_skills=d.skill_id.nunique(),nonpositive_times=int(d.ms_first_response.le(0).sum()));print(counts,flush=True)
    ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(d,groups=d.user_id));tr,va=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=43).split(d.iloc[ti],groups=d.iloc[ti].user_id));vi=ti[va];ti=ti[tr];train,val,test=(d.loc[i].copy() for i in (ti,vi,ei));assert not set(train.user_id)&set(test.user_id) and not set(train.user_id)&set(val.user_id) and not set(val.user_id)&set(test.user_id)
    g=d.groupby('user_id',sort=False);h=d.groupby(['user_id','skill_id'],sort=False);d['all_n']=g.cumcount();d['skill_n']=h.cumcount();d['all_rate']=(g.correct.cumsum()-d.correct+1)/(d.all_n+2);d['skill_rate']=(h.correct.cumsum()-d.correct+1)/(d.skill_n+2)
    d['last_all']=g.correct.shift().fillna(.5);d['last_skill']=h.correct.shift().fillna(.5);d['recent_all']=roll(d.correct,d.user_id).fillna(.5);d['recent_skill']=roll(d.correct,[d.user_id,d.skill_id]).fillna(.5);d['has_history']=(d.all_n>0).astype(int);d['has_skill_history']=(d.skill_n>0).astype(int)
    t=np.log1p(d.ms_first_response.where(d.ms_first_response>0).clip(upper=600000)/1000);d['prior_time']=roll(t,d.user_id).fillna(np.log1p(20));d['prior_hints']=roll(d.hint_count.clip(0,10),d.user_id).fillna(0);d['prior_attempts']=roll(d.attempt_count.clip(0,10),d.user_id).fillna(1);d['all_n']=np.log1p(d.all_n);d['skill_n']=np.log1p(d.skill_n)
    for c in ['skill_id','problem_id']:
        name=c+'_prior';d[name]=np.nan;ids=np.array(sorted(train.user_id.unique()));np.random.default_rng(123).shuffle(ids)
        for fold in np.array_split(ids,5):
            fit=train[~train.user_id.isin(fold)];target=train[train.user_id.isin(fold)];d.loc[target.index,name]=prior(fit,target,c)
        for target in (val,test):d.loc[target.index,name]=prior(train,target,c)
    y=test.correct.to_numpy();preds={'global_prior':np.full(len(test),train.correct.mean()),'skill_prior':d.loc[ei,'skill_id_prior'].to_numpy(),'item_prior':d.loc[ei,'problem_id_prior'].to_numpy()};_,yt,kt=arrays(train);ie,ye,ke=arrays(test)
    fixed=np.array([.3,.1,.2,.1]);opt=minimize(lambda p:log_loss(yt,bkt(yt,kt,p)),fixed,bounds=[(.001,.999),(.00001,.999),(.001,.49),(.001,.49)],method='L-BFGS-B')
    for name,p in [('fixed_bkt',fixed),('fitted_bkt',opt.x)]:preds[name]=pd.Series(bkt(ye,ke,p),index=ie).loc[ei].to_numpy()
    base=['skill_id_prior','problem_id_prior'];recent=['last_all','last_skill','recent_all','recent_skill','has_history','has_skill_history'];long=['all_n','skill_n','all_rate','skill_rate'];beh=['prior_time','prior_hints','prior_attempts'];validation={}
    for name,features in [('difficulty_only',base),('recent_history',base+recent),('persistent_history',base+recent+long),('persistent_behavior',base+recent+long+beh),('boosted_recent',base+recent),('boosted_persistent',base+recent+long),('boosted_behavior',base+recent+long+beh)]:
        m=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=2,random_state=42,early_stopping=False) if name.startswith('boosted') else LogisticRegression(max_iter=500);m.fit(d.loc[ti,features],train.correct);preds[name]=m.predict_proba(d.loc[ei,features])[:,1];validation[name]=metrics(val.correct.to_numpy(),m.predict_proba(d.loc[vi,features])[:,1]);print(name,metrics(y,preds[name]),flush=True)
    comparisons={x+'_vs_'+z:boot(y,preds[x],preds[z],test.user_id.to_numpy()) for x,z in [('persistent_history','recent_history'),('persistent_behavior','persistent_history'),('boosted_persistent','boosted_recent'),('boosted_behavior','boosted_persistent'),('persistent_history','fitted_bkt')]};best=min(validation,key=lambda k:validation[k]['log_loss']);pp=preds[best];cal=[]
    for i in range(10):
        mask=(pp>=i/10)&(pp<(i+1)/10)
        if mask.any():cal.append(dict(lower=i/10,n=int(mask.sum()),predicted=pp[mask].mean(),observed=y[mask].mean()))
    dt=d.loc[ei];regimes={}
    for n,mask in [('first_recorded_skill_attempt',dt.has_skill_history.eq(0)),('previous_skill_correct',dt.has_skill_history.eq(1)&dt.last_skill.eq(1)),('previous_skill_incorrect',dt.has_skill_history.eq(1)&dt.last_skill.eq(0))]:
        m=mask.to_numpy();regimes[n]=dict(n=int(m.sum()),observed=y[m].mean(),predicted=pp[m].mean())
    report=dict(dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),counts=counts,split={n:dict(students=int(t.user_id.nunique()),rows=len(t),correct_rate=t.correct.mean()) for n,t in [('train',train),('validation',val),('test',test)]},metrics={n:metrics(y,p) for n,p in preds.items()},validation_metrics=validation,bkt=dict(fitted=opt.x.tolist(),fixed=fixed.tolist(),optimizer_success=bool(opt.success),parameter_order=['initial_mastery','learn','guess','slip']),comparisons=comparisons,validation_selected_model=best,calibration=cal,behavior_regimes=regimes,descriptive=dict(positive_response_seconds_quantiles={str(q):float(d.loc[d.ms_first_response.gt(0),'ms_first_response'].quantile(q)/1000) for q in [.1,.5,.9]},hint_share=d.hint_count.gt(0).mean(),multiple_attempt_share=d.attempt_count.gt(1).mean()),elapsed_seconds=time.monotonic()-start,limitations=['Original single-skill events only; multi-skill and scaffolding omitted.','Order ID is sequence proxy, not elapsed time; age and mental states unobserved.','Held-out students can share schools and items with training.','Earlier actual test outcomes used in online prediction; not closed-loop simulation.','No causal effect or native IdentityOS integration; global BKT, not per-skill BKT.','Bootstrap resamples students conditional on fitted models.'])
    Path(a.out).write_text(json.dumps(report,indent=2,default=lambda x:x.item()));print(json.dumps(report,indent=2,default=lambda x:x.item()),flush=True)
if __name__=='__main__':main()
