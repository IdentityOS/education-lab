"""Post-result diagnostic: original-response mastery-section grouping. Local only."""
import argparse,json
import pandas as pd
def audit(path):
    cols=['user_id','order_id','assignment_id','sequence_id','type','original','correct']
    d=pd.read_csv(path,encoding='latin1',usecols=cols)
    d=d[d.original.eq(1)&d.correct.isin([0,1])].copy()
    original=len(d)
    assert not d[cols[:4]].isna().any().any()
    assert d.groupby(['user_id','order_id'])[['assignment_id','sequence_id','correct','type']].nunique().max().max()==1
    d=d.drop_duplicates(['user_id','order_id'])
    k=['user_id','assignment_id','sequence_id']
    d=d[d.type.eq('MasterySection')].sort_values(k+['order_id'])
    g=d.groupby(k,sort=False);d['n']=g.cumcount()+1;d['length']=g.correct.transform('size')
    d['streak3']=d.correct.eq(1)&g.correct.shift().eq(1)&g.correct.shift(2).eq(1)
    last=d[d.n==d.length];first=d[d.streak3].drop_duplicates(k)
    return {'original_records':original,'unique_mastery_events':len(d),'groups':len(last),
            'shorter_than_three':int(last.length.lt(3).sum()),'ends_three':int(last.streak3.sum()),
            'ever_three':len(first),'first_three_terminal':int(first.n.eq(first.length).sum()),
            'continue_after_first_three':int(first.n.lt(first.length).sum())}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');a=p.parse_args();print(json.dumps(audit(a.csv)))
