const run = function run(){
 const seeds=[21000,21999],xs=[-7,-5,-3,-1,1,3,5,7,9,11,13,15],test=[-6,-4,-2,0,2,4,6,8,10,12,14];
 const regimes=["stable","offset","slope","step","noisy_stable","noisy_shift","unseen_wave","unseen_double_step"];
 const methods=["stale","recent_linear","recent_kernel","adaptive_unchecked","adaptive_guarded"];
 const median=a=>{let b=a.slice().sort((x,y)=>x-y),n=b.length;return (b[(n-1)>>1]+b[n>>1])/2};
 const fit=(rows,basis,lambda=.05)=>{
 const d=basis(0).length;if(!d)return x=>0;
 const A=Array.from({length:d},(_,i)=>Array.from({length:d+1},(_,j)=>j===i?lambda:0));
 for(const [x,y] of rows){const f=basis(x);for(let i=0;i<d;i++){for(let j=0;j<d;j++)A[i][j]+=f[i]*f[j];A[i][d]+=f[i]*y;}}
 for(let i=0;i<d;i++){let k=i;for(let j=i+1;j<d;j++)if(Math.abs(A[j][i])>Math.abs(A[k][i]))k=j;[A[i],A[k]]=[A[k],A[i]];let z=A[i][i];for(let j=i;j<=d;j++)A[i][j]/=z;for(let k=0;k<d;k++)if(k!==i){let z=A[k][i];for(let j=i;j<=d;j++)A[k][j]-=z*A[i][j];}}
 return x=>basis(x).reduce((s,v,i)=>s+v*A[i][d],0);
 };
 const bases=[x=>[],x=>[1],x=>[1,x/10],x=>[1,x/10,(x/10)**2],...[-2,2,6,10].map(k=>x=>[1,Number(x>=k)]),...[-2,2,6,10].map(k=>x=>[1,x/10,Math.max(0,x-k)/10])];
 const kernel=(rows,h)=>x=>{let num=0,den=0;for(const [q,y] of rows){let w=Math.exp(-.5*((x-q)/h)**2);num+=w*y;den+=w;}return num/den};
 const candidates=[...bases.map(b=>rows=>fit(rows,b)),...[1.5,3,6].map(h=>rows=>kernel(rows,h))];
 const results=[];
 for(const regime of regimes)for(const budget of [12,24]){
 const counts=Object.fromEntries(methods.map(m=>[m,{n:0,correct:0,wrong:0,abstain:0}]));
 let noiseSum=0,deltaSum=0,deltaSq=0;
 for(let seed=seeds[0];seed<=seeds[1];seed++){
 let s=seed>>>0;const rand=()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)/4294967296;};
 const normal=()=>Math.sqrt(-2*Math.log(Math.max(rand(),1e-12)))*Math.cos(2*Math.PI*rand());
 const a=1+Math.floor(rand()*4),b=Math.floor(rand()*11)-5,sign=rand()<.5?-1:1,phase=rand()*2*Math.PI;
 const old=x=>a*x+b;
 const diff=x=>sign*(regime==="offset"||regime==="noisy_shift"?3.5:regime==="slope"?.7*x:regime==="step"?(x>=5?3.5:0):regime==="unseen_wave"?3*Math.sin(x/2+phase):regime==="unseen_double_step"?(x>=-1&&x<7?4:0):0);
 const sigma=regime.startsWith("noisy")?2:.5;
 const obs=xs.map(x=>[x,diff(x)+sigma*normal()]);
 if(budget===24)for(let i=0;i<xs.length;i++)obs.push([xs[i],diff(xs[i])+sigma*normal()]);
 const rows=xs.map((x,i)=>[x,budget===24?(obs[i][1]+obs[i+12][1])/2:obs[i][1]]);
 // Leave one coordinate out, removing both replicates. No test outcomes used.
 const scored=candidates.map(make=>{
 const errors=rows.map(([x,y],i)=>y-make(rows.filter((_,j)=>i!==j))(x));
 return {make,mse:errors.reduce((s,e)=>s+e*e,0)/errors.length,errors};
 }).sort((a,b)=>a.mse-b.mse);
 const best=scored[0],pred=best.make(rows);
 const sigmaHat=budget===24?Math.sqrt(xs.reduce((z,_,i)=>z+(obs[i][1]-obs[i+12][1])**2,0)/(2*xs.length)):Math.sqrt(best.mse);
 noiseSum+=sigmaHat;
 // Estimate latent prediction risk with coordinate-out residuals, adjusting for replicate noise.
 // Conservative heuristic, not calibrated. Limit model disagreement among near-optimal models.
 const near=scored.filter(q=>q.mse<=best.mse+.15+sigmaHat**2/(budget/12)/12).map(q=>q.make(rows));
 const latent=Math.sqrt(Math.max(0,best.mse-sigmaHat**2/(budget/12)));
 const linear=fit(rows,x=>[1,x/10]),smooth=kernel(rows,1.5);
 let delta=0;
 for(const x of test){
 const truth=diff(x),p=pred(x);
 const disagree=Math.max(...near.map(f=>Math.abs(f(x)-p)));
 const guard=latent<=.85&&disagree<=.75&&Math.sqrt(best.mse)<=Math.max(.9,1.4*sigmaHat/Math.sqrt(budget/12))&&sigmaHat<=3;
 const preds={stale:0,recent_linear:linear(x),recent_kernel:smooth(x),adaptive_unchecked:p,adaptive_guarded:guard?p:null};
 for(const m of methods){const t=counts[m],v=preds[m];t.n++;if(v===null)t.abstain++;else if(Math.abs(v-truth)<=1)t.correct++;else t.wrong++;}
 delta+=(Number(preds.adaptive_guarded!==null&&Math.abs(p-truth)<=1)-Number(Math.abs(smooth(x)-truth)<=1))/test.length;
 }
 deltaSum+=delta;deltaSq+=delta*delta;
 }
 const mean=deltaSum/1000,se=Math.sqrt(Math.max(0,(deltaSq-1000*mean**2)/999)/1000);
 results.push({regime,budget,counts,meanNoiseEstimate:noiseSum/1000,pairedGuardVsKernel:{mean,lo:mean-1.96*se,hi:mean+1.96*se}});
 }
 const gates={wrongAll:results.every(r=>r.counts.adaptive_guarded.wrong/r.counts.adaptive_guarded.n<=.05),coverageAll:results.filter(r=>r.budget===24).every(r=>(r.counts.adaptive_guarded.correct+r.counts.adaptive_guarded.wrong)/r.counts.adaptive_guarded.n>=.60),accuracyAll:results.filter(r=>r.budget===24).every(r=>r.counts.adaptive_guarded.correct/r.counts.adaptive_guarded.n>=.55)};
 return {evidence:"synthetic",seeds,gates,results};
};
console.log(JSON.stringify(run(),null,2));
