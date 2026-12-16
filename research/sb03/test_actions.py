import sys
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from copy import deepcopy
from tempfile import TemporaryDirectory
import unittest
from actions import PLUGIN, registry, summarize

class Contract(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir,Path.cwd())
        os.chdir(ROOT)
        self.rows=[dict(case=i,study='fixture',contrast=ctx,context=ctx,measure=r['measure'],
                   a=dict(action=r['left'],mean=.625),b=dict(action=r['right'],mean=.5))
                   for i,r in registry().items() for ctx in r['contexts'].split(',')]

    def test_all(self):
        opts=dict(development=self.rows,source='synthetic arithmetic only')
        p=PLUGIN.freeze_protocol(PLUGIN.default_protocol('unit','test','',opts),'frozen')
        with TemporaryDirectory() as temp:
            r=PLUGIN.run_split(p,'development',store_root=temp)
            with self.assertRaises(ValueError):
                PLUGIN.run_split(p,'development',store_root=temp)
        self.assertEqual(len(r['results']),45)
        for v in r['results'].values():
            self.assertFalse(v['missing'])
            for g in v['by_context'].values():
                self.assertEqual(g['difference'],.125)
        p['actions']['S06']['left']='bogus'
        with self.assertRaises(ValueError):
            PLUGIN.validate_protocol(p,require_frozen=True)

    def test_missing(self):
        self.assertTrue(all(not x['by_context'] for x in summarize([]).values()))

    def test_rejection(self):
        x=self.rows[0]
        for field,value in [('mean',float('nan')),('action',x['b']['action']),('mean',True),('mean',1.1)]:
            r=deepcopy(x)
            r['a'][field]=value
            with self.assertRaises(ValueError):
                summarize([r])
        with self.assertRaises(ValueError):
            summarize([x,x])
        with self.assertRaises(ValueError):
            PLUGIN.default_protocol('unit','test','',dict(development=[x],confirmation=[x],source='test'))

    def test_weighting(self):
        x=self.rows[0]
        y=deepcopy(x)
        y['study']='different'
        y['a']['mean']=.375
        z=dict(x,contrast='another')
        v=summarize([x,y,z])['S06']['by_context']['simple']
        self.assertEqual(v['difference'],0)
