import unittest
from datetime import datetime, timezone
from empirical_event_bridge import Observation,project,recover
class BridgeTests(unittest.TestCase):
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    def test_round_trip(self):
        for y in (0,1):
            o=Observation(y,20740,0,1);self.assertEqual(recover(project('run',1,0,o,self.start)),o)
    def test_no_invention(self):
        for o in [Observation(1,-1,0,1),Observation(0,100,1,1),Observation(0,100,0,2)]:self.assertEqual(project('run',1,0,o,self.start),[])
    def test_ids_unique_and_deterministic(self):
        o=Observation(1,5,0,1);a=project('run',1,0,o,self.start);b=project('run',1,1,o,self.start);self.assertEqual(a,project('run',1,0,o,self.start));self.assertEqual(len({e['id'] for e in a+b}),6)
    def test_isolated(self):
        o=Observation(1,5,0,1);a=project('run',1,0,o,self.start);b=project('run',2,0,o,self.start);self.assertNotEqual(a[0]['actor'],b[0]['actor'])
    def test_corrupt_reference_rejected(self):
        e=project('run',1,0,Observation(1,100,0,1),self.start);e[2]['object']='wrong';self.assertRaises(ValueError,recover,e)
