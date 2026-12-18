"""Descriptive scheduled follow-ups, conditional on a valid first mark."""
import hashlib,json,sys,zipfile
from pathlib import Path
import pandas as pd
p=Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4'
with zipfile.ZipFile(p) as z:
    a=pd.read_csv(z.open('assessments.csv'),na_values=['?'])
    x=pd.read_csv(z.open('studentAssessment.csv'),na_values=['?'])
a=a[(a.code_presentation=='2014J')&(a.assessment_type!='Exam')].dropna(subset=['date'])
a=a.sort_values(['date','id_assessment']).drop_duplicates(['code_module','date'])
a['order']=a.groupby('code_module').cumcount()
d=x[x.is_banked==0].merge(a[a.order<2],on='id_assessment',validate='m:1')
keys=['code_module','id_student']
b=d[d.order==0].dropna(subset=['score'])[keys+['score']].merge(
    d[d.order==1][keys+['score']],on=keys,how='left',indicator=True,validate='1:1',suffixes=['','_next'])
b['low']=b.score<40
b['submitted']=b._merge=='both'
b['passed']=(b.score_next>=40).where(b.score_next.notna()).astype(float)
def summary(g):
    return dict(first=len(g),submitted=int(g.submitted.sum()),graded=int(g.passed.count()),
                submission_rate=g.submitted.mean(),conditional_pass=g.passed.mean())
print(json.dumps({str(k):summary(v) for k,v in b.groupby('low')},indent=2))
