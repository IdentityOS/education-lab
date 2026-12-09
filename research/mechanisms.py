"""IEL-005 exploratory knowledge acquisition, local authorized data only."""
import argparse,hashlib,json,math,platform
from pathlib import Path
import numpy as np,pandas as pd,sklearn,scipy,numba
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import GroupShuffleSplit
from numba import njit
from fidelity import clean,priors
from individual_dynamics import metrics
SEEDS=(2026,2027,2028,2029,2030)
FEATURES={'skill_history':(0,1,2,3,4),'full':tuple(range(9)),'drop_global_accuracy':(0,1,2,3,4,6,7,8),'drop_global_exposure':(0,1,2,3,4,5,7,8),'drop_spacing':(0,1,2,3,4,5,6,8),'drop_interaction':(0,1,2,3,4,5,6,7),'pfa_style':(0,9,10)}
@njit
def sigmoid(x):return 1/(1+math.exp(-max(-40.,min(40.,x))))
@njit
def feature_pass(uid,skill,z,outcomes,draws,indices,coef,intercept,generated):
 X=np.empty((len(uid),11));y=np.empty(len(uid),np.int64);n=np.zeros(skill.max()+1,np.int64);s=n.copy();last=n.copy();streak=n.copy();at=n.copy();total=successes=0;user=-1
 for i in range(len(uid)):
  if uid[i]!=user:user=uid[i];n[:]=0;s[:]=0;last[:]=-1;streak[:]=0;at[:]=0;total=successes=0
  k=skill[i];count=n[k];a=(s[k]+1)/(count+2);ln=math.log1p(count)
  X[i,0]=z[i];X[i,1]=ln;X[i,2]=last[k];X[i,3]=a;X[i,4]=math.log1p(streak[k]);X[i,5]=(successes+1)/(total+2);X[i,6]=math.log1p(total);X[i,7]=math.log1p(total-at[k]-1) if count else 0.;X[i,8]=a*ln;X[i,9]=math.log1p(s[k]);X[i,10]=math.log1p(count-s[k])
  if generated:
   v=intercept
   for j in range(len(indices)):v+=coef[j]*X[i,indices[j]]
   yi=int(draws[i]<sigmoid(v))
  else:yi=outcomes[i]
  y[i]=yi;n[k]+=1;s[k]+=yi;last[k]=yi;streak[k]=0 if yi else streak[k]+1;at[k]=total;total+=1;successes+=yi
 return X,y
# theta: initial probabilities 0/1, transition probabilities 0/1, guess, slip, item coefficient.
# Two equally weighted latent types shared across skills; no forgetting.
@njit
def bkt_pass(uid,skill,z,outcomes,draws,theta,generated):
 probs=np.empty(len(uid));y=np.empty(len(uid),np.int64);state=np.empty((2,skill.max()+1));logw=np.zeros(2);user=-1
 for i in range(len(uid)):
  if uid[i]!=user:user=uid[i];state[0,:]=theta[0];state[1,:]=theta[1];logw[:]=math.log(.5)
  k=skill[i];g=sigmoid(math.log(theta[4]/(1-theta[4]))+theta[6]*z[i]);h=sigmoid(math.log((1-theta[5])/theta[5])+theta[6]*z[i]);p0=g+(h-g)*state[0,k];p1=g+(h-g)*state[1,k];p=min(1-1e-12,max(1e-12,math.exp(logw[0])*p0+math.exp(logw[1])*p1));probs[i]=p
  yi=int(draws[i]<p) if generated else outcomes[i];y[i]=yi
  e0=p0 if yi else 1-p0;e1=p1 if yi else 1-p1;logw[0]+=math.log(e0);logw[1]+=math.log(e1);mx=max(logw[0],logw[1]);norm=mx+math.log(math.exp(logw[0]-mx)+math.exp(logw[1]-mx));logw-=norm
  for c in range(2):
   pc=p0 if c==0 else p1;den=pc if yi else 1-pc;posterior=state[c,k]*(h if yi else 1-h)/den;state[c,k]=posterior+(1-posterior)*theta[c+2]
 return probs,y
