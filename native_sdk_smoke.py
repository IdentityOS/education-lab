"""Mandatory native SDK smoke, with a fresh Python interpreter on resume.
Run only in a dedicated temporary store. Imports real IdentityOS, no mocks.
"""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
from native_identity_bridge import IdentityPopulation,model_fingerprint,NAMESPACE,PIN
from learner_engine import Engine,Learner

COUNT=30
STEPS=60
SPLIT=23

def fixture():
    return Engine().fit([(u,1+j%3,1+j%9,int((u+j)%4!=0),1000+u*10+j,0,1) for u in range(1,101) for j in range(18)])

def advance(engine,s,start,end):
    return [engine.step(s,1+j%3,1+j%9) for j in range(start,end)]

def child(root,ids):
    e=fixture();pop=IdentityPopulation(root,model_fingerprint(e));n=0
    for idx,i in enumerate(ids):
        x=pop.load(i);expected=Learner(9000+idx);advance(e,expected,0,SPLIT)
        assert x.checkpoint()==expected.checkpoint();old=x.checkpoint();branch=pop.fork(i)
        assert pop.load(branch).checkpoint()==old
        assert advance(e,x,SPLIT,STEPS)==advance(e,expected,SPLIT,STEPS)
        pop.commit(i,x,expected_checkpoint=old)
        assert pop.load(i).checkpoint()==expected.checkpoint();assert pop.load(branch).checkpoint()==old
        assert pop.read(branch)['parent']['identity']==i
        n+=STEPS-SPLIT
    print(json.dumps({'native_identities':len(ids),'exact_resumed_events':n,'isolated_forks':len(ids),'status':'PASS'}))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--child-root');parser.add_argument('--ids');a=parser.parse_args()
    import identityos
    from runtime.persistence import JSONFileBackend
    assert identityos.__version__=='2.1.0', 'unexpected SDK version'
    if a.child_root:return child(a.child_root,json.loads(Path(a.ids).read_text()))
    with tempfile.TemporaryDirectory(prefix='iel-native-') as d:
        root=Path(d)/'native-store';e=fixture();pop=IdentityPopulation(root,model_fingerprint(e),create=True);assert isinstance(pop.backend,JSONFileBackend);ids=[]
        for idx in range(COUNT):
            i=pop.create(9000+idx);ids.append(i);x=pop.load(i);old=x.checkpoint();expected=Learner(9000+idx)
            assert advance(e,x,0,SPLIT)==advance(e,expected,0,SPLIT);pop.commit(i,x,expected_checkpoint=old)
        idfile=Path(d)/'synthetic_ids.json';idfile.write_text(json.dumps(ids));r=subprocess.run([sys.executable,__file__,'--child-root',str(root),'--ids',str(idfile)],check=True,capture_output=True,text=True)
        # Runtime may emit diagnostic lines; only the final aggregate JSON is used.
        evidence=json.loads(r.stdout.strip().splitlines()[-1]);evidence.update(sdk_version=identityos.__version__,required_source_pin=PIN,matched_pre_restart_events=COUNT*SPLIT,fixture='synthetic only',network_inference_calls=0)
        print(json.dumps(evidence,sort_keys=True))
if __name__=='__main__':main()
