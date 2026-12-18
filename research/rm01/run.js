const run = function run(){
 const results=[];
 for(const regime of ["stable","exceptions","changed","ambiguous"]){
 const totals={};
 for(const task of ["recall","transfer"])for(const method of ["exact","nearest","reconstruct","guarded"])totals[task+":"+method]={n:0,correct:0,wrong:0,abstain:0,reconstructed:0};
 for(let seed=8000;seed<9000;seed++){
 let s=seed;const rand=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296);
 const a=1+Math.floor(rand()*4),b=Math.floor(rand()*11)-5;
 const exception=2+Math.floor(rand()*7);
 const truth=x=>a*x+b+(regime==="exceptions"&&x%exception===0?3:0);
 const seen=[1,2,3,4,5,6,7,8,9,10];
 const stored=seen.filter(()=>rand()< (regime==="ambiguous"?.15:.45)).map(x=>[x,truth(x)]);
 const current=x=>truth(x)+(regime==="changed"&&x>=8?2:0);
 // All methods receive the same retained pairs, no hidden coefficients or outcomes.
 const candidates=[];
 for(let aa=1;aa<=4;aa++)for(let bb=-5;bb<=5;bb++)if(stored.every(([x,y])=>aa*x+bb===y))candidates.push([aa,bb]);
 for(const [task,xs] of [["recall",seen],["transfer",[11,12,13,14,15]]])for(const x of xs){
 const exact=stored.find(p=>p[0]===x);
 const near=stored.slice().sort((p,q)=>Math.abs(p[0]-x)-Math.abs(q[0]-x))[0];
 const vals=[...new Set(candidates.map(([aa,bb])=>aa*x+bb))];
 const rec=vals.length===1?vals[0]:null;
 // Guard requires two distinct observations, one independent check (>=3 points),
 // and no extrapolation more than three units beyond retained evidence.
 const guard=stored.length>=3&&Math.min(...stored.map(p=>Math.abs(p[0]-x)))<=3?rec:null;
 const preds={exact:exact?exact[1]:null,nearest:near?near[1]:null,reconstruct:exact?exact[1]:rec,guarded:exact?exact[1]:guard};
 for(const [m,p] of Object.entries(preds)){let t=totals[task+":"+m];t.n++;if(p===null)t.abstain++;else if(p===current(x))t.correct++;else t.wrong++;if(!exact&&p!==null&&(m==="reconstruct"||m==="guarded"))t.reconstructed++;}
 }
 }
 results.push({regime,totals});
 }
 return {evidence:"synthetic algorithm stress test, not human validation",seeds:[8000,8999],results};
};
console.log(JSON.stringify(run(),null,2));
