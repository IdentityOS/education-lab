"""Exploratory attribution of SB04's reversal, using previously seen outcomes."""
from research.sb04.contest import features, replay, LogisticRegression, pd, Path, sys, json

a,b=map(features,replay(Path(sys.argv[1])))
a,b=a[a.n>0],b[b.n>0].copy()
def design(x):
    return pd.concat([pd.get_dummies(x.m,dtype=float),x[['last']]],axis=1)
last=LogisticRegression(max_iter=1000,tol=1e-9).fit(design(a),a.y).predict_proba(design(b))[:,1]
base=b.m.map(a.groupby('m').y.mean())
b['difference']=(last-b.y)**2-(base-b.y)**2
b['weight']=1/b.groupby('u').y.transform('size')/b.u.nunique()
b['contribution']=b.difference*b.weight
assert abs(b.contribution.sum()-0.0011495741057594693)<1e-9
b['prediction']=last
b['band']=pd.cut(b['last'],[-1,.399,.599,.799,1],labels=['0-39','40-59','60-79','80-100'])
b['BBB']=b.m=='BBB'
summary=[]
for (module,band),x in b.groupby(['BBB','band'],observed=True):
    if x.u.nunique()<30:
        continue
    summary.append(dict(group='BBB' if module else 'other',previous=band,
                        learners=x.u.nunique(),rows=len(x),mean_probability=x.prediction.mean(),
                        pass_rate=x.y.mean(),contribution=x.contribution.sum()))
import zipfile,pandas as pd
with zipfile.ZipFile(sys.argv[1]) as z:
    x=pd.read_csv(z.open('studentAssessment.csv'),na_values=['?']).merge(pd.read_csv(z.open('assessments.csv')))
seen=x[x.code_presentation.str.startswith('2013')].id_student
v=x[(x.assessment_type!='Exam')&(x.is_banked==0)&x.score.notna()]
v=v[(v.code_presentation=='2014J')&~v.id_student.isin(seen)&v.code_module.isin(b.m.unique())]
keys=['id_student','code_module']
v=v.sort_values(keys+['date_submitted','id_assessment']).drop_duplicates(keys+['date_submitted']).copy()
v['previous']=v.groupby(keys).id_assessment.shift()
v['prior_weight']=v.groupby(keys).weight.shift()
v=v.dropna(subset=['previous'])
assert (v.code_module.values==b.m.values).all() and (v.score.values==b.mark.values).all()
b['previous']=v.previous.values
b['prior_weight']=v.prior_weight.values
z=b[(b.previous==15020)&(b['last']<.4)]
assert z.u.nunique()>30 and (z.prior_weight==0).all()
detail=dict(rows=len(z),pass_rate=z.y.mean(),predicted=z.prediction.mean(),
            contribution=z.contribution.sum(),remaining=b.contribution.sum()-z.contribution.sum())
print(json.dumps(dict(groups=summary,by_module=b.groupby('m').contribution.sum().to_dict(),
                      after_low_15020=detail),indent=2))
