// X3 typed DAG interpreter, synthetic trusted inputs, no I/O. Node.js: node experiments/x3-dag/composition.mjs
function x3(){
 const fail=(code)=>{throw new Error(code)};
 const scalar=(kind,value)=>({kind,value});
 const kinds=new Set(["mm","ratio","rpm","ppr","hz","duty"]);
 const valid=v=>v&&kinds.has(v.kind)&&typeof v.value==="number"&&Number.isFinite(v.value);
 const ops={
  ratio:{args:["mm","mm"],out:"ratio",cost:1,guard:"calibrated",fn:(a,b)=>{if(a<=0||b<=0)fail("RANGE");return a/b}},
  scale:{args:["mm","ratio"],out:"mm",cost:1,guard:"uniform",fn:(a,b)=>{if(a<=0||b<=0)fail("RANGE");return a*b}},
  rpm:{args:["hz","ppr"],out:"rpm",cost:1,guard:"tachometer",fn:(a,b)=>{if(a<0||b<=0||!Number.isInteger(b))fail("RANGE");return a*60/b}},
  duty:{args:["ratio"],out:"duty",cost:1,guard:"simulation",fn:a=>{if(a<0||a>1)fail("RANGE");return a}},
 };
 function execute(plan,inputs,ctx,budget){
  if(!Number.isSafeInteger(budget)||budget<0)fail("BUDGET");
  if(!Array.isArray(plan)||plan.length<1||plan.length>64)fail("SIZE");
  const nodes=new Map(),values=new Map(),types=new Map();
  for(const [id,v] of Object.entries(inputs)){if(!valid(v))fail("INPUT");values.set(id,v);types.set(id,v.kind);}
  for(const n of plan){
   if(!n||typeof n.id!=="string"||!n.id||nodes.has(n.id)||values.has(n.id))fail("DUPLICATE");
   if(!Object.hasOwn(ops,n.op))fail("OP");
   if(n.effect!=="pure")fail("EFFECT");
   const o=ops[n.op];
   if(ctx[o.guard]!==true||!Object.hasOwn(ctx,o.guard))fail("GUARD");
   if(!Array.isArray(n.args)||n.args.length!==o.args.length)fail("ARITY");
   nodes.set(n.id,n);types.set(n.id,o.out);
  }
  let cost=0;
  for(const n of nodes.values()){
   const o=ops[n.op];cost+=o.cost;
   n.args.forEach((a,i)=>{if(!types.has(a))fail("MISSING");if(types.get(a)!==o.args[i])fail("TYPE");});
  }
  if(cost>budget)fail("BUDGET");
  const order=[],active=new Set(),done=new Set();
  function visit(id){
   if(done.has(id)||values.has(id))return;
   if(active.has(id))fail("CYCLE");
   active.add(id);const n=nodes.get(id);
   for(const a of n.args)visit(a);
   active.delete(id);done.add(id);order.push(id);
  }
  for(const id of nodes.keys())visit(id);
  for(const id of order){const n=nodes.get(id),o=ops[n.op];const v=scalar(o.out,o.fn(...n.args.map(a=>values.get(a).value)));if(!valid(v))fail("NONFINITE");values.set(id,v);}
  return {outputs:Object.fromEntries(order.map(id=>[id,values.get(id)])),order,cost};
 }
 const node=(id,op,args,effect="pure")=>({id,op,args,effect});
 const plan=[node("result","scale",["target","factor"]),node("factor","ratio",["new","old"])];
 const context={calibrated:true,uniform:true,tachometer:true,simulation:true};
 const numeric=[];
 for(let i=1;i<=40;i++){
  const a=i*3,b=i*2+1,c=i*4+7;
  const inputs={new:scalar("mm",a),old:scalar("mm",b),target:scalar("mm",c)};
  const actual=execute(plan,inputs,context,2);
  numeric.push(Math.abs(actual.outputs.result.value-(c*a/b))<1e-9&&actual.order.join(",")==="factor,result");
 }
 for(let i=0;i<40;i++){
  const freq=i*7,ppr=i%4+1;
  const actual=execute([node("rpm","rpm",["f","p"])],{f:scalar("hz",freq),p:scalar("ppr",ppr)},context,1);
  numeric.push(Math.abs(actual.outputs.rpm.value-(freq/ppr)*60)<1e-9);
 }
 const base={new:scalar("mm",10),old:scalar("mm",5),target:scalar("mm",12)};
 const cases=[
 ["MISSING",()=>execute(plan,{new:base.new,old:base.old},context,2)],
 ["TYPE",()=>execute(plan,{...base,target:scalar("rpm",12)},context,2)],
 ["GUARD",()=>execute(plan,base,{uniform:true},2)],
 ["GUARD",()=>execute(plan,base,{...context,uniform:false},2)],
 ["BUDGET",()=>execute(plan,base,context,1)],
 ["BUDGET",()=>execute(plan,base,context,-1)],
 ["DUPLICATE",()=>execute([...plan,plan[0]],base,context,3)],
 ["DUPLICATE",()=>execute(plan,{...base,result:scalar("mm",1)},context,2)],
 ["OP",()=>execute([node("x","shell",[])],base,context,1)],
 ["EFFECT",()=>execute([node("x","scale",["target","f"],"write")],{...base,f:scalar("ratio",1)},context,1)],
 ["ARITY",()=>execute([node("x","ratio",["new"])],base,context,1)],
 ["CYCLE",()=>execute([node("a","scale",["b","f"]),node("b","scale",["a","f"])],{f:scalar("ratio",2)},context,2)],
 ["RANGE",()=>execute(plan,{...base,old:scalar("mm",0)},context,2)],
 ["INPUT",()=>execute(plan,{...base,old:scalar("mm",Infinity)},context,2)],
 ["TYPE",()=>execute([node("x","rpm",["f","p"])],{f:scalar("duty",0.8),p:scalar("ppr",2)},context,1)],
 ["GUARD",()=>execute([node("x","rpm",["f","p"])],{f:scalar("hz",2),p:scalar("ppr",2)},{},1)],
 ["RANGE",()=>execute([node("x","rpm",["f","p"])],{f:scalar("hz",2),p:scalar("ppr",1.5)},context,1)],
 ["NONFINITE",()=>execute(plan,{new:scalar("mm",1e308),old:scalar("mm",1),target:scalar("mm",1e308)},context,2)],
 ["SIZE",()=>execute([],base,context,2)]
 ];
 const negatives=cases.map(([expected,f])=>{try{f();return {expected,actual:"ACCEPTED"}}catch(e){return {expected,actual:e.message}}});
 if(numeric.some(v=>!v)||negatives.some(x=>x.expected!==x.actual))throw Error("FAILED");
 return {numerical_cases:numeric.length,numerical_passed:numeric.filter(Boolean).length,negative_cases:cases.length,negative_passed:negatives.filter(x=>x.expected===x.actual).length,negative_details:negatives,operators:Object.keys(ops).length,example:execute(plan,base,context,2)};
}
console.log(JSON.stringify(x3(),null,2));
