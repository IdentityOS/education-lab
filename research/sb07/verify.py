"""Offline regression checks. Invoke from the repository root."""
import json,tempfile,unittest
from pathlib import Path
import pandas as pd
from research.sb07 import lab

config=json.loads(Path(__file__).with_name('config.json').read_text())
def fixture():
    return pd.DataFrame([dict(participant=i,task='recall',confidence_bin=1,correct=i%2)
                         for i in range(40) for j in range(16)])

class Checks(unittest.TestCase):
    def test_split_and_revert(self):
        x=fixture()
        with tempfile.TemporaryDirectory() as d:
            r=lab.experiment(x,config,d,'study')
            a=lab.restore(d,'study',r['selected'])
            self.assertEqual(a['rules'],{'recall':0})
            self.assertEqual(a['parent'],r['original'])
            x.loc[x.index%16>=12,'correct']=1-x.correct
            s=lab.experiment(x,config,d,'study')
            self.assertEqual(s['trace'],r['trace'])
            self.assertGreater(s['loss']['selected'],s['loss']['baseline'])
            self.assertEqual(lab.restore(d,'study',r['selected']),a)
            b=lab.restore(d,'study',r['original'])
            self.assertEqual(b['rules'],{})
            new=pd.DataFrame([dict(participant='new',task='unknown',confidence_bin=3)])
            self.assertEqual(lab.applied(lab.inputs(a,lab.table(new,config,False)),a).iloc[0],.5)
            with self.assertRaises(ValueError):
                lab.restore(d,'other',r['original'])

    def test_custom(self):
        x=fixture().rename(columns={'correct':'chose','task':'domain'})
        c=dict(config,group='domain',target='chose',loss='log',features=[],minimum=41)
        with tempfile.TemporaryDirectory() as d:
            r=lab.experiment(x,c,d,'custom')
            self.assertEqual(r['change'],[0,0,0])
    def test_invalid(self):
        for change in [dict(features=['correct']),dict(options=[-1]),dict(margin=-.01),dict(loss='bogus')]:
            with self.assertRaises(ValueError):
                lab.check(dict(config,**change))
        x=fixture()
        x.loc[0,'correct']=2
        with self.assertRaises(ValueError):
            lab.table(x,config,True)

if __name__=='__main__':
    unittest.main()
