import tempfile, unittest
from pathlib import Path
import pandas as pd
from validate_v032 import folds, external, bootstrap, digest, score
from evaluate import LIMITS

class ValidationTests(unittest.TestCase):
    def test_all_schools_once_no_leakage(self):
        d=pd.DataFrame([(s*10+u,s) for s in range(10) for u in range(3)],columns=['user_id','school_id']);seen=[]
        for tr,te in folds(d):
            self.assertFalse(set(tr.user_id)&set(te.user_id));self.assertFalse(set(tr.school_id)&set(te.school_id));seen.extend(te.school_id.unique())
        self.assertEqual(sorted(seen),list(range(10)))
    def test_cross_school_rejected(self):
        d=pd.DataFrame({'user_id':[1]*5,'school_id':range(5)})
        with self.assertRaises(ValueError):list(folds(d))
    def test_missing_school_rejected(self):
        d=pd.DataFrame({'user_id':range(5),'school_id':[1,2,3,4,None]})
        with self.assertRaises(ValueError):list(folds(d))
    def test_school_count_rejected(self):
        d=pd.DataFrame({'user_id':range(4),'school_id':range(4)})
        with self.assertRaises(ValueError):list(folds(d))
    def test_bootstrap_reproducible(self):
        self.assertEqual(bootstrap([1]*5),{'schools':5,'mean':1.,'ci95':[1.,1.]});self.assertIsNone(bootstrap([1]*4))
    def test_invalid_score_rejected(self):
        a={k:1. for k in LIMITS};b=dict(a);b['correct']=float('nan')
        with self.assertRaises(ValueError):score(a,[b])
    def test_external_adapter(self):
        r=dict(user_id=1,skill_id=2,problem_id=3,correct=.5,ms_first_response=1000,hint_count=0,attempt_count=1,school_id=4,original=1,problem_log_id=9,start_time='2012-01-02',problem_type='algebra')
        data=[r,dict(r),dict(r,problem_log_id=8,correct=1,start_time='2012-01-01'),dict(r,problem_log_id=7,skill_id=3),dict(r,problem_log_id=7,skill_id=4),dict(r,problem_log_id=6,problem_type='open_response'),dict(r,problem_log_id=5,original=0),dict(r,problem_log_id=4,ms_first_response=-1)]
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'fixture.csv';pd.DataFrame(data).to_csv(f,index=False);d,a=external(f)
            self.assertEqual(d.problem_log_id.tolist(),[8,9]);self.assertEqual(d.correct.tolist(),[1,0]);self.assertEqual(a['excluded_rows'],6);self.assertEqual(len(digest(f)),64)
    def test_missing_schema_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'fixture.csv';f.write_text('x\n1\n')
            with self.assertRaises(ValueError):external(f)
if __name__=='__main__':unittest.main()
