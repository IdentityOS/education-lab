"""IEL 0.1: synthetic, hypothesis-generating model; not validated against children."""
import json, math, random, statistics, time
from pathlib import Path
SKILLS=['Fractions','Decimals','Ratios','Percentages','Expressions','Equations']; POLICIES=['fixed','reactive','persistent']; DAYS=60; SLOTS=12; N=48; SEEDS=list(range(31,51))
SCAFFOLD_ENGAGEMENT=.08; SCAFFOLD_ACCURACY=.12; HABIT_GAIN=.025
def clip(x):return min(1,max(0,x))
def avg(x):return sum(x)/len(x)
def u(seed,i,d,k,c):
 x=(seed*73856093 ^ i*19349663 ^ (d+100)*83492791 ^ k*2654435761 ^ c*1597334677)&0xffffffff
 x=((x^(x>>16))*0x7feb352d)&0xffffffff;x=((x^(x>>15))*0x846ca68b)&0xffffffff;return (x^(x>>16))/2**32
def create(seed,i):
 r=random.Random(f'{seed}:{i}');return dict(id=i,age=r.randint(11,13),rate=r.uniform(.055,.16),decay=r.uniform(.012,.042),attention=r.uniform(.48,.88),reward=r.uniform(.07,.22),perseverance=r.uniform(.35,.8),knowledge=[r.uniform(.06,.52) for _ in SKILLS],motivation=r.uniform(.4,.8),fatigue=0.,habit=r.uniform(.02,.22),estimate=[.3]*6,last=[-7]*6,count=[0]*6,correct=[0]*6,previous=None,events=[],attempts=0,distracted=0,breaks=0,claims=0,false_claims=0)
