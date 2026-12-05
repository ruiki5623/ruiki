// X1b typed tree anti-unification pilot. Node.js: node experiments/x1b/tree.mjs
// Manually provided domains/guards; no automatic discovery or untrusted execution.
function pilot(){
 const leaf=(u,v)=>["lit",u,v], op=(o,a,b)=>[o,a,b], mm=v=>leaf("mm",v), n=v=>leaf("1",v);
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 function type(t){
   if(!Array.isArray(t))throw Error("node");
   if(t[0]==="lit"){if(t.length!==3||!["1","mm"].includes(t[1])||!Number.isFinite(t[2]))throw Error("literal");return t[1];}
   if(t.length!==3||!["add","sub","mul","div"].includes(t[0]))throw Error("operator");
   const a=type(t[1]),b=type(t[2]);
   if(["add","sub"].includes(t[0])&&a===b)return a;
   if(t[0]==="mul"&&(a==="1"||b==="1"))return a==="1"?b:a;
   if(t[0]==="div"){if(a===b)return "1";if(b==="1")return a;}
   throw Error("dimension");
 }
 function evaluate(t){
   type(t);
   function go(x){if(x[0]==="lit")return x[2];const a=go(x[1]),b=go(x[2]);if(x[0]==="div"&&b===0)throw Error("zero division");const v=x[0]==="add"?a+b:x[0]==="sub"?a-b:x[0]==="mul"?a*b:a/b;if(!Number.isFinite(v))throw Error("nonfinite");return v;}
   return go(t);
 }
 function generalize(a,b){
   const pairs=[],seen=new Map();
   function walk(x,y){
     const u=type(x);if(u!==type(y))throw Error("type mismatch");
     if(same(x,y))return x;
     if(x[0]===y[0]&&x[0]!=="lit"&&type(x[1])===type(y[1])&&type(x[2])===type(y[2]))return [x[0],walk(x[1],y[1]),walk(x[2],y[2])];
     const k=JSON.stringify([x,y]);if(!seen.has(k)){seen.set(k,pairs.length);pairs.push([x,y]);}
     return ["hole",u,seen.get(k)];
   }
   return {pattern:walk(a,b),pairs};
 }
 function instantiate(p,bindings){
   function walk(x){if(x[0]==="hole"){const v=bindings[x[2]];if(type(v)!==x[1])throw Error("binding type");return v;}if(x[0]==="lit")return x;return [x[0],walk(x[1]),walk(x[2])];}
   const result=walk(p);type(result);return result;
 }
 const f=(a,b)=>op("mul",a,b);
 const a=f(mm(7),n(3)),b=f(mm(11),op("add",n(2),n(4)));
 const g=generalize(a,b);
 const reconstruct=[a,b].map((x,i)=>same(x,instantiate(g.pattern,g.pairs.map(p=>p[i]))));
 if(!reconstruct.every(Boolean))throw Error("roundtrip");
 const rep=generalize(op("add",mm(1),mm(1)),op("add",mm(3),mm(3)));
 if(rep.pairs.length!==1||!same(rep.pattern[1],rep.pattern[2]))throw Error("shared parameter");
 // Domain bindings and assumptions supplied by experiment designer, NOT learned.
 const adapters={cad:["physical_reference","uniform_scale"],mechanical:["physical_reference","tolerance_ok"],model:["physical_reference","uniform_scale"]};
 function transfer(domain,ctx,bindings){
   if(!Object.hasOwn(adapters,domain)||adapters[domain].some(k=>ctx[k]!==true))throw Error("guard");
   if(!Array.isArray(bindings)||bindings.length!==g.pairs.length)throw Error("arity");
   const t=instantiate(g.pattern,bindings);
   if(type(t)!=="mm")throw Error("output unit");
   if(evaluate(bindings[0])<=0||evaluate(bindings[1])<=0)throw Error("positive length/scale required");
   return evaluate(t);
 }
 const good=[];
 for(let i=1;i<=20;i++){for(const domain of Object.keys(adapters)){
   const base=i*7+3,scale=i%5+1;
   const ctx=Object.fromEntries(adapters[domain].map(k=>[k,true]));
   const s=i%2?n(scale):op("div",n(scale*2),n(2));
   // Independent direct formula, not the AST evaluator.
   good.push(transfer(domain,ctx,[mm(base),s])===base*scale);
 }}
 const ok={physical_reference:true,uniform_scale:true,tolerance_ok:true};
 const bad=[
   ()=>transfer("cad",{uniform_scale:true},[mm(1),n(2)]),
   ()=>transfer("cad",{physical_reference:true,uniform_scale:false},[mm(1),n(2)]),
   ()=>transfer("mechanical",{physical_reference:true},[mm(1),n(2)]),
   ()=>transfer("photo",ok,[mm(1),n(2)]),
   ()=>transfer("cad",ok,[n(1),n(2)]),
   ()=>transfer("cad",ok,[mm(1),mm(2)]),
   ()=>transfer("cad",ok,[mm(1)]),
   ()=>transfer("cad",ok,[mm(1),op("div",n(2),n(0))]),
   ()=>transfer("cad",ok,[mm(1),op("exec",n(1),n(2))]),
   ()=>transfer("cad",ok,[mm(1),n(-2)]),
   ()=>transfer("cad",ok,[mm(0),n(2)]),
   ()=>transfer("cad",ok,[leaf("cm",1),n(2)]),
   ()=>generalize(mm(1),n(1)),
   ()=>transfer("cad",ok,[mm(1),n(Infinity)])
 ];
 let rejected=0;for(const test of bad){try{test();}catch(e){rejected++;}}
 // Honest byte-cost comparison: pattern + concrete binding lists vs original ASTs.
 function measure(count){
   const raw=[],bindings=[];
   for(let i=1;i<=count;i++){const x=mm(i+20),y=i%2?n(i+2):op("add",n(i),n(2));raw.push(f(x,y));bindings.push([x,y]);}
   const restored=bindings.map(x=>instantiate(g.pattern,x));
   if(!same(raw,restored))throw Error("corpus mismatch");
   const flatBytes=JSON.stringify(raw).length,factoredBytes=JSON.stringify({pattern:g.pattern,bindings}).length;
   return {count,flatBytes,factoredBytes,reductionPercent:+(100*(1-factoredBytes/flatBytes)).toFixed(2)};
 }
 const result={pattern:g.pattern,reconstructed:reconstruct.filter(Boolean).length,sharedVariableChecks:1,numericalTests:good.length,numericalPassed:good.filter(Boolean).length,negativeTests:bad.length,negativeRejected:rejected,byteCosts:[1,2,10,100,1000].map(measure)};
 if(good.some(x=>!x)||rejected!==bad.length)throw Error("test failure");
 return result;
}
console.log(JSON.stringify(pilot(),null,2));