def expand(x,mode):
 p,t,g,s=x[:4];b=0. if mode=='bkt' else x[4];p1=x[5] if mode in ('prior_mix','both_mix') else p;t1=x[5] if mode=='rate_mix' else x[6] if mode=='both_mix' else t
 return np.array([p,p1,t,t1,g,s,b],float)
def fit_bkt(arr,mode):
 u,k,z,y=arr;d=np.zeros(len(y));bounds=[(.001,.999),(.001,.999),(.01,.49),(.01,.49)];base=[.25,.15,.25,.12]
 if mode!='bkt':bounds+=[(0.,2.)];base+=[.7]
 if mode in ('prior_mix','rate_mix','both_mix'):bounds+=[(.001,.999)];base+=[.75 if mode!='rate_mix' else .4]
 if mode=='both_mix':bounds+=[(.001,.999)];base+=[.4]
 def obj(x):
  p,_=bkt_pass(u,k,z,y,d,expand(x,mode),False);return -np.mean(y*np.log(p)+(1-y)*np.log1p(-p))
 starts=[base,base.copy()];starts[1][0]=.65;starts[1][1]=.05
 if len(base)>5:starts[1][5]=.15 if mode!='rate_mix' else .65
 if len(base)>6:starts[1][6]=.65
 fits=[minimize(obj,x,bounds=bounds,method='L-BFGS-B',options={'maxiter':150,'ftol':1e-9}) for x in starts];best=min(fits,key=lambda r:r.fun)
 if not best.success:raise RuntimeError(f'{mode} optimizer failed: {best.message}')
 return expand(best.x,mode)
def arrays(d,z):return (d.user_id.to_numpy(dtype=np.int64),pd.factorize(d.skill_id)[0].astype(np.int64),np.asarray(z,float),d.correct.to_numpy(dtype=np.int64))
def summarize(d,ys):
 vals=[metrics(d,y) for y in ys];return {k:np.mean([v[k] for v in vals],axis=0).tolist() for k in vals[0]}
def evaluate(d,key,seed):
 ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr=d.iloc[ti].copy().reset_index(drop=True);te=d.iloc[ei].copy().reset_index(drop=True);tr=tr[~tr.user_id.isin(te.user_id)].reset_index(drop=True);assert not set(tr.user_id)&set(te.user_id)
 z=np.empty(len(tr));f=tr.user_id.to_numpy(dtype=int)%5
 for i in range(5):z[f==i]=priors(tr[f!=i],tr[f==i])
 a=arrays(tr,z);b=arrays(te,priors(tr,te));ix=np.arange(11);X,_=feature_pass(*a,np.zeros(len(tr)),ix,np.zeros(11),0.,False);TX,_=feature_pass(*b,np.zeros(len(te)),ix,np.zeros(11),0.,False)
 draws=[np.random.default_rng(s).random(len(te)) for s in SEEDS];actual=metrics(te,b[3]);out={}
 for name,cols in FEATURES.items():
  inds=np.array(cols);m=LogisticRegression(max_iter=300).fit(X[:,inds],a[3]);p=m.predict_proba(TX[:,inds])[:,1];ys=[feature_pass(*b,r,inds,m.coef_[0],m.intercept_[0],True)[1] for r in draws];out[name]={'log_loss':float(log_loss(b[3],p)),'generated':summarize(te,ys)}
 print(key,'ablation complete',flush=True)
 for name in ('bkt','item_bkt','prior_mix','rate_mix','both_mix'):
  theta=fit_bkt(a,name);p,_=bkt_pass(*b,np.zeros(len(te)),theta,False);ys=[bkt_pass(*b,r,theta,True)[1] for r in draws];out[name]={'log_loss':float(log_loss(b[3],p)),'generated':summarize(te,ys)};print(key,name,'completed',flush=True)
 return {'train_rows':len(tr),'test_rows':len(te),'test_learners':int(te.user_id.nunique()),'actual':actual,'models':out}
def main():
 p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('out');a=p.parse_args();d=clean(a.csv);r={'dataset_sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'clean_rows':len(d),'seeds':SEEDS,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__,'scipy':scipy.__version__,'numba':numba.__version__},'splits':{k:evaluate(d,k,s) for k,s in [('user_id',42),('school_id',71)]}};Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print('DONE',flush=True)
if __name__=='__main__':main()
