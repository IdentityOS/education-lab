"""IEL-003: synthetic fixed-practice dose contrast with real TutorGym + AL."""
import contextlib,io,json,random,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from integrations.tutorgym.closed_loop import TRAIN,ASSESS,PIN,run_tasks
from integrations.tutorgym.retention_experiment import strict_problem
from integrations.tutorgym.intervention import Design,execute

class NativeAdapter:
    def __init__(self,root):
        from apprentice_learner.native import ApprenticeIdentityPopulation
        self.pop=ApprenticeIdentityPopulation(root,create=True)
    def initial(self,seed):
        import numpy as np
        random.seed(seed);np.random.seed(seed)
        return self.pop.create()
    def fork(self,initial): return self.pop.fork(initial)
    def fingerprint(self,state):
        from apprentice_learner.native import digest
        return digest(self.pop.checkpoint_of(state))
    def train(self,state,tasks):
        before=self.pop.checkpoint_of(state);agent=self.pop.load(state)
        run_tasks(agent,tasks,teaching=True)
        self.pop.commit(state,agent,expected_checkpoint=before)
        return state
    def assess(self,state,tasks):
        return [strict_problem(self.pop.load(state),p)["solved"] for p in tasks]

def main():
    with contextlib.redirect_stdout(io.StringIO()), tempfile.TemporaryDirectory(prefix="iel003-") as tmp:
        a=NativeAdapter(Path(tmp)/"store")
        seeds=(2026,2027,2028)
        null=execute(Design("identical-arm negative control",TRAIN[:3],TRAIN[:3],ASSESS,seeds),a)
        dose=execute(Design("three versus six practice problems",TRAIN[:3],TRAIN,ASSESS,seeds),a)
    print(json.dumps({"experiment":"IEL-003","pin":PIN,"null":null,"dose":dose,"status":"PASS"},sort_keys=True))
if __name__=="__main__":main()