def choose(s,d,k,p):
 fixed=(d//3+k//4)%6;prev=s['previous']
 if p=='fixed':return fixed,'practice'
 if k in (5,9) and prev is not None and not prev[1]:return fixed,'break'
 if p=='reactive':return (prev[0],'scaffold') if prev and prev[1] and not prev[2] else (fixed,'practice')
 risk=[s['estimate'][j]*math.exp(-.025*max(0,d-s['last'][j])) for j in range(6)]
 j=min(range(6),key=lambda j:risk[j]-.012*min(10,d-s['last'][j])+.009*s['count'][j]/max(1,d+1));return j,'scaffold' if risk[j]<.43 else 'practice'
def decay(s,days=1):s['knowledge']=[x*math.exp(-s['decay']*days) for x in s['knowledge']]
def day(s,seed,d,p,trace=False):
 i=s['id'];decay(s);
 if p=='daily_reset':s['estimate']=[.3]*6;s['last']=[d-7]*6;s['count']=[0]*6;s['correct']=[0]*6
 s['fatigue']=0.;s['motivation']=.85*s['motivation']+.15*.65;s['previous']=None;shock=u(seed,0,d,0,1)*.18
 for k in range(SLOTS):
  j,a=choose(s,d,k,p);engaged=ok=None
  if a=='break':s['fatigue']=max(0,s['fatigue']-.24);s['breaks']+=1;s['previous']=None
  else:
   pe=clip(s['attention']+.27*(s['motivation']-.5)-.42*s['fatigue']-.30*s['habit']-shock+(SCAFFOLD_ENGAGEMENT if a=='scaffold' else 0));engaged=u(seed,i,d,k,2)<max(.05,pe);before=s['knowledge'][j]
   if engaged:
    pc=clip(.18+.72*before-.12*s['fatigue']+(SCAFFOLD_ACCURACY if a=='scaffold' else 0));ok=u(seed,i,d,k,3)<pc;s['attempts']+=1
    effort=(.65+.35*s['perseverance'])*(1-.35*s['fatigue']);s['knowledge'][j]=clip(before+s['rate']*(1-before)*effort*(1.15 if ok else .8));s['motivation']=clip(s['motivation']+s['reward']*(int(ok)-s['motivation'])*.25);s['habit']*=.965;s['fatigue']=clip(s['fatigue']+.048)
    if p in ('persistent','daily_reset'):
     prior=s['estimate'][j]*math.exp(-.025*max(0,d-s['last'][j]));guess=.30 if a=='scaffold' else .18;slip=.10;num=prior*((1-slip) if ok else slip);den=num+(1-prior)*(guess if ok else 1-guess);post=num/max(den,1e-9);s['estimate'][j]=clip(post+(1-post)*.08)
    s['last'][j]=d;s['count'][j]+=1;s['correct'][j]+=int(ok)
    if p not in ('persistent','daily_reset'):s['estimate'][j]=(s['correct'][j]+1)/(s['count'][j]+2)
    if s['estimate'][j]>=.85:s['claims']+=1;s['false_claims']+=int(s['knowledge'][j]<.70)
   else:s['distracted']+=1;s['habit']=clip(s['habit']+HABIT_GAIN);s['motivation']=clip(s['motivation']-.018*(1-s['perseverance']));s['fatigue']=clip(s['fatigue']+.015)
   s['previous']=[j,engaged,ok]
  if trace:s['events'].append(dict(day=d+1,slot=k+1,action=a,skill=SKILLS[j],engaged=engaged,correct=ok,knowledge=round(s['knowledge'][j],3),estimate=round(s['estimate'][j],3),motivation=round(s['motivation'],3),fatigue=round(s['fatigue'],3)))
def test(s,seed,d):return avg([int(u(seed,s['id'],d,j*8+k,4)<(.15+.75*s['knowledge'][j])) for j in range(6) for k in range(8)])
def cohort(seed,p,n=N,days=DAYS,checkpoint=False):
 ss=[create(seed,i) for i in range(n)];pre=avg([test(s,seed,-1) for s in ss]);history=[]
 for d in range(days):
  for s in ss:day(s,seed,d,p,seed==SEEDS[0] and s['id']<3)
  history.append(dict(day=d+1,knowledge=avg([avg(s['knowledge']) for s in ss]),motivation=avg([s['motivation'] for s in ss]),engagement=avg([s['attempts']/((d+1)*SLOTS) for s in ss])))
  if checkpoint and d==days//2-1:
   path=Path('checkpoint_test.json');path.write_text(json.dumps(ss));ss=json.loads(path.read_text());path.unlink()
 post=avg([test(s,seed,days) for s in ss]);latent=avg([avg(s['knowledge']) for s in ss]);m={k:sum(s[k] for s in ss) for k in ['attempts','distracted','breaks','claims','false_claims']}
 for s in ss:decay(s,14)
 total=n*days*SLOTS;return dict(seed=seed,policy=p,pre=pre,post=post,delayed=avg([test(s,seed,days+14) for s in ss]),latent=latent,engagement=m['attempts']/total,distraction=m['distracted']/total,break_rate=m['breaks']/total,attempts=m['attempts'],claims=m['claims'],false_claims=m['false_claims'],history=history,learners=[dict(id=s['id'],age=s['age'],events=s['events']) for s in ss[:3]] if seed==SEEDS[0] else [])
def main():
 start=time.perf_counter();runs=[cohort(seed,p) for seed in SEEDS for p in POLICIES];sums={};diffs={}
 for p in POLICIES:
  rows=[r for r in runs if r['policy']==p];sums[p]={k:avg([r[k] for r in rows]) for k in ['pre','post','delayed','latent','engagement','distraction','break_rate','attempts']};sums[p]['claims']=sum(r['claims'] for r in rows);sums[p]['false_claim_rate']=sum(r['false_claims'] for r in rows)/sums[p]['claims'] if sums[p]['claims'] else None
  if p!='fixed':
   a={r['seed']:r for r in rows};b={r['seed']:r for r in runs if r['policy']=='fixed'};diffs[p]={}
   for k in ['post','delayed','engagement']:
    dd=[a[s][k]-b[s][k] for s in a];mu=avg(dd);half=2.093*statistics.stdev(dd)/math.sqrt(len(dd));diffs[p][k]=[mu,mu-half,mu+half]
 checks=dict(checkpoint_exact=cohort(31,'persistent',6,10)==cohort(31,'persistent',6,10,True),matched_pretests=all(len({r['pre'] for r in runs if r['seed']==s})==1 for s in SEEDS),bounded_outcomes=all(0<=r[k]<=1 for r in runs for k in ['pre','post','delayed','latent','engagement','distraction','break_rate']),slot_accounting=all(abs(r['engagement']+r['distraction']+r['break_rate']-1)<1e-9 for r in runs));assert all(checks.values()),checks
 payload=dict(config=dict(students=N,days=DAYS,slots=SLOTS,seeds=SEEDS,policies=POLICIES,skills=SKILLS),summary=sums,paired_differences=diffs,checks=checks,runs=runs,elapsed_seconds=round(time.perf_counter()-start,3));Path('results.json').write_text(json.dumps(payload,separators=(',',':')));print(json.dumps({k:v for k,v in payload.items() if k!='runs'},indent=2))
if __name__=='__main__':main()
