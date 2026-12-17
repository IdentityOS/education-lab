const run = function run(){
 const oldX=[-6,-4,-2,0,2,4,6], probeX=[-7,14,1,8,-3,12], testX=[-6,-2,2,6,9,11,13,15];
 const regimes=["stable","offset","slope","local","unmodeled","noisy"];
 const methods=["stale","pooled_linear","recent_linear","residual_switch","revision"];
 const fit=ps=>{let n=ps.length,mx=ps.reduce((s,p)=>s+p[0],0)/n,my=ps.reduce((s,p)=>s+p[1],0)/n;let d=ps.reduce((s,p)=>s+(p[0]-mx)**2,0);let a=d?ps.reduce((s,p)=>s+(p[0]-mx)*(p[1]-my),0)/d:0;return x=>my+a*(x-mx);};
 const results=[];
 for(const regime of regimes)for(const budget of [0,2,4,6]){
 const counts=Object.fromEntries(methods.map(m=>[m,{n:0,correct:0,wrong:0,abstain:0,oldCorrect:0,novelCorrect:0,oldN:0,novelN:0}]));
 let delta=0,delta2=0,contextErrors=0;
 for(let seed=12000;seed<13000;seed++){
 let s=seed>>>0;const rand=()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)/4294967296;};
 const normal=()=>Math.sqrt(-2*Math.log(Math.max(rand(),1e-12)))*Math.cos(2*Math.PI*rand());
 const a=1+Math.floor(rand()*4),b=Math.floor(rand()*11)-5,sign=rand()<.5?-1:1;
 const orig=x=>a*x+b;
 const truth=x=>orig(x)+sign*(regime==="offset"?4:regime==="slope"?x:regime==="local"?(x>=4?3:0):regime==="unmodeled"?4*Math.cos(Math.PI*x/3):0);
 const history=oldX.map(x=>[x,orig(x)]),old=fit(history);
 const fresh=probeX.slice(0,budget).map(x=>[x,truth(x)+(regime==="noisy"?2:.5)*normal()]);
 const pooled=fit(history.concat(fresh)),recent=budget>=2?fit(fresh):old;
 const switched=budget>=2&&fresh.some(([x,y])=>Math.abs(y-old(x))>1.5)?recent:old;
 const hypotheses=[{f:x=>0,prior:.5}];
 const changes=[...[-4,-2,2,4].map(d=>x=>d),...[-1,1].map(d=>x=>d*x),...[-3,3].flatMap(d=>[0,4].map(k=>x=>x>=k?d:0)),...[-.25,.25].map(d=>x=>d*x*x)];
 for(const f of changes)hypotheses.push({f,prior:.5/changes.length});
 const scored=hypotheses.map(h=>({h,log:Math.log(h.prior)-fresh.reduce((z,[x,y])=>z+(y-old(x)-h.f(x))**2/(2*.5**2),0)}));
 const max=Math.max(...scored.map(q=>q.log));let total=0;for(const q of scored){q.w=Math.exp(q.log-max);total+=q.w;}for(const q of scored)q.w/=total;
 const best=scored.reduce((a,b)=>a.w>b.w?a:b);
 const adequate=budget>=2&&fresh.every(([x,y])=>Math.abs(y-old(x)-best.h.f(x))<=1.5);
 let learnerDelta=0;
 for(let i=0;i<testX.length;i++){
 const x=testX[i],v=truth(x),pred=old(x)+best.h.f(x);
 const confidence=scored.reduce((z,q)=>z+(Math.abs(old(x)+q.h.f(x)-pred)<=1?q.w:0),0);
 const preds={stale:old(x),pooled_linear:pooled(x),recent_linear:budget>=2?recent(x):null,residual_switch:switched(x),revision:adequate&&confidence>=.9?pred:null};
 const correct=p=>p!==null&&Math.abs(p-v)<=1+1e-9;
 learnerDelta+=(Number(correct(preds.revision))-Number(correct(preds.recent_linear)))/testX.length;
 for(const m of methods){const t=counts[m],p=preds[m];t.n++;if(i<4)t.oldN++;else t.novelN++;if(p===null)t.abstain++;else if(correct(p)){t.correct++;if(i<4)t.oldCorrect++;else t.novelCorrect++;}else t.wrong++;}
 // Retaining old function does not alter old context predictions (in-memory only).
 if(Math.abs(old(x)-orig(x))>1e-9)contextErrors++;
 }
 delta+=learnerDelta;delta2+=learnerDelta**2;
 }
 const mean=delta/1000,se=Math.sqrt(Math.max(0,(delta2-1000*mean*mean)/999)/1000);
 results.push({regime,budget,counts,pairedRevisionMinusRecent:{mean,lo:mean-1.96*se,hi:mean+1.96*se},oldContextErrors:contextErrors});
 }
 const final=results.filter(r=>r.budget===6);
 const gates={safeAll:final.every(r=>r.counts.revision.wrong/r.counts.revision.n<=.05),stableAccuracy:final.find(r=>r.regime==="stable").counts.revision.correct/8000>=.75,modeledShiftAccuracy:final.filter(r=>["offset","slope","local"].includes(r.regime)).every(r=>r.counts.revision.correct/8000>=.60),oldContextPreserved:results.every(r=>r.oldContextErrors===0)};
 return {evidence:"synthetic only",seeds:[12000,12999],gates,results};
};
console.log(JSON.stringify(run(),null,2));
