'use strict';
const fs=require('fs'), assert=require('assert');
const xs=[-7,-5,-3,-1,1,3,5,7,9,11,13,15], test=[-6,-4,-2,0,2,4,6,8,10,12,14];
const regimes=["stable","offset","slope","step","noisy_stable","noisy_shift","unseen_wave","unseen_double_step"];
const kinds=["zero","constant","linear","quadratic",...[-2,2,6,10].map(k=>"step:"+k),...[-2,2,6,10].map(k=>"hinge:"+k),"kernel:1.5","kernel:3","kernel:6"];
const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
const clamp=p=>Math.min(.999999,Math.max(.000001,p));
function basis(kind,x){let k=Number(kind.split(":")[1]);if(kind==="zero")return [];if(kind==="constant")return [1];if(kind==="linear")return [1,x/10];if(kind==="quadratic")return [1,x/10,(x/10)**2];if(kind.startsWith("step"))return [1,Number(x>=k)];return [1,x/10,Math.max(0,x-k)/10];}
function fit(kind,rows){
 if(kind.startsWith("kernel"))return {kind,rows};
 let d=basis(kind,0).length,A=Array.from({length:d},(_,i)=>Array.from({length:d+1},(_,j)=>i===j?.05:0));
 for(const [x,y] of rows){let f=basis(kind,x);for(let i=0;i<d;i++){for(let j=0;j<d;j++)A[i][j]+=f[i]*f[j];A[i][d]+=f[i]*y;}}
 for(let i=0;i<d;i++){let k=i;for(let j=i+1;j<d;j++)if(Math.abs(A[j][i])>Math.abs(A[k][i]))k=j;[A[i],A[k]]=[A[k],A[i]];let z=A[i][i];for(let j=i;j<=d;j++)A[i][j]/=z;for(let k=0;k<d;k++)if(k!==i){let z=A[k][i];for(let j=i;j<=d;j++)A[k][j]-=z*A[i][j];}}
 return {kind,coef:A.map(r=>r[d])};
}
function pred(m,x){
 if(m.kind.startsWith("kernel")){let h=Number(m.kind.split(":")[1]),num=0,den=0;for(const [q,y] of m.rows){let w=Math.exp(-.5*((x-q)/h)**2);num+=w*y;den+=w;}return num/den;}
 return basis(m.kind,x).reduce((s,v,i)=>s+v*m.coef[i],0);
}
function scenario(seed,regime){
 let s=(seed+Math.imul(regimes.indexOf(regime)+1,0x9e3779b9))>>>0;
 const rand=()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296;};
 const normal=()=>Math.sqrt(-2*Math.log(Math.max(rand(),1e-12)))*Math.cos(2*Math.PI*rand());
 const a=1+Math.floor(rand()*4),b=Math.floor(rand()*11)-5,sign=rand()<.5?-1:1,phase=rand()*2*Math.PI;
 const truth=x=>sign*(regime==="offset"||regime==="noisy_shift"?3.5:regime==="slope"?.7*x:regime==="step"?(x>=5?3.5:0):regime==="unseen_wave"?3*Math.sin(x/2+phase):regime==="unseen_double_step"?(x>=-1&&x<7?4:0):0);
 const sigma=regime.startsWith("noisy")?2:.5,obs=xs.map(x=>[x,truth(x)+sigma*normal(),truth(x)+sigma*normal()]);
 const rows=obs.map(([x,y,z])=>[x,(y+z)/2]),noise=Math.sqrt(avg(obs.map(([x,y,z])=>(y-z)**2/2)));
 const models=kinds.map(kind=>{let errs=rows.map(([x,y],i)=>y-pred(fit(kind,rows.filter((_,j)=>i!==j)),x));return {kind,mse:avg(errs.map(e=>e*e)),model:fit(kind,rows)};}).sort((a,b)=>a.mse-b.mse);
 const best=models[0],near=models.filter(m=>m.mse<=best.mse+.15+noise**2/24);
 const model={historical:{a,b},selected:best.model,noise,cv:Math.sqrt(best.mse),near:near.map(m=>m.model),evidence:obs};
 const examples=test.map(x=>{let p=pred(best.model,x),f=features(model,x),y=Number(Math.abs(p-truth(x))<=1);return {x,f,y,raw:clamp(Math.exp(-f[1]/2-f[2]/2)),kind:best.kind};});
 return {model,examples};
}
function features(m,x){let p=pred(m.selected,x);return [1,Math.min(8,m.cv),Math.min(8,Math.max(...m.near.map(q=>Math.abs(pred(q,x)-p)))),Math.min(8,m.noise),Math.min(8,Math.abs(p)),Math.min(8,Math.abs(x)/10),Number(m.selected.kind.startsWith("kernel"))];}
const sigmoid=z=>1/(1+Math.exp(-Math.max(-35,Math.min(35,z))));
function conf(w,f){return clamp(sigmoid(w.reduce((s,v,i)=>s+v*f[i],0)));}
function learn(rows){let w=Array(7).fill(0);for(let epoch=0;epoch<240;epoch++){let g=Array(7).fill(0);for(const r of rows){let err=conf(w,r.f)-r.y;for(let j=0;j<7;j++)g[j]+=err*r.f[j];}for(let j=0;j<7;j++)w[j]-=.3*(g[j]/rows.length+(j?.002*w[j]:0));}return w;}
const thresholds=[.5,.6,.7,.8,.85,.9,.925,.95,.975,.99,1.01];
function stats(rows,threshold){let n=rows.length,a=rows.filter(r=>r.p>=threshold),wrong=a.reduce((s,r)=>s+1-r.y,0);let bins=Array.from({length:10},()=>[0,0,0]);for(const r of rows){let b=bins[Math.min(9,Math.floor(r.p*10))];b[0]++;b[1]+=r.p;b[2]+=r.y;}return {n,accuracy:avg(rows.map(r=>r.y)),brier:avg(rows.map(r=>(r.p-r.y)**2)),ece:bins.reduce((s,[n,p,y])=>s+Math.abs(p-y),0)/n,coverage:a.length/n,risk:a.length?wrong/a.length:null,wrongAll:wrong/n,answered:a.length,wrong,bins};}
function select(rows){return thresholds.find(t=>{let r=stats(rows,t);return r.risk!==null&&r.risk<=.04})??1.01;}
function collect(lo,hi,rs){let out=[];for(const r of rs)for(let seed=lo;seed<=hi;seed++){let s=scenario(seed,r);out.push(...s.examples.map(e=>({...e,regime:r,seed})));}return out;}
function main(){
 const train=collect(31000,31299,regimes.slice(0,6)), tune=collect(32000,32299,regimes.slice(0,6)), confirm=collect(33000,33799,regimes);
 const w=learn(train),constant=avg(train.map(r=>r.y));
 const group={};for(const k of kinds){let a=train.filter(r=>r.kind===k);group[k]=(a.reduce((s,r)=>s+r.y,0)+20*constant)/(a.length+20);}
 const methods={constant:r=>constant,raw:r=>r.raw,kind:r=>group[r.kind],calibrated:r=>conf(w,r.f)};
 const results={};for(const [name,fn] of Object.entries(methods)){let t=tune.map(r=>({...r,p:fn(r)})),threshold=select(t),c=confirm.map(r=>({...r,p:fn(r)}));results[name]={threshold,tune:stats(t,threshold),all:stats(c,threshold),regimes:Object.fromEntries(regimes.map(g=>[g,stats(c.filter(r=>r.regime===g),threshold)])),curve:thresholds.map(q=>({threshold:q,...stats(c,q)}))};}
 const a=results.calibrated,gates={riskCoverage:regimes.every(g=>a.regimes[g].risk!==null&&a.regimes[g].risk<=.05&&a.regimes[g].coverage>=.6),brier:a.all.brier<Math.min(results.constant.all.brier,results.raw.all.brier,results.kind.all.brier),ece:a.all.ece<=.05};
 const states=[];for(const r of regimes)for(let seed=33000;seed<33008;seed++){let {model}=scenario(seed,r);let state={seed,regime:r,model,w,threshold:a.threshold};states.push({state,expected:replay(state)});}
 return {summary:{evidence:"synthetic only",trainN:train.length,tuneN:tune.length,confirmationN:confirm.length,w,constant,gates,results},states};
}
function replay(s){return test.map(x=>{let p=s.model.historical.a*x+s.model.historical.b+pred(s.model.selected,x),prob=conf(s.w,features(s.model,x));return {x,p,prob,answer:prob>=s.threshold};});}
if(process.argv[2]==="replay"){const a=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));for(const r of a)assert.deepStrictEqual(replay(r.state),r.expected);console.log("replayed "+a.length+" fitted states, "+a.length*test.length+" predictions");}
else {let r=main();fs.writeFileSync(process.argv[2],JSON.stringify(r.summary,null,2));fs.writeFileSync(process.argv[3],JSON.stringify(r.states));console.log(JSON.stringify({gates:r.summary.gates,n:[r.summary.trainN,r.summary.tuneN,r.summary.confirmationN],methods:Object.fromEntries(Object.entries(r.summary.results).map(([k,v])=>[k,{threshold:v.threshold,all:{brier:v.all.brier,ece:v.all.ece,coverage:v.all.coverage,risk:v.all.risk},regimes:Object.fromEntries(Object.entries(v.regimes).map(([g,r])=>[g,{accuracy:r.accuracy,brier:r.brier,ece:r.ece,coverage:r.coverage,risk:r.risk,answered:r.answered,wrong:r.wrong}]))}]))}));}
